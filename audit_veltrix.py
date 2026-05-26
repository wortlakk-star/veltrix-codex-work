#!/usr/bin/env python3
import csv
import json
import re
import sys
import time
from collections import defaultdict, deque
from dataclasses import dataclass, asdict
from html.parser import HTMLParser
from typing import Dict, List, Optional, Set, Tuple
from urllib.error import HTTPError, URLError
from urllib.parse import urldefrag, urljoin, urlparse
from urllib.request import Request, urlopen
from xml.etree import ElementTree


BASE_URL = "https://veltrixholding.com/"
HOST = urlparse(BASE_URL).netloc
TIMEOUT = 20
MAX_CRAWL = 450
MAX_HTML_BYTES = 2_000_000
USER_AGENT = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/125.0 Safari/537.36 CodexAudit/1.0"
)


@dataclass
class FetchResult:
    url: str
    final_url: str
    status: Optional[int]
    content_type: str
    bytes_read: int
    elapsed_ms: int
    error: str = ""


class PageParser(HTMLParser):
    def __init__(self, base_url: str):
        super().__init__(convert_charrefs=True)
        self.base_url = base_url
        self.links: List[Tuple[str, str, str]] = []
        self.forms: List[Dict[str, object]] = []
        self.current_form: Optional[Dict[str, object]] = None
        self.title_parts: List[str] = []
        self.text_parts: List[str] = []
        self._in_title = False

    def handle_starttag(self, tag: str, attrs):
        attrs_dict = {k.lower(): v for k, v in attrs if k}
        if tag == "title":
            self._in_title = True

        if tag in ("a", "link") and attrs_dict.get("href"):
            self.links.append((tag, "href", urljoin(self.base_url, attrs_dict["href"])))
        elif tag in ("script", "img", "source", "iframe") and attrs_dict.get("src"):
            self.links.append((tag, "src", urljoin(self.base_url, attrs_dict["src"])))

        if tag == "form":
            self.current_form = {
                "action": urljoin(self.base_url, attrs_dict.get("action") or self.base_url),
                "method": (attrs_dict.get("method") or "get").upper(),
                "inputs": [],
            }
        elif self.current_form is not None and tag in ("input", "textarea", "select", "button"):
            self.current_form["inputs"].append(
                {
                    "tag": tag,
                    "type": attrs_dict.get("type", ""),
                    "name": attrs_dict.get("name", ""),
                    "required": "required" in attrs_dict,
                    "placeholder": attrs_dict.get("placeholder", ""),
                    "value": attrs_dict.get("value", ""),
                }
            )

    def handle_endtag(self, tag: str):
        if tag == "title":
            self._in_title = False
        elif tag == "form" and self.current_form is not None:
            self.forms.append(self.current_form)
            self.current_form = None

    def handle_data(self, data: str):
        text = " ".join(data.split())
        if not text:
            return
        if self._in_title:
            self.title_parts.append(text)
        self.text_parts.append(text)

    @property
    def title(self) -> str:
        return " ".join(self.title_parts).strip()

    @property
    def text(self) -> str:
        return " ".join(self.text_parts).strip()


def normalize_url(url: str) -> Optional[str]:
    if not url:
        return None
    url, _frag = urldefrag(url.strip())
    parsed = urlparse(url)
    if parsed.scheme in ("mailto", "tel", "javascript", "data"):
        return None
    if parsed.scheme not in ("http", "https"):
        return None
    return url


def is_internal(url: str) -> bool:
    return urlparse(url).netloc.lower() == HOST.lower()


def looks_like_html_page(url: str) -> bool:
    path = urlparse(url).path.lower()
    if path.endswith((".jpg", ".jpeg", ".png", ".gif", ".webp", ".svg", ".css", ".js", ".woff", ".woff2", ".ttf", ".eot", ".ico", ".pdf", ".zip")):
        return False
    return True


