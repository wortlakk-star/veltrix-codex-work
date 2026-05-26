#!/usr/bin/env python3
import csv
import json
import re
from collections import Counter
from pathlib import Path
from urllib.parse import urlparse
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import LETTER
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    KeepTogether,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)


OUT_PDF = Path("tong-hop-day-du-kiem-tra-veltrixholding-2026-05-27.pdf")
CSV_PATH = Path("sitemap_audit_results.csv")
CART_API_PATH = Path("html/cart_api.json")
FONT_PATH = Path("/Library/Fonts/Arial Unicode.ttf")

BLUE = colors.HexColor("#2E74B5")
DARK_BLUE = colors.HexColor("#1F4D78")
INK = colors.HexColor("#111111")
MUTED = colors.HexColor("#5B6470")
LIGHT_GRAY = colors.HexColor("#F2F4F7")
LIGHT_BLUE = colors.HexColor("#E8EEF5")
LIGHT_RED = colors.HexColor("#F9E7E7")
LIGHT_GOLD = colors.HexColor("#FFF4D8")
RED = colors.HexColor("#9B1C1C")
GOLD = colors.HexColor("#7A5A00")
GREEN = colors.HexColor("#1E7A3B")
BORDER = colors.HexColor("#D7DCE3")


def safe_text(value):
    text = str(value)
    text = "".join(ch for ch in text if ch in "\t\n\r" or ord(ch) >= 32)
    return escape(text)


def p(text, style):
    return Paragraph(safe_text(text), style)


def make_styles():
    pdfmetrics.registerFont(TTFont("ArialUnicode", str(FONT_PATH)))
    base = getSampleStyleSheet()
    return {
        "title": ParagraphStyle("title", parent=base["Title"], fontName="ArialUnicode", fontSize=21, leading=25, textColor=INK, alignment=TA_LEFT, spaceAfter=4),
        "subtitle": ParagraphStyle("subtitle", parent=base["Normal"], fontName="ArialUnicode", fontSize=11.5, leading=14, textColor=MUTED, spaceAfter=10),
        "h1": ParagraphStyle("h1", parent=base["Heading1"], fontName="ArialUnicode", fontSize=14.5, leading=18, textColor=BLUE, spaceBefore=13, spaceAfter=7),
        "h2": ParagraphStyle("h2", parent=base["Heading2"], fontName="ArialUnicode", fontSize=12, leading=15, textColor=DARK_BLUE, spaceBefore=8, spaceAfter=5),
        "body": ParagraphStyle("body", parent=base["Normal"], fontName="ArialUnicode", fontSize=9.6, leading=12.4, textColor=INK, spaceAfter=5),
        "small": ParagraphStyle("small", parent=base["Normal"], fontName="ArialUnicode", fontSize=7.8, leading=9.6, textColor=INK, wordWrap="CJK"),
        "tiny": ParagraphStyle("tiny", parent=base["Normal"], fontName="ArialUnicode", fontSize=6.9, leading=8.4, textColor=INK, wordWrap="CJK"),
        "muted": ParagraphStyle("muted", parent=base["Normal"], fontName="ArialUnicode", fontSize=8.2, leading=10.2, textColor=MUTED),
        "red": ParagraphStyle("red", parent=base["Normal"], fontName="ArialUnicode", fontSize=7.8, leading=9.6, textColor=RED, wordWrap="CJK"),
        "gold": ParagraphStyle("gold", parent=base["Normal"], fontName="ArialUnicode", fontSize=7.8, leading=9.6, textColor=GOLD, wordWrap="CJK"),
        "green": ParagraphStyle("green", parent=base["Normal"], fontName="ArialUnicode", fontSize=7.8, leading=9.6, textColor=GREEN, wordWrap="CJK"),
    }


def draw_page(canvas, doc):
    canvas.saveState()
    canvas.setFillColor(colors.white)
    canvas.rect(0, 0, LETTER[0], LETTER[1], stroke=0, fill=1)
    canvas.setFont("ArialUnicode", 8)
    canvas.setFillColor(MUTED)
    canvas.drawString(inch, 10.35 * inch, "Veltrixholding.com full audit summary")
    canvas.drawRightString(7.5 * inch, 0.55 * inch, f"Trang {doc.page}")
    canvas.drawString(inch, 0.55 * inch, "Dữ liệu kiểm tra: 26/05/2026 | PDF tổng hợp: 27/05/2026")
    canvas.setStrokeColor(BORDER)
    canvas.line(inch, 10.25 * inch, 7.5 * inch, 10.25 * inch)
    canvas.restoreState()


