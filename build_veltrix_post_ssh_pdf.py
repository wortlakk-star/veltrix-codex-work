#!/usr/bin/env python3
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import LETTER
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


OUT_PDF = Path("bao-cao-sau-xu-ly-ssh-veltrixholding-2026-05-27.pdf")
FONT_PATH = Path("/Library/Fonts/Arial Unicode.ttf")

INK = colors.HexColor("#111827")
MUTED = colors.HexColor("#5B6470")
BLUE = colors.HexColor("#235C9B")
DARK_BLUE = colors.HexColor("#183E68")
BORDER = colors.HexColor("#D7DCE3")
LIGHT_GRAY = colors.HexColor("#F3F5F8")
LIGHT_BLUE = colors.HexColor("#EAF2FB")
LIGHT_GREEN = colors.HexColor("#E8F5ED")
LIGHT_GOLD = colors.HexColor("#FFF6DA")
LIGHT_RED = colors.HexColor("#FBEAEA")
GREEN = colors.HexColor("#1F7A3A")
GOLD = colors.HexColor("#8A6500")
RED = colors.HexColor("#9B1C1C")


def clean(value):
    text = str(value)
    text = "".join(ch for ch in text if ch in "\t\n\r" or ord(ch) >= 32)
    return escape(text)


def para(text, style):
    return Paragraph(clean(text), style)


def styles():
    pdfmetrics.registerFont(TTFont("ArialUnicode", str(FONT_PATH)))
    base = getSampleStyleSheet()
    return {
        "title": ParagraphStyle(
            "title",
            parent=base["Title"],
            fontName="ArialUnicode",
            fontSize=20,
            leading=24,
            alignment=TA_LEFT,
            textColor=INK,
            spaceAfter=5,
        ),
        "subtitle": ParagraphStyle(
            "subtitle",
            parent=base["Normal"],
            fontName="ArialUnicode",
            fontSize=10.5,
            leading=13,
            textColor=MUTED,
            spaceAfter=10,
        ),
        "h1": ParagraphStyle(
            "h1",
            parent=base["Heading1"],
            fontName="ArialUnicode",
            fontSize=14,
            leading=17,
            textColor=BLUE,
            spaceBefore=12,
            spaceAfter=6,
        ),
        "h2": ParagraphStyle(
            "h2",
            parent=base["Heading2"],
            fontName="ArialUnicode",
            fontSize=11.5,
            leading=14,
            textColor=DARK_BLUE,
            spaceBefore=8,
            spaceAfter=5,
        ),
        "body": ParagraphStyle(
            "body",
            parent=base["Normal"],
            fontName="ArialUnicode",
            fontSize=9.2,
            leading=11.7,
            textColor=INK,
            spaceAfter=3,
        ),
        "small": ParagraphStyle(
            "small",
            parent=base["Normal"],
            fontName="ArialUnicode",
            fontSize=7.8,
            leading=9.8,
            textColor=INK,
            wordWrap="CJK",
        ),
        "muted": ParagraphStyle(
            "muted",
            parent=base["Normal"],
            fontName="ArialUnicode",
            fontSize=7.7,
            leading=9.6,
            textColor=MUTED,
            wordWrap="CJK",
        ),
        "green": ParagraphStyle(
            "green",
            parent=base["Normal"],
            fontName="ArialUnicode",
            fontSize=7.8,
            leading=9.8,
            textColor=GREEN,
            wordWrap="CJK",
        ),
        "gold": ParagraphStyle(
            "gold",
            parent=base["Normal"],
            fontName="ArialUnicode",
            fontSize=7.8,
            leading=9.8,
            textColor=GOLD,
            wordWrap="CJK",
        ),
        "red": ParagraphStyle(
            "red",
            parent=base["Normal"],
            fontName="ArialUnicode",
            fontSize=7.8,
            leading=9.8,
            textColor=RED,
            wordWrap="CJK",
        ),
    }


def draw_page(canvas, doc):
    canvas.saveState()
    canvas.setFillColor(colors.white)
    canvas.rect(0, 0, LETTER[0], LETTER[1], stroke=0, fill=1)
    canvas.setFont("ArialUnicode", 8)
    canvas.setFillColor(MUTED)
    canvas.drawString(inch, 10.35 * inch, "Báo cáo xử lý SSH Veltrixholding.com")
    canvas.drawRightString(7.5 * inch, 0.55 * inch, f"Trang {doc.page}")
    canvas.drawString(inch, 0.55 * inch, "Ngày xử lý: 27/05/2026 | Không lưu mật khẩu SSH trong báo cáo")
    canvas.setStrokeColor(BORDER)
    canvas.line(inch, 10.25 * inch, 7.5 * inch, 10.25 * inch)
    canvas.restoreState()


