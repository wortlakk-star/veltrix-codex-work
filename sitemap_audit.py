#!/usr/bin/env python3
import csv
import json
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import asdict, dataclass
from typing import Dict, List, Optional, Set, Tuple
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse
from urllib.request import Request, urlopen
from xml.etree import ElementTree


BASE = "https://veltrixholding.com/"
TIMEOUT = 12
UA = "Mozilla/5.0 CodexSitemapAudit/1.0"


@dataclass
class Result:
    url: str
    status: Optional[int]
    elapsed_ms: int
    final_url: str
    content_type: str
    bytes_read: int
    error: str = ""


def fetch(url: str, max_bytes: int = 180_000) -> Tuple[Result, bytes]:
    start = time.perf_counter()
    req = Request(url, headers={"User-Agent": UA, "Accept": "text/html,application/xml,*/*"})
    try:
        with urlopen(req, timeout=TIMEOUT) as resp:
            body = resp.read(max_bytes)
            elapsed = int((time.perf_counter() - start) * 1000)
            return Result(url, resp.status, elapsed, resp.geturl(), resp.headers.get("content-type", ""), len(body)), body
    except HTTPError as exc:
        body = exc.read(4096)
        elapsed = int((time.perf_counter() - start) * 1000)
        return Result(url, exc.code, elapsed, exc.geturl() or url, exc.headers.get("content-type", "") if exc.headers else "", len(body), str(exc)), body
    except (URLError, TimeoutError, OSError) as exc:
        elapsed = int((time.perf_counter() - start) * 1000)
        return Result(url, None, elapsed, url, "", 0, repr(exc)), b""


def sitemap_locs(xml: bytes) -> List[str]:
    try:
        root = ElementTree.fromstring(xml)
    except ElementTree.ParseError:
        return []
    ns = {"sm": "http://www.sitemaps.org/schemas/sitemap/0.9"}
    locs = [node.text.strip() for node in root.findall(".//sm:loc", ns) if node.text]
    if not locs:
        locs = [node.text.strip() for node in root.findall(".//loc") if node.text]
    return locs


def discover() -> Set[str]:
    sitemap_queue = [BASE + "wp-sitemap.xml"]
    seen_sitemaps: Set[str] = set()
    urls: Set[str] = set()
    while sitemap_queue:
        sitemap = sitemap_queue.pop(0)
        if sitemap in seen_sitemaps:
            continue
        seen_sitemaps.add(sitemap)
        result, body = fetch(sitemap)
        if result.status != 200:
            continue
        for loc in sitemap_locs(body):
            if loc.endswith(".xml"):
                sitemap_queue.append(loc)
            else:
                urls.add(loc)
    return urls


def main() -> None:
    urls = sorted(discover())
    results: Dict[str, Result] = {}
    with ThreadPoolExecutor(max_workers=16) as pool:
        future_map = {pool.submit(fetch, url): url for url in urls}
        for future in as_completed(future_map):
            result, _body = future.result()
            results[result.url] = result

    with open("sitemap_audit_results.json", "w", encoding="utf-8") as f:
        json.dump({url: asdict(res) for url, res in sorted(results.items())}, f, indent=2)
    with open("sitemap_audit_results.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["url", "status", "elapsed_ms", "final_url", "content_type", "bytes_read", "error"])
        writer.writeheader()
        for _url, result in sorted(results.items()):
            writer.writerow(asdict(result))

    bad = [r for r in results.values() if r.status is None or r.status >= 400]
    redirects = [r for r in results.values() if r.final_url.rstrip("/") != r.url.rstrip("/")]
    slow = sorted([r for r in results.values() if r.elapsed_ms >= 3000], key=lambda r: r.elapsed_ms, reverse=True)
    by_section: Dict[str, int] = {}
    for url in results:
        path = urlparse(url).path.strip("/").split("/")
        section = path[0] if path and path[0] else "home"
        by_section[section] = by_section.get(section, 0) + 1

    print(f"checked={len(results)}")
    print("sections=" + json.dumps(by_section, sort_keys=True))
    print(f"bad={len(bad)}")
    for item in bad:
        print(f"BAD {item.status} {item.elapsed_ms}ms {item.url} {item.error}")
    print(f"redirects={len(redirects)}")
    for item in redirects[:20]:
        print(f"REDIR {item.status} {item.url} -> {item.final_url}")
    print(f"slow_3s={len(slow)}")
    for item in slow[:30]:
        print(f"SLOW {item.status} {item.elapsed_ms}ms {item.url}")


if __name__ == "__main__":
    main()