def fetch(url: str, max_bytes: int = MAX_HTML_BYTES) -> Tuple[FetchResult, bytes, Dict[str, str]]:
    start = time.perf_counter()
    req = Request(
        url,
        headers={
            "User-Agent": USER_AGENT,
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        },
    )
    try:
        with urlopen(req, timeout=TIMEOUT) as resp:
            body = resp.read(max_bytes)
            elapsed = int((time.perf_counter() - start) * 1000)
            headers = {k.lower(): v for k, v in resp.headers.items()}
            return (
                FetchResult(
                    url=url,
                    final_url=resp.geturl(),
                    status=getattr(resp, "status", resp.getcode()),
                    content_type=headers.get("content-type", ""),
                    bytes_read=len(body),
                    elapsed_ms=elapsed,
                ),
                body,
                headers,
            )
    except HTTPError as exc:
        body = exc.read(200_000)
        elapsed = int((time.perf_counter() - start) * 1000)
        headers = {k.lower(): v for k, v in exc.headers.items()} if exc.headers else {}
        return (
            FetchResult(
                url=url,
                final_url=exc.geturl() or url,
                status=exc.code,
                content_type=headers.get("content-type", ""),
                bytes_read=len(body),
                elapsed_ms=elapsed,
                error=str(exc),
            ),
            body,
            headers,
        )
    except (URLError, TimeoutError, OSError) as exc:
        elapsed = int((time.perf_counter() - start) * 1000)
        return (
            FetchResult(
                url=url,
                final_url=url,
                status=None,
                content_type="",
                bytes_read=0,
                elapsed_ms=elapsed,
                error=repr(exc),
            ),
            b"",
            {},
        )


def parse_sitemap(xml_body: bytes) -> List[str]:
    try:
        root = ElementTree.fromstring(xml_body)
    except ElementTree.ParseError:
        return []
    ns = {"sm": "http://www.sitemaps.org/schemas/sitemap/0.9"}
    urls = []
    for loc in root.findall(".//sm:loc", ns):
        if loc.text:
            urls.append(loc.text.strip())
    if not urls:
        for loc in root.findall(".//loc"):
            if loc.text:
                urls.append(loc.text.strip())
    return urls


def discover_sitemap_urls() -> Set[str]:
    sitemap_urls = {urljoin(BASE_URL, "wp-sitemap.xml"), urljoin(BASE_URL, "sitemap.xml")}
    page_urls: Set[str] = set()
    seen_sitemaps: Set[str] = set()
    queue = deque(sorted(sitemap_urls))
    while queue:
        sitemap = queue.popleft()
        if sitemap in seen_sitemaps:
            continue
        seen_sitemaps.add(sitemap)
        result, body, _headers = fetch(sitemap)
        if result.status != 200:
            continue
        locs = parse_sitemap(body)
        for loc in locs:
            clean = normalize_url(loc)
            if not clean:
                continue
            if clean.endswith(".xml"):
                queue.append(clean)
            else:
                page_urls.add(clean)
    return page_urls


def form_summary(form: Dict[str, object]) -> Dict[str, object]:
    inputs = form.get("inputs", [])
    visible = [
        item
        for item in inputs
        if item.get("type") not in ("hidden", "submit", "button", "checkbox", "radio")
        and item.get("tag") != "button"
    ]
    required = [item for item in visible if item.get("required")]
    names = [item.get("name") or item.get("placeholder") or item.get("type") for item in visible]
    return {
        "action": form.get("action", ""),
        "method": form.get("method", ""),
        "field_count": len(inputs),
        "visible_fields": names,
        "required_count": len(required),
        "has_email": any((item.get("type") == "email") or ("email" in (item.get("name") or "").lower()) for item in inputs),
        "has_phone": any(("phone" in (item.get("name") or "").lower()) or ("tel" == item.get("type")) for item in inputs),
    }


