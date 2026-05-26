#!/usr/bin/env python3
import csv
import json
from pathlib import Path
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


OUT_PDF = Path("bao-cao-kiem-tra-veltrixholding-2026-05-26.pdf")
CSV_PATH = Path("sitemap_audit_results.csv")
CART_API_PATH = Path("html/cart_api.json")
FONT_PATH = Path("/Library/Fonts/Arial Unicode.ttf")

BLUE = colors.HexColor("#2E74B5")
DARK_BLUE = colors.HexColor("#1F4D78")
INK = colors.HexColor("#121212")
MUTED = colors.HexColor("#595959")
LIGHT_GRAY = colors.HexColor("#F2F4F7")
LIGHT_BLUE = colors.HexColor("#E8EEF5")
RED = colors.HexColor("#9B1C1C")
GOLD = colors.HexColor("#7A5A00")
BORDER = colors.HexColor("#D6DAE1")


def safe_text(value):
    text = str(value)
    text = "".join(ch for ch in text if ch in "\t\n\r" or ord(ch) >= 32)
    return escape(text)


def p(text, style):
    return Paragraph(safe_text(text), style)


def load_data():
    rows = list(csv.DictReader(CSV_PATH.open()))
    bad = [r for r in rows if not r["status"] or int(r["status"]) >= 400]
    redirects = [r for r in rows if r["url"].rstrip("/") != r["final_url"].rstrip("/")]
    slow = sorted([r for r in rows if int(r["elapsed_ms"]) >= 2500], key=lambda r: int(r["elapsed_ms"]), reverse=True)
    cart = json.loads(CART_API_PATH.read_text(encoding="utf-8"))
    return rows, bad, redirects, slow, cart


def make_styles():
    pdfmetrics.registerFont(TTFont("ArialUnicode", str(FONT_PATH)))
    base = getSampleStyleSheet()
    styles = {
        "title": ParagraphStyle(
            "title",
            parent=base["Title"],
            fontName="ArialUnicode",
            fontSize=22,
            leading=26,
            textColor=INK,
            alignment=TA_LEFT,
            spaceAfter=5,
        ),
        "subtitle": ParagraphStyle(
            "subtitle",
            parent=base["Normal"],
            fontName="ArialUnicode",
            fontSize=12,
            leading=15,
            textColor=MUTED,
            spaceAfter=12,
        ),
        "h1": ParagraphStyle(
            "h1",
            parent=base["Heading1"],
            fontName="ArialUnicode",
            fontSize=15,
            leading=18,
            textColor=BLUE,
            spaceBefore=14,
            spaceAfter=7,
        ),
        "body": ParagraphStyle(
            "body",
            parent=base["Normal"],
            fontName="ArialUnicode",
            fontSize=10,
            leading=13,
            textColor=INK,
            spaceAfter=6,
        ),
        "small": ParagraphStyle(
            "small",
            parent=base["Normal"],
            fontName="ArialUnicode",
            fontSize=8.2,
            leading=10.2,
            textColor=INK,
        ),
        "small_red": ParagraphStyle(
            "small_red",
            parent=base["Normal"],
            fontName="ArialUnicode",
            fontSize=8.2,
            leading=10.2,
            textColor=RED,
        ),
        "small_gold": ParagraphStyle(
            "small_gold",
            parent=base["Normal"],
            fontName="ArialUnicode",
            fontSize=8.2,
            leading=10.2,
            textColor=GOLD,
        ),
        "header": ParagraphStyle(
            "header",
            parent=base["Normal"],
            fontName="ArialUnicode",
            fontSize=8,
            leading=10,
            textColor=MUTED,
        ),
    }
    return styles


def draw_page(canvas, doc):
    canvas.saveState()
    canvas.setFillColor(colors.white)
    canvas.rect(0, 0, LETTER[0], LETTER[1], stroke=0, fill=1)
    canvas.setFont("ArialUnicode", 8)
    canvas.setFillColor(MUTED)
    canvas.drawString(inch, 10.35 * inch, "Veltrixholding.com audit")
    canvas.drawRightString(7.5 * inch, 0.55 * inch, f"Trang {doc.page}")
    canvas.drawString(inch, 0.55 * inch, "Prepared for internal remediation | 26/05/2026")
    canvas.setStrokeColor(BORDER)
    canvas.line(inch, 10.25 * inch, 7.5 * inch, 10.25 * inch)
    canvas.restoreState()