def mk_table(data, col_widths, styles, header=True, font_key="small", repeat=True):
    converted = []
    for r, row in enumerate(data):
        cells = []
        for c, value in enumerate(row):
            key = font_key
            if r > 0 and c == 0 and str(value).lower() in {"critical", "high", "fail"}:
                key = "red"
            elif r > 0 and c == 0 and str(value).lower() == "medium":
                key = "gold"
            elif r > 0 and c == 0 and str(value).lower() in {"ok", "pass"}:
                key = "green"
            cells.append(p(value, styles[key]))
        converted.append(cells)
    t = Table(converted, colWidths=col_widths, hAlign="LEFT", repeatRows=1 if header and repeat else 0, splitByRow=1)
    commands = [
        ("GRID", (0, 0), (-1, -1), 0.35, BORDER),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 4),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]
    if header:
        commands.append(("BACKGROUND", (0, 0), (-1, 0), LIGHT_GRAY))
    t.setStyle(TableStyle(commands))
    return t


def bullet(text, styles):
    return Paragraph("&bull;&nbsp;" + safe_text(text), styles["body"])


def parse_rows():
    rows = list(csv.DictReader(CSV_PATH.open()))
    for r in rows:
        r["elapsed_ms_int"] = int(r["elapsed_ms"])
        parsed = urlparse(r["url"])
        parts = [p for p in parsed.path.split("/") if p]
        r["section"] = parts[0] if parts else "home"
        r["path"] = parsed.path or "/"
        if parsed.query:
            r["path"] += "?" + parsed.query
    return rows


def parse_text(path):
    html = Path(path).read_text(errors="ignore")
    text = re.sub(r"<script.*?</script>", " ", html, flags=re.I | re.S)
    text = re.sub(r"<style.*?</style>", " ", text, flags=re.I | re.S)
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"\s+", " ", text)
    return text