def crawl() -> Dict[str, object]:
    sitemap_pages = discover_sitemap_urls()
    queue = deque([BASE_URL] + sorted(sitemap_pages))
    queued: Set[str] = set(queue)
    fetched: Dict[str, FetchResult] = {}
    link_sources: Dict[str, Set[str]] = defaultdict(set)
    external_links: Set[str] = set()
    forms_by_page: Dict[str, List[Dict[str, object]]] = {}
    page_text: Dict[str, str] = {}
    page_titles: Dict[str, str] = {}
    assets: Set[str] = set()

    while queue and len(fetched) < MAX_CRAWL:
        url = queue.popleft()
        if url in fetched:
            continue
        result, body, _headers = fetch(url)
        fetched[url] = result

        if result.status != 200:
            continue
        ctype = result.content_type.lower()
        if "html" not in ctype and not looks_like_html_page(url):
            continue
        try:
            html = body.decode("utf-8", errors="replace")
        except Exception:
            html = ""
        parser = PageParser(result.final_url or url)
        parser.feed(html)
        page_text[url] = parser.text
        page_titles[url] = parser.title
        if parser.forms:
            forms_by_page[url] = [form_summary(form) for form in parser.forms]

        for tag, attr, raw_link in parser.links:
            clean = normalize_url(raw_link)
            if not clean:
                continue
            link_sources[clean].add(url)
            if tag in ("script", "img", "source") or attr == "src":
                assets.add(clean)
            if is_internal(clean):
                path = urlparse(clean).path
                if "/wp-admin/" in path or "/wp-content/" in path or "/wp-includes/" in path:
                    continue
                if looks_like_html_page(clean) and clean not in queued and len(queued) < MAX_CRAWL:
                    queued.add(clean)
                    queue.append(clean)
            else:
                external_links.add(clean)

    links_to_check = set(fetched.keys()) | {u for u in link_sources if is_internal(u) and looks_like_html_page(u)}
    external_to_check = {
        u
        for u in external_links
        if urlparse(u).scheme in ("http", "https")
        and not any(blocked in u for blocked in ("schema.org", "w.org/"))
    }

    checked_links: Dict[str, FetchResult] = dict(fetched)
    for url in sorted(links_to_check):
        if url not in checked_links:
            result, _body, _headers = fetch(url, max_bytes=200_000)
            checked_links[url] = result

    checked_external: Dict[str, FetchResult] = {}
    for url in sorted(external_to_check):
        result, _body, _headers = fetch(url, max_bytes=200_000)
        checked_external[url] = result

    text_index = "\n\n".join(f"{url}\n{txt[:5000]}" for url, txt in page_text.items())
    keyword_hits = {}
    for keyword in [
        "privacy",
        "return",
        "refund",
        "shipping",
        "warranty",
        "terms",
        "contact",
        "paypal",
        "visa",
        "mastercard",
        "cookie",
        "address",
        "support@veltrixholding.com",
        "maven",
        "shopify",
        "lorem",
        "placeholder",
    ]:
        keyword_hits[keyword] = len(re.findall(re.escape(keyword), text_index, re.I))

    return {
        "base": BASE_URL,
        "sitemap_pages": sorted(sitemap_pages),
        "checked_internal": {url: asdict(result) for url, result in sorted(checked_links.items())},
        "checked_external": {url: asdict(result) for url, result in sorted(checked_external.items())},
        "link_sources": {url: sorted(srcs)[:10] for url, srcs in sorted(link_sources.items())},
        "forms_by_page": forms_by_page,
        "page_titles": page_titles,
        "keyword_hits": keyword_hits,
        "asset_count": len(assets),
    }


def write_outputs(report: Dict[str, object]) -> None:
    with open("veltrix_audit_report.json", "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)

    rows = []
    for scope, group in (("internal", report["checked_internal"]), ("external", report["checked_external"])):
        for url, item in group.items():
            rows.append(
                {
                    "scope": scope,
                    "url": url,
                    "status": item["status"],
                    "elapsed_ms": item["elapsed_ms"],
                    "content_type": item["content_type"],
                    "final_url": item["final_url"],
                    "error": item["error"],
                }
            )
    with open("veltrix_audit_links.csv", "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["scope", "url", "status", "elapsed_ms", "content_type", "final_url", "error"])
        writer.writeheader()
        writer.writerows(rows)


def print_summary(report: Dict[str, object]) -> None:
    internal = list(report["checked_internal"].values())
    external = list(report["checked_external"].values())
    bad_internal = [r for r in internal if r["status"] is None or int(r["status"]) >= 400]
    slow_internal = sorted([r for r in internal if r["elapsed_ms"] >= 3000], key=lambda x: x["elapsed_ms"], reverse=True)
    bad_external = [r for r in external if r["status"] is None or int(r["status"]) >= 400]
    print(f"Internal checked: {len(internal)}")
    print(f"External checked: {len(external)}")
    print(f"Forms found on pages: {len(report['forms_by_page'])}")
    print(f"Assets discovered: {report['asset_count']}")
    print("\nBad internal:")
    for r in bad_internal[:50]:
        print(f"{r['status']} {r['elapsed_ms']}ms {r['url']} {r['error']}")
    print("\nSlow internal >=3000ms:")
    for r in slow_internal[:50]:
        print(f"{r['status']} {r['elapsed_ms']}ms {r['url']}")
    print("\nBad external:")
    for r in bad_external[:50]:
        print(f"{r['status']} {r['elapsed_ms']}ms {r['url']} {r['error']}")
    print("\nForms:")
    for url, forms in report["forms_by_page"].items():
        print(url)
        for form in forms:
            print("  ", form)
    print("\nKeyword hits:")
    print(json.dumps(report["keyword_hits"], indent=2))


if __name__ == "__main__":
    try:
        report = crawl()
        write_outputs(report)
        print_summary(report)
    except KeyboardInterrupt:
        sys.exit(130)