def table(data, col_widths, st, header=True, font_key="small"):
    converted = []
    for r, row in enumerate(data):
        cells = []
        for c, value in enumerate(row):
            key = font_key
            marker = str(value).lower()
            if r > 0 and c == 0:
                if marker in {"đã sửa", "ok", "pass"}:
                    key = "green"
                elif marker in {"còn lại", "cần làm", "review"}:
                    key = "gold"
                elif marker in {"fail", "chưa xử lý"}:
                    key = "red"
            cells.append(para(value, st[key]))
        converted.append(cells)
    tbl = Table(converted, colWidths=col_widths, hAlign="LEFT", repeatRows=1 if header else 0, splitByRow=1)
    commands = [
        ("GRID", (0, 0), (-1, -1), 0.35, BORDER),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 5),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]
    if header:
        commands.append(("BACKGROUND", (0, 0), (-1, 0), LIGHT_GRAY))
    tbl.setStyle(TableStyle(commands))
    return tbl


def bullet(text, st):
    return Paragraph("&bull;&nbsp;" + clean(text), st["body"])


def main():
    st = styles()
    doc = SimpleDocTemplate(
        str(OUT_PDF),
        pagesize=LETTER,
        leftMargin=inch,
        rightMargin=inch,
        topMargin=0.95 * inch,
        bottomMargin=0.85 * inch,
        title="Báo cáo sau xử lý SSH Veltrixholding",
    )
    story = []

    story.append(para("BÁO CÁO SAU XỬ LÝ SSH", st["title"]))
    story.append(para("Website: https://veltrixholding.com/ | Thời điểm xử lý: 27/05/2026 | Phạm vi: lỗi nội dung, sitemap/SEO, tình trạng thanh toán và kiểm tra lại sau khi sửa", st["subtitle"]))
    story.append(
        table(
            [
                ("Hạng mục", "Kết luận ngắn"),
                ("Đã xử lý trên server", "Sửa lỗi Contact, ẩn bài Hello World, đồng bộ mô tả return trên 54 sản phẩm, loại customer-directory khỏi sitemap và purge cache."),
                ("Vẫn cần thao tác admin", "Cổng thanh toán vẫn đang tắt hoặc chưa cấu hình. Không nên tự bật COD/PayPal/thẻ khi chưa xác nhận tài khoản và quy trình nhận tiền."),
                ("Sao lưu", "/home/u469659181/backups/codex-20260527-1708"),
                ("Bảo mật", "Không ghi mật khẩu SSH trong PDF. Nên đổi mật khẩu sau khi hoàn tất vì mật khẩu đã được chia sẻ trong cuộc trò chuyện."),
            ],
            [1.65 * inch, 4.75 * inch],
            st,
        )
    )

    story.append(para("1. Các lỗi đã xử lý", st["h1"]))
    story.append(
        table(
            [
                ("Trạng thái", "Khu vực", "Việc đã làm", "Bằng chứng kiểm tra lại"),
                ("Đã sửa", "Trang Contact", "Sửa ký tự lỗi trong câu báo hàng lỗi thành 'within 7 days of delivery'.", "HTML live đã hiển thị đúng 'within 7 days of delivery'; kiểm tra ký tự control trả 0."),
                ("Đã sửa", "Bài mặc định WordPress", "Chuyển post ID 1 'Hello world!' sang trạng thái draft.", "https://veltrixholding.com/hello-world/ hiện trả HTTP 404."),
                ("Đã sửa", "Mô tả sản phẩm / Return policy", "Thay câu '30-day return window on unworn pieces' bằng nội dung khớp chính sách: chỉ nhận hàng lỗi, hỏng hoặc giao sai trong 7 ngày.", "Thực hiện 54 thay thế; số lần còn lại của câu cũ = 0; số lần xuất hiện câu mới = 54."),
                ("Đã sửa", "Customer directory", "Thêm MU plugin để loại customer-directory khỏi sitemap trang và thêm noindex/nofollow khi trang này được render trực tiếp.", "Sitemap page sau purge không còn chứa 'customer-directory' hoặc 'hello-world'. URL vẫn chuyển về My Account như trước."),
                ("Đã sửa", "Cache", "Flush object cache và purge LiteSpeed cache toàn site sau khi đổi nội dung.", "WP-CLI báo cache flush và litespeed-purge all thành công."),
            ],
            [0.78 * inch, 1.15 * inch, 2.35 * inch, 2.12 * inch],
            st,
        )
    )

    story.append(para("2. Thanh toán và đơn hàng", st["h1"]))
    story.append(para("Phần này chưa thể sửa an toàn qua SSH vì cần tài khoản thanh toán, xác thực doanh nghiệp và lựa chọn phương thức nhận tiền. Kết quả kiểm tra cổng thanh toán WooCommerce sau khi SSH:", st["body"]))
    story.append(
        table(
            [
                ("Trạng thái", "Cổng thanh toán", "Kết quả"),
                ("Còn lại", "WooPayments / Card", "woocommerce_payments = no; các phương thức con của WooPayments đều no."),
                ("Còn lại", "PayPal", "ppcp-gateway = no."),
                ("Còn lại", "Bank transfer / Cheque / COD", "bacs=no, cheque=no, cod=no."),
                ("Còn lại", "API giỏ hàng WooCommerce", "needs_payment=true nhưng payment_methods=[] trong snapshot audit."),
            ],
            [0.85 * inch, 1.65 * inch, 3.9 * inch],
            st,
        )
    )
    for item in [
        "Vào WooCommerce > Settings > Payments để kết nối và bật gateway thật.",
        "Sau khi bật gateway, kiểm thử checkout bằng user chưa đăng nhập trên mobile và desktop.",
        "Nếu dùng PayPal/WooPayments, kiểm tra tài khoản doanh nghiệp, tiền tệ, webhook, chế độ sandbox/live và payout.",
    ]:
        story.append(bullet(item, st))

    story.append(para("3. Kiểm tra link và tốc độ sau xử lý", st["h1"]))
    story.append(
        table(
            [
                ("Mục kiểm tra", "Kết quả"),
                ("Sitemap index", "HTTP 200 sau purge cache."),
                ("Sitemap page", "HTTP 200; không còn chứa 'customer-directory' hoặc 'hello-world' trong file kiểm tra."),
                ("Hello World URL", "HTTP 404, đúng kỳ vọng sau khi post đã draft."),
                ("Customer Directory URL", "HTTP 200, final URL về /my-account/?redirect_to=...; không công khai nội dung danh bạ."),
                ("Tải server", "Trong lúc SSH, server load khoảng 24.x; nên theo dõi tài nguyên hosting nếu cart/checkout vẫn chậm."),
            ],
            [1.55 * inch, 4.85 * inch],
            st,
        )
    )

    story.append(para("4. Bản sao lưu và thay đổi kỹ thuật", st["h1"]))
    story.append(para("Bản sao lưu trước khi sửa được lưu trên server tại:", st["body"]))
    story.append(para("/home/u469659181/backups/codex-20260527-1708", st["h2"]))
    story.append(
        table(
            [
                ("Loại sao lưu", "File"),
                ("Bài/trang", "post-1-hello-world.json, page-881-customer-directory.json, page-433-contact-before.json, page-436-return-before.json"),
                ("Sản phẩm", "products-before.json"),
                ("Code mới", "wp-content/mu-plugins/vgc-audit-sitemap-noindex.php"),
            ],
            [1.25 * inch, 5.15 * inch],
            st,
        )
    )

    story.append(para("5. Ghi chú rủi ro còn lại", st["h1"]))
    for item in [
        "Thanh toán vẫn là lỗi chặn đơn hàng: khách có thể thêm vào cart nhưng không thấy phương thức thanh toán nếu gateway chưa bật.",
        "WP-CLI có cảnh báo PHP từ WooCommerce CLI/helper trong lúc chạy lệnh. Đây không phải lỗi fatal, nhưng nên kiểm tra plugin update/log nếu admin thấy cảnh báo tương tự.",
        "Sở hữu/công bố quyền sở hữu Royal Kinzy và phần đồng ý cookie vẫn cần rà chính sách; không thể xác minh hoàn toàn bằng SSH.",
        "Nên đổi mật khẩu SSH đã chia sẻ, hoặc tắt SSH nếu không còn dùng.",
    ]:
        story.append(bullet(item, st))

    doc.build(story, onFirstPage=draw_page, onLaterPages=draw_page)
    print(OUT_PDF)


if __name__ == "__main__":
    main()