def main():
    styles = make_styles()
    rows = parse_rows()
    bad = [r for r in rows if not r["status"] or int(r["status"]) >= 400]
    redirects = [r for r in rows if r["url"].rstrip("/") != r["final_url"].rstrip("/")]
    slow2500 = sorted([r for r in rows if r["elapsed_ms_int"] >= 2500], key=lambda r: r["elapsed_ms_int"], reverse=True)
    slow3000 = [r for r in rows if r["elapsed_ms_int"] >= 3000]
    sections = Counter(r["section"] for r in rows)
    cart = json.loads(CART_API_PATH.read_text(encoding="utf-8"))

    shipping_rates = []
    for package in cart.get("shipping_rates", []):
        for rate in package.get("shipping_rates", []):
            shipping_rates.append(f"{rate['name']} (${int(rate['price']) / 100:.2f})")

    return_text = parse_text("html/return.html")
    product_text = parse_text("html/product.html")
    contact_text = parse_text("html/contact.html")
    privacy_text = parse_text("html/privacy.html")

    doc = SimpleDocTemplate(
        str(OUT_PDF),
        pagesize=LETTER,
        rightMargin=inch,
        leftMargin=inch,
        topMargin=0.95 * inch,
        bottomMargin=0.85 * inch,
        title="Tổng hợp đầy đủ kiểm tra Veltrixholding",
    )
    story = []

    story.append(p("TỔNG HỢP ĐẦY ĐỦ KIỂM TRA WEBSITE", styles["title"]))
    story.append(p("https://veltrixholding.com/ | Dữ liệu kiểm tra live ngày 26/05/2026 | PDF tổng hợp ngày 27/05/2026", styles["subtitle"]))
    story.append(
        mk_table(
            [
                ("Phạm vi", "Sitemap public, trang chính, product/category/tag, cart/checkout, contact/support/newsletter form, policy, social link, security/header snapshot"),
                ("Tổng URL sitemap", f"{len(rows)} URL; HTTP 404/500: {len(bad)}; redirect đáng chú ý: {len(redirects)}"),
                ("Tốc độ", f"{len(slow3000)} URL >= 3 giây; {len(slow2500)} URL >= 2.5 giây"),
                ("Checkout/cart", f"Cart có {cart.get('items_count')} item test; needs_payment={cart.get('needs_payment')}; payment_methods={cart.get('payment_methods')}"),
                ("Tệp nguồn", "sitemap_audit_results.csv, html/cart_api.json, HTML snapshot của product/contact/policy"),
            ],
            [1.35 * inch, 5.05 * inch],
            styles,
            header=False,
        )
    )
    story.append(Spacer(1, 8))
    story.append(
        mk_table(
            [
                (
                    "Kết luận",
                    "Không phát hiện link 404/500 trong sitemap. Tuy nhiên site chưa sẵn sàng nhận đơn nếu payment gateway chưa hiện phương thức thanh toán; policy return đang mâu thuẫn; còn bài WordPress mặc định public; contact có lỗi ký tự; /customer-directory/ không nên nằm trong sitemap public.",
                )
            ],
            [1.15 * inch, 5.25 * inch],
            styles,
            header=False,
        )
    )

    story.append(p("1. Lỗi và rủi ro cần sửa", styles["h1"]))
    issue_rows = [
        ("Critical", "Checkout/payment", "Store API trả needs_payment=true nhưng payment_methods=[]. HTML snapshot WooPayments có publishableKey/accountId null.", "Cấu hình lại PayPal/WooPayments/Stripe. Test sandbox và live test nhỏ trước khi chạy traffic."),
        ("High", "Return/refund mâu thuẫn", "Return policy chỉ nhận hàng lỗi/hỏng/sai trong 7 ngày. Product copy ghi 30-day return window on unworn pieces.", "Chọn một chính sách duy nhất và đồng bộ toàn site/email/FAQ/Terms."),
        ("High", "Bài mặc định WordPress", "/hello-world/ public, trả 200, nội dung Welcome to WordPress.", "Xóa/chuyển draft/noindex, cập nhật sitemap."),
        ("Medium", "Contact copy lỗi ký tự", "Dòng contact có ký tự control thay cho số ngày: within [control character] days of delivery.", "Sửa thành số ngày rõ, ví dụ within 7 days of delivery."),
        ("Medium", "Customer directory public", "/customer-directory/ redirect sang account login và là URL chậm nhất.", "Noindex/bỏ khỏi sitemap/ẩn khỏi public."),
        ("Medium", "Royal Kinzy ownership", "Site ghi Royal Kinzy là sub-brand của Veltrix; audit chưa xác minh giấy tờ/quyền sở hữu.", "Bổ sung disclosure hoặc bằng chứng pháp lý nếu chạy Google Merchant/Meta/payment review."),
        ("Medium", "Cookie/tracking", "Có GTM trên site; cookie banner chỉ có Accept và nói essential cookies.", "Nếu dùng analytics/marketing cookies, rà consent và privacy/cookie wording."),
    ]
    story.append(mk_table([("Mức", "Nhóm", "Bằng chứng", "Việc cần làm")] + issue_rows, [0.70 * inch, 1.15 * inch, 2.45 * inch, 2.10 * inch], styles))

    story.append(p("2. Link audit tổng quan", styles["h1"]))
    story.append(bullet(f"Đã kiểm toàn bộ {len(rows)} URL trong sitemap WordPress; không có URL trả 404/500.", styles))
    story.append(bullet("Sitemap có page, product, category, product_brand, product_cat, product_tag. Robots.txt trỏ về wp-sitemap.xml.", styles))
    story.append(bullet("URL /customer-directory/ trả 200 sau redirect về /my-account/?redirect_to=..., không phải nội dung public thật.", styles))
    section_rows = [("Section", "Số URL")] + [(section, str(count)) for section, count in sorted(sections.items())]
    story.append(mk_table(section_rows, [2.2 * inch, 1.0 * inch], styles))

    story.append(p("3. Tốc độ và redirect", styles["h1"]))
    story.append(bullet("Ngưỡng tham chiếu trong audit: >= 3 giây là chậm rõ; >= 2.5 giây cần theo dõi/tối ưu.", styles))
    slow_rows = [("Thời gian", "HTTP", "URL")] + [(f"{r['elapsed_ms']} ms", r["status"], r["path"]) for r in slow2500[:20]]
    story.append(mk_table(slow_rows, [0.85 * inch, 0.55 * inch, 5.0 * inch], styles))
    redirect_rows = [("HTTP", "URL gốc", "Final URL")] + [(r["status"], r["url"].replace("https://veltrixholding.com", ""), r["final_url"].replace("https://veltrixholding.com", "")) for r in redirects]
    story.append(mk_table(redirect_rows, [0.55 * inch, 2.65 * inch, 3.2 * inch], styles))

    story.append(p("4. Cart, checkout, shipping, payment", styles["h1"]))
    cart_item = cart["items"][0]["name"] if cart.get("items") else "Không có item"
    cart_rows = [
        ("Pass", "Add to cart", cart_item),
        ("Pass", "Cart total", "$189.00; total_shipping=$0.00; taxes=$0.00"),
        ("Pass", "Shipping methods", "; ".join(shipping_rates)),
        ("Fail", "Payment methods", f"payment_methods={cart.get('payment_methods')}; needs_payment={cart.get('needs_payment')}"),
        ("Review", "Gateway copy", "Footer hiển thị PayPal/VISA/Mastercard và secure checkout statement, nhưng checkout API chưa trả phương thức thanh toán."),
    ]
    story.append(mk_table([("Kết quả", "Hạng mục", "Ghi chú")] + cart_rows, [0.75 * inch, 1.45 * inch, 4.2 * inch], styles))

    story.append(PageBreak())
    story.append(p("5. Chính sách, nội dung, form, social", styles["h1"]))
    policy_rows = [
        ("Return Policy", "Có", "Chỉ nhận return cho defective/damaged/incorrect; report within 7 days."),
        ("Product Page", "Mâu thuẫn", "Mô tả sản phẩm ghi one-year warranty và 30-day return window on unworn pieces."),
        ("Shipping Policy", "Có", "U.S. only, processing 3-5 business days, standard 5-10 business days, expedited by request/checkout."),
        ("Privacy Policy", "Có", "Nêu payment processors, shipping carriers, cookies, access/correction/deletion."),
        ("Terms", "Có", "U.S. only, payment through third-party providers, order cancellation rights."),
        ("Contact", "Cần sửa", "Có email/phone/address, response 24-48 business hours, nhưng lỗi ký tự số ngày."),
    ]
    story.append(mk_table([("Trang", "Trạng thái", "Ghi chú")] + policy_rows, [1.15 * inch, 0.95 * inch, 4.3 * inch], styles))

    form_rows = [
        ("Search", "GET /?s=&post_type=product", "Header và mobile search."),
        ("Newsletter", "POST /wp-admin/admin-post.php", "action=maven_newsletter_signup; email required; chưa submit test."),
        ("Support form", "POST /wp-admin/admin-post.php", "action=maven_support_message; name/email/message required; subject optional; có honeypot."),
        ("Product review", "POST /wp-comments-post.php", "rating/comment/name/email required; chưa submit test."),
        ("Checkout block", "WooCommerce Store API", "JS-rendered checkout; cart API payment_methods rỗng trong snapshot."),
    ]
    story.append(mk_table([("Form", "Endpoint", "Ghi chú")] + form_rows, [1.2 * inch, 2.1 * inch, 3.1 * inch], styles))

    social_rows = [
        ("Instagram", "https://www.instagram.com/veltrixgroup/", "HTTP 200 trong lần kiểm"),
        ("Facebook", "https://www.facebook.com/veltrixgroup/", "HTTP 200; final URL viết hoa /Veltrixgroup/"),
        ("LinkedIn", "https://www.linkedin.com/company/veltrixgroup/", "Không có trong footer site; kiểm thử trả HTTP 999 do LinkedIn chặn bot"),
        ("RoyalKinzy.com", "https://royalkinzy.com/", "HTTP 200 trong lần kiểm, nhưng cần xác minh ownership/disclosure"),
    ]
    story.append(mk_table([("Nguồn", "URL", "Kết quả/Ghi chú")] + social_rows, [1.15 * inch, 2.7 * inch, 2.55 * inch], styles))

    security_rows = [
        ("HTTPS", "OK", "Trang chủ trả HTTP/2 200 qua HTTPS."),
        ("HSTS", "OK", "strict-transport-security max-age=31536000; includeSubDomains; preload."),
        ("CSP", "Basic", "content-security-policy: upgrade-insecure-requests."),
        ("Frame/Content", "OK", "x-frame-options=SAMEORIGIN; x-content-type-options=nosniff."),
        ("Referrer/Permissions", "OK", "strict-origin-when-cross-origin; geolocation/mic/camera disabled."),
        ("Hosting/cache", "Info", "LiteSpeed cache hit, Hostinger platform."),
    ]
    story.append(mk_table([("Hạng mục", "Kết quả", "Ghi chú")] + security_rows, [1.35 * inch, 0.85 * inch, 4.2 * inch], styles))

    story.append(p("6. Checklist sửa tổng hợp", styles["h1"]))
    checklist = [
        ("[ ]", "Payment", "Kết nối gateway, kiểm test checkout, đảm bảo card/PayPal hiện với user chưa login."),
        ("[ ]", "Policy", "Đồng bộ return/refund giữa product, policy, FAQ, terms, checkout, order email."),
        ("[ ]", "Content", "Xóa /hello-world/ và sửa lỗi Contact within [control character] days."),
        ("[ ]", "SEO", "Noindex/bỏ sitemap cho /customer-directory/; submit lại sitemap sau khi sửa."),
        ("[ ]", "Trust", "Bổ sung pháp nhân, business address, support flow, Royal Kinzy ownership/disclosure."),
        ("[ ]", "Performance", "Tối ưu cart/checkout/product/category chậm: JS payment, WooCommerce blocks, cache, ảnh, plugin."),
        ("[ ]", "Consent", "Nếu GTM dùng analytics/ads, rà banner cookie và privacy wording cho phù hợp."),
    ]
    story.append(mk_table([("Done", "Nhóm", "Việc cần làm")] + checklist, [0.55 * inch, 1.0 * inch, 4.85 * inch], styles))

    story.append(PageBreak())
    story.append(p("Phụ lục A. Toàn bộ 121 URL sitemap", styles["h1"]))
    story.append(p("Bảng này gom toàn bộ URL trong sitemap audit, gồm section, HTTP status, thời gian phản hồi và ghi chú redirect nếu có.", styles["body"]))
    url_table = [("#", "Section", "HTTP", "ms", "URL / ghi chú")]
    for idx, r in enumerate(sorted(rows, key=lambda x: (x["section"], x["path"])), 1):
        note = r["path"]
        if r["url"].rstrip("/") != r["final_url"].rstrip("/"):
            note += " -> " + r["final_url"].replace("https://veltrixholding.com", "")
        url_table.append((str(idx), r["section"], r["status"], r["elapsed_ms"], note))
    story.append(mk_table(url_table, [0.35 * inch, 1.05 * inch, 0.45 * inch, 0.55 * inch, 4.0 * inch], styles, font_key="tiny"))

    story.append(p("Phụ lục B. Giới hạn kiểm tra", styles["h1"]))
    for item in [
        "Không đăng nhập admin WordPress và không thay đổi cấu hình website.",
        "Không submit support/newsletter/review form để tránh tạo dữ liệu thật.",
        "Không đặt đơn thật; chỉ kiểm add-to-cart và Store API cart snapshot.",
        "Không xác minh pháp lý cuối cùng về sở hữu thương hiệu, giấy phép kinh doanh hoặc tài khoản payment.",
        "Tốc độ phản hồi đo bằng curl từ môi trường hiện tại; cần kiểm thêm Lighthouse/PageSpeed từ vùng khách hàng mục tiêu nếu tối ưu production.",
    ]:
        story.append(bullet(item, styles))

    doc.build(story, onFirstPage=draw_page, onLaterPages=draw_page)
    print(OUT_PDF)


if __name__ == "__main__":
    main()