def table(data, col_widths, styles, header=True):
    converted = []
    for r, row in enumerate(data):
        cells = []
        for c, value in enumerate(row):
            if r > 0 and c == 0 and str(value).lower() in {"critical", "high"}:
                st = styles["small_red"]
            elif r > 0 and c == 0 and str(value).lower() == "medium":
                st = styles["small_gold"]
            else:
                st = styles["small"]
            cells.append(p(value, st))
        converted.append(cells)
    t = Table(converted, colWidths=col_widths, hAlign="LEFT", repeatRows=1 if header else 0)
    commands = [
        ("GRID", (0, 0), (-1, -1), 0.45, BORDER),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 5),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]
    if header:
        commands.extend(
            [
                ("BACKGROUND", (0, 0), (-1, 0), LIGHT_GRAY),
                ("TEXTCOLOR", (0, 0), (-1, 0), INK),
            ]
        )
    t.setStyle(TableStyle(commands))
    return t


def bullet(text, styles):
    return Paragraph("&bull;&nbsp;" + safe_text(text), styles["body"])


def main():
    rows, bad, redirects, slow, cart = load_data()
    styles = make_styles()
    doc = SimpleDocTemplate(
        str(OUT_PDF),
        pagesize=LETTER,
        rightMargin=inch,
        leftMargin=inch,
        topMargin=0.95 * inch,
        bottomMargin=0.85 * inch,
        title="Báo cáo kiểm tra Veltrixholding",
    )

    story = []
    story.append(p("BÁO CÁO KIỂM TRA WEBSITE", styles["title"]))
    story.append(p("https://veltrixholding.com/ | Kiểm tra live ngày 26/05/2026", styles["subtitle"]))
    story.append(
        table(
            [
                ("Phạm vi", "Sitemap public, trang chính, sản phẩm, cart/checkout, form liên hệ, chính sách, social link"),
                ("Kết quả link", f"{len(rows)} URL trong sitemap; lỗi HTTP 404/500: {len(bad)}"),
                ("Luồng mua hàng", "Thêm sản phẩm vào giỏ thành công; cần sửa cấu hình payment gateway"),
                ("File dữ liệu", "sitemap_audit_results.csv và html/cart_api.json trong workspace"),
            ],
            [1.25 * inch, 5.15 * inch],
            styles,
            header=False,
        )
    )
    story.append(Spacer(1, 10))
    story.append(
        KeepTogether(
            [
                table(
                    [
                        (
                            "Kết luận ngắn",
                            "Không thấy link 404/500 trong sitemap, nhưng website có lỗi cần sửa trước khi chạy ads hoặc nhận đơn: payment gateway chưa hiện phương thức thanh toán khả dụng, chính sách return mâu thuẫn, còn bài WordPress mặc định public, và có lỗi ký tự trên trang Contact.",
                        )
                    ],
                    [1.35 * inch, 5.05 * inch],
                    styles,
                    header=False,
                )
            ]
        )
    )

    story.append(p("1. Việc cần sửa trước", styles["h1"]))
    issues = [
        (
            "Critical",
            "Checkout có rủi ro không thanh toán được",
            "Cart API: needs_payment=true nhưng payment_methods=[]; HTML WooPayments có publishableKey/accountId null.",
            "Cấu hình lại PayPal/WooPayments/Stripe, đặt đơn sandbox hoặc live test nhỏ, kiểm tra checkout có hiện Card/PayPal.",
        ),
        (
            "High",
            "Return policy mâu thuẫn",
            "Policy chỉ nhận hàng lỗi/hỏng/sai và báo trong 7 ngày; mô tả sản phẩm nói 30-day return window on unworn pieces.",
            "Chọn một chính sách duy nhất rồi đồng bộ Product, FAQ, Terms, Return Policy và email order.",
        ),
        (
            "High",
            "Bài WordPress mặc định còn public",
            "URL /hello-world/ vẫn trả 200 và hiển thị nội dung Welcome to WordPress.",
            "Xóa bài, chuyển draft, hoặc noindex. Cập nhật sitemap sau khi xóa.",
        ),
        (
            "Medium",
            "Trang Contact có ký tự lỗi",
            "Dòng contact ghi lỗi ký tự thay cho số ngày: within [control character] days of delivery.",
            "Sửa thành số ngày rõ ràng, ví dụ within 7 days of delivery, và kiểm lại tiếng Anh/tiếng Việt.",
        ),
        (
            "Medium",
            "Customer directory không nên public trong sitemap",
            "/customer-directory/ redirect về /my-account/?redirect_to=... và chậm nhất trong audit.",
            "Đặt noindex, bỏ khỏi sitemap, hoặc ẩn nếu chỉ dùng cho user đã đăng nhập.",
        ),
        (
            "Medium",
            "Rủi ro nhận diện thương hiệu Royal Kinzy",
            "Site ghi Royal Kinzy là sub-brand của Veltrix; bên ngoài có hồ sơ Royal Kinzy khác. Chưa xác minh quyền sở hữu trong audit này.",
            "Nếu có quyền sở hữu/ủy quyền, bổ sung disclosure rõ. Nếu không, đổi brand hoặc chuẩn bị bằng chứng pháp lý.",
        ),
    ]
    story.append(table([("Mức", "Vấn đề", "Bằng chứng", "Cách sửa")] + issues, [0.72 * inch, 1.50 * inch, 2.05 * inch, 2.13 * inch], styles))

    story.append(p("2. Link và tốc độ", styles["h1"]))
    story.append(bullet(f"Đã kiểm {len(rows)} URL trong sitemap WordPress: không phát hiện URL trả 404 hoặc 500.", styles))
    story.append(bullet(f"Có {len(redirects)} URL redirect đáng chú ý: /customer-directory/ về trang account login.", styles))
    story.append(bullet("Ngưỡng đánh dấu chậm: từ 2.5 giây trở lên theo curl/sitemap audit. Kết quả có thể thay đổi theo mạng và cache.", styles))

    speed_rows = []
    for r in slow[:12]:
        speed_rows.append((r["elapsed_ms"] + " ms", r["status"], r["url"].replace("https://veltrixholding.com", "")))
    story.append(table([("Thời gian", "HTTP", "URL")] + speed_rows, [0.85 * inch, 0.6 * inch, 4.95 * inch], styles))

    story.append(p("3. Luồng đơn hàng", styles["h1"]))
    cart_item = cart["items"][0]["name"] if cart.get("items") else "Không có item"
    shipping_rates = []
    for package in cart.get("shipping_rates", []):
        for rate in package.get("shipping_rates", []):
            price = int(rate["price"]) / 100
            shipping_rates.append(f"{rate['name']} (${price:.2f})")
    order_rows = [
        ("Thêm vào giỏ", "Pass", cart_item),
        ("Tổng cart", "Pass", "$189.00, shipping mặc định $0.00"),
        ("Shipping", "Pass", "; ".join(shipping_rates)),
        ("Payment methods", "Fail", f"payment_methods={cart.get('payment_methods', [])}; needs_payment={cart.get('needs_payment')}"),
    ]
    story.append(table([("Hạng mục", "Kết quả", "Ghi chú")] + order_rows, [1.35 * inch, 0.8 * inch, 4.25 * inch], styles))

    story.append(p("4. Checklist sửa", styles["h1"]))
    checklist = [
        ("[ ]", "Payment", "Kết nối gateway, kiểm tra sandbox/live test, đảm bảo Card/PayPal hiện trên checkout."),
        ("[ ]", "Policy", "Đồng bộ return/refund giữa product, policy, FAQ, terms và checkout/email."),
        ("[ ]", "Content", "Xóa /hello-world/ và sửa lỗi ký tự trên Contact."),
        ("[ ]", "SEO", "Bỏ /customer-directory/ khỏi sitemap hoặc đặt noindex; submit lại sitemap."),
        ("[ ]", "Trust", "Bổ sung ownership/disclosure cho Royal Kinzy và thông tin pháp nhân nếu chạy ads/payment review."),
        ("[ ]", "Performance", "Tối ưu cart/checkout/product: cache tĩnh, giảm script không cần thiết, kiểm tra WooCommerce blocks/payment scripts."),
    ]
    story.append(table([("Done", "Nhóm", "Việc cần làm")] + checklist, [0.55 * inch, 1.0 * inch, 4.85 * inch], styles))

    story.append(PageBreak())
    story.append(p("5. Giới hạn kiểm tra", styles["h1"]))
    for item in [
        "Không đăng nhập admin WordPress và không sửa trực tiếp website trong lần kiểm tra này.",
        "Không submit form support/newsletter để tránh gửi dữ liệu thật.",
        "Không đặt đơn thật; chỉ kiểm thêm sản phẩm vào cart và đọc Store API.",
        "Không xác minh pháp lý cuối cùng về quyền sở hữu thương hiệu hoặc giấy phép kinh doanh; đây là rủi ro cần chủ site đối chiếu giấy tờ.",
    ]:
        story.append(bullet(item, styles))

    story.append(p("6. Tệp kèm theo", styles["h1"]))
    story.append(bullet("sitemap_audit_results.csv: danh sách 121 URL sitemap, HTTP status, thời gian phản hồi, final URL.", styles))
    story.append(bullet("html/cart_api.json: dữ liệu cart sau khi thêm thử sản phẩm, gồm shipping_rates và payment_methods.", styles))

    doc.build(story, onFirstPage=draw_page, onLaterPages=draw_page)
    print(OUT_PDF)


if __name__ == "__main__":
    main()
