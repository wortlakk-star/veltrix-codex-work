#!/usr/bin/env python3
import csv
import json
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor


OUT_DOCX = Path("bao-cao-kiem-tra-veltrixholding-2026-05-26.docx")
CSV_PATH = Path("sitemap_audit_results.csv")
CART_API_PATH = Path("html/cart_api.json")

BLUE = RGBColor(46, 116, 181)
DARK_BLUE = RGBColor(31, 77, 120)
INK = RGBColor(18, 18, 18)
MUTED = RGBColor(89, 89, 89)
LIGHT_GRAY = "F2F4F7"
LIGHT_BLUE = "E8EEF5"
RED = RGBColor(155, 28, 28)
GOLD = RGBColor(122, 90, 0)


def safe_text(value):
    text = str(value)
    return "".join(ch for ch in text if ch in "\t\n\r" or ord(ch) >= 32)


def set_run_font(run, size=None, color=None, bold=None, italic=None):
    run.font.name = "Calibri"
    run._element.rPr.rFonts.set(qn("w:ascii"), "Calibri")
    run._element.rPr.rFonts.set(qn("w:hAnsi"), "Calibri")
    run._element.rPr.rFonts.set(qn("w:eastAsia"), "Calibri")
    if size is not None:
        run.font.size = Pt(size)
    if color is not None:
        run.font.color.rgb = color
    if bold is not None:
        run.bold = bold
    if italic is not None:
        run.italic = italic


def set_paragraph_spacing(paragraph, before=0, after=6, line=1.10):
    paragraph.paragraph_format.space_before = Pt(before)
    paragraph.paragraph_format.space_after = Pt(after)
    paragraph.paragraph_format.line_spacing = line


def add_para(doc, text="", size=11, color=INK, bold=False, italic=False, after=6, before=0, align=None, style=None):
    p = doc.add_paragraph(style=style)
    if align is not None:
        p.alignment = align
    set_paragraph_spacing(p, before=before, after=after)
    r = p.add_run(text)
    set_run_font(r, size=size, color=color, bold=bold, italic=italic)
    return p


def add_heading(doc, text, level=1):
    style = f"Heading {level}"
    p = doc.add_paragraph(style=style)
    r = p.add_run(text)
    if level == 1:
        set_run_font(r, 16, BLUE, True)
        set_paragraph_spacing(p, before=16, after=8)
    elif level == 2:
        set_run_font(r, 13, BLUE, True)
        set_paragraph_spacing(p, before=12, after=6)
    else:
        set_run_font(r, 12, DARK_BLUE, True)
        set_paragraph_spacing(p, before=8, after=4)
    return p


def paragraph_border_bottom(paragraph, color="2E74B5", size="10", space="1"):
    p_pr = paragraph._p.get_or_add_pPr()
    p_bdr = p_pr.find(qn("w:pBdr"))
    if p_bdr is None:
        p_bdr = OxmlElement("w:pBdr")
        p_pr.append(p_bdr)
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), size)
    bottom.set(qn("w:space"), space)
    bottom.set(qn("w:color"), color)
    p_bdr.append(bottom)


def set_cell_shading(cell, fill):
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = tc_pr.find(qn("w:shd"))
    if shd is None:
        shd = OxmlElement("w:shd")
        tc_pr.append(shd)
    shd.set(qn("w:fill"), fill)


def set_cell_margins(cell, top=80, start=120, bottom=80, end=120):
    tc_pr = cell._tc.get_or_add_tcPr()
    tc_mar = tc_pr.find(qn("w:tcMar"))
    if tc_mar is None:
        tc_mar = OxmlElement("w:tcMar")
        tc_pr.append(tc_mar)
    for edge, value in (("top", top), ("start", start), ("bottom", bottom), ("end", end)):
        node = tc_mar.find(qn(f"w:{edge}"))
        if node is None:
            node = OxmlElement(f"w:{edge}")
            tc_mar.append(node)
        node.set(qn("w:w"), str(value))
        node.set(qn("w:type"), "dxa")


def set_cell_width(cell, width_dxa):
    tc_pr = cell._tc.get_or_add_tcPr()
    tc_w = tc_pr.find(qn("w:tcW"))
    if tc_w is None:
        tc_w = OxmlElement("w:tcW")
        tc_pr.append(tc_w)
    tc_w.set(qn("w:w"), str(width_dxa))
    tc_w.set(qn("w:type"), "dxa")


def set_table_fixed_width(table, widths):
    tbl = table._tbl
    tbl_pr = tbl.tblPr
    tbl_w = tbl_pr.find(qn("w:tblW"))
    if tbl_w is None:
        tbl_w = OxmlElement("w:tblW")
        tbl_pr.append(tbl_w)
    tbl_w.set(qn("w:w"), str(sum(widths)))
    tbl_w.set(qn("w:type"), "dxa")

    layout = tbl_pr.find(qn("w:tblLayout"))
    if layout is None:
        layout = OxmlElement("w:tblLayout")
        tbl_pr.append(layout)
    layout.set(qn("w:type"), "fixed")

    tbl_ind = tbl_pr.find(qn("w:tblInd"))
    if tbl_ind is None:
        tbl_ind = OxmlElement("w:tblInd")
        tbl_pr.append(tbl_ind)
    tbl_ind.set(qn("w:w"), "120")
    tbl_ind.set(qn("w:type"), "dxa")

    grid = tbl.find(qn("w:tblGrid"))
    if grid is None:
        grid = OxmlElement("w:tblGrid")
        tbl.insert(0, grid)
    for child in list(grid):
        grid.remove(child)
    for width in widths:
        col = OxmlElement("w:gridCol")
        col.set(qn("w:w"), str(width))
        grid.append(col)

    for row in table.rows:
        for idx, cell in enumerate(row.cells):
            if idx < len(widths):
                set_cell_width(cell, widths[idx])
                set_cell_margins(cell)
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER


def add_table(doc, headers, rows, widths, header_fill=LIGHT_GRAY, font_size=9.5):
    table = doc.add_table(rows=1, cols=len(headers))
    table.alignment = WD_TABLE_ALIGNMENT.LEFT
    table.style = "Table Grid"
    hdr = table.rows[0].cells
    for idx, text in enumerate(headers):
        set_cell_shading(hdr[idx], header_fill)
        p = hdr[idx].paragraphs[0]
        set_paragraph_spacing(p, after=0, line=1.05)
        r = p.add_run(text)
        set_run_font(r, size=font_size, color=INK, bold=True)
    for row_values in rows:
        cells = table.add_row().cells
        for idx, text in enumerate(row_values):
            p = cells[idx].paragraphs[0]
            set_paragraph_spacing(p, after=0, line=1.05)
            r = p.add_run(safe_text(text))
            color = INK
            bold = False
            if idx == 0 and str(text).lower() in {"critical", "high"}:
                color = RED
                bold = True
            elif idx == 0 and str(text).lower() == "medium":
                color = GOLD
                bold = True
            set_run_font(r, size=font_size, color=color, bold=bold)
    set_table_fixed_width(table, widths)
    doc.add_paragraph().paragraph_format.space_after = Pt(4)
    return table


def add_callout(doc, title, body):
    table = doc.add_table(rows=1, cols=1)
    table.alignment = WD_TABLE_ALIGNMENT.LEFT
    table.style = "Table Grid"
    cell = table.cell(0, 0)
    set_cell_shading(cell, LIGHT_BLUE)
    set_cell_margins(cell, top=140, bottom=140, start=160, end=160)
    set_cell_width(cell, 9360)
    p = cell.paragraphs[0]
    set_paragraph_spacing(p, after=3, line=1.10)
    rt = p.add_run(title)
    set_run_font(rt, 11, DARK_BLUE, True)
    p2 = cell.add_paragraph()
    set_paragraph_spacing(p2, after=0, line=1.10)
    rb = p2.add_run(body)
    set_run_font(rb, 10.5, INK)
    set_table_fixed_width(table, [9360])
    doc.add_paragraph().paragraph_format.space_after = Pt(2)


def add_bullet(doc, text):
    p = doc.add_paragraph(style="List Bullet")
    set_paragraph_spacing(p, after=4, line=1.167)
    r = p.add_run(text)
    set_run_font(r, 10.5, INK)


def apply_styles(doc):
    section = doc.sections[0]
    section.page_width = Inches(8.5)
    section.page_height = Inches(11)
    section.top_margin = Inches(1)
    section.bottom_margin = Inches(1)
    section.left_margin = Inches(1)
    section.right_margin = Inches(1)
    section.header_distance = Inches(0.492)
    section.footer_distance = Inches(0.492)

    normal = doc.styles["Normal"]
    normal.font.name = "Calibri"
    normal._element.rPr.rFonts.set(qn("w:ascii"), "Calibri")
    normal._element.rPr.rFonts.set(qn("w:hAnsi"), "Calibri")
    normal.font.size = Pt(11)
    normal.paragraph_format.space_after = Pt(6)
    normal.paragraph_format.line_spacing = 1.10

    for i, size, color in [(1, 16, BLUE), (2, 13, BLUE), (3, 12, DARK_BLUE)]:
        style = doc.styles[f"Heading {i}"]
        style.font.name = "Calibri"
        style._element.rPr.rFonts.set(qn("w:ascii"), "Calibri")
        style._element.rPr.rFonts.set(qn("w:hAnsi"), "Calibri")
        style.font.size = Pt(size)
        style.font.color.rgb = color
        style.font.bold = True


def read_results():
    rows = list(csv.DictReader(CSV_PATH.open()))
    bad = [r for r in rows if not r["status"] or int(r["status"]) >= 400]
    redirects = [r for r in rows if r["url"].rstrip("/") != r["final_url"].rstrip("/")]
    slow = sorted([r for r in rows if int(r["elapsed_ms"]) >= 2500], key=lambda r: int(r["elapsed_ms"]), reverse=True)
    cart = json.loads(CART_API_PATH.read_text(encoding="utf-8"))
    return rows, bad, redirects, slow, cart


def main():
    rows, bad, redirects, slow, cart = read_results()
    doc = Document()
    apply_styles(doc)
    section = doc.sections[0]
    section.header.paragraphs[0].text = "Veltrixholding.com audit"
    set_run_font(section.header.paragraphs[0].runs[0], 9, MUTED)
    section.footer.paragraphs[0].text = "Prepared for internal remediation | 26/05/2026"
    set_run_font(section.footer.paragraphs[0].runs[0], 9, MUTED)

    add_para(doc, "BÁO CÁO KIỂM TRA WEBSITE", 23, INK, bold=True, after=4)
    add_para(doc, "https://veltrixholding.com/ | Kiểm tra live ngày 26/05/2026", 13, MUTED, after=10)
    meta = doc.add_table(rows=4, cols=2)
    meta.style = "Table Grid"
    meta_rows = [
        ("Phạm vi", "Sitemap public, trang chính, sản phẩm, cart/checkout, form liên hệ, chính sách, social link"),
        ("Kết quả link", f"{len(rows)} URL trong sitemap; lỗi HTTP 404/500: {len(bad)}"),
        ("Luồng mua hàng", "Thêm sản phẩm vào giỏ thành công; cần sửa cấu hình payment gateway"),
        ("File dữ liệu", "sitemap_audit_results.csv và html/cart_api.json trong workspace"),
    ]
    for row, (label, value) in zip(meta.rows, meta_rows):
        for idx, text in enumerate((label, value)):
            cell = row.cells[idx]
            set_cell_margins(cell)
            p = cell.paragraphs[0]
            set_paragraph_spacing(p, after=0)
            r = p.add_run(text)
            set_run_font(r, 9.8, INK if idx else DARK_BLUE, bold=(idx == 0))
    set_table_fixed_width(meta, [1800, 7560])

    rule = doc.add_paragraph()
    paragraph_border_bottom(rule)
    set_paragraph_spacing(rule, before=6, after=10)

    add_callout(
        doc,
        "Kết luận ngắn",
        "Không thấy link 404/500 trong sitemap, nhưng website có lỗi cần sửa trước khi chạy ads hoặc nhận đơn: payment gateway chưa hiện phương thức thanh toán khả dụng, chính sách return mâu thuẫn, còn bài WordPress mặc định public, và có lỗi ký tự trên trang Contact.",
    )

    add_heading(doc, "1. Việc cần sửa trước", 1)
    issue_rows = [
        (
            "Critical",
            "Checkout có rủi ro không thanh toán được",
            "Cart API: needs_payment=true nhưng payment_methods=[]; HTML WooPayments có publishableKey/accountId null.",
            "Cấu hình lại PayPal/WooPayments/Stripe, đặt đơn sandbox hoặc live test nhỏ, kiểm tra trang checkout có hiện Card/PayPal.",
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
    add_table(
        doc,
        ["Mức", "Vấn đề", "Bằng chứng", "Cách sửa"],
        issue_rows,
        [1100, 2300, 3000, 2960],
        header_fill=LIGHT_GRAY,
        font_size=8.8,
    )

    add_heading(doc, "2. Link và tốc độ", 1)
    add_bullet(doc, f"Đã kiểm {len(rows)} URL trong sitemap WordPress: không phát hiện URL trả 404 hoặc 500.")
    add_bullet(doc, f"Có {len(redirects)} URL redirect đáng chú ý: /customer-directory/ về trang account login.")
    add_bullet(doc, "Ngưỡng đánh dấu chậm trong báo cáo: từ 2.5 giây trở lên theo curl/sitemap audit. Kết quả có thể thay đổi theo mạng và cache.")

    speed_rows = []
    for r in slow[:12]:
        speed_rows.append((r["elapsed_ms"] + " ms", r["status"], r["url"].replace("https://veltrixholding.com", "")))
    add_table(doc, ["Thời gian", "HTTP", "URL"], speed_rows, [1200, 900, 7260], header_fill=LIGHT_GRAY, font_size=9)

    add_heading(doc, "3. Luồng đơn hàng", 1)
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
    add_table(doc, ["Hạng mục", "Kết quả", "Ghi chú"], order_rows, [1900, 1200, 6260], header_fill=LIGHT_GRAY, font_size=9.2)

    add_heading(doc, "4. Checklist sửa", 1)
    checklist = [
        ("[ ]", "Payment", "Kết nối gateway, kiểm tra sandbox/live test, đảm bảo Card/PayPal hiện trên checkout."),
        ("[ ]", "Policy", "Đồng bộ return/refund giữa product, policy, FAQ, terms và checkout/email."),
        ("[ ]", "Content", "Xóa /hello-world/ và sửa lỗi ký tự trên Contact."),
        ("[ ]", "SEO", "Bỏ /customer-directory/ khỏi sitemap hoặc đặt noindex; submit lại sitemap."),
        ("[ ]", "Trust", "Bổ sung ownership/disclosure cho Royal Kinzy và thông tin pháp nhân nếu chạy ads/payment review."),
        ("[ ]", "Performance", "Tối ưu cart/checkout/product: cache tĩnh, giảm script không cần thiết, kiểm tra WooCommerce blocks/payment scripts."),
    ]
    add_table(doc, ["Done", "Nhóm", "Việc cần làm"], checklist, [700, 1400, 7260], header_fill=LIGHT_GRAY, font_size=9.2)

    add_heading(doc, "5. Giới hạn kiểm tra", 1)
    add_bullet(doc, "Không đăng nhập admin WordPress và không sửa trực tiếp website trong lần kiểm tra này.")
    add_bullet(doc, "Không submit form support/newsletter để tránh gửi dữ liệu thật.")
    add_bullet(doc, "Không đặt đơn thật; chỉ kiểm thêm sản phẩm vào cart và đọc Store API.")
    add_bullet(doc, "Không xác minh pháp lý cuối cùng về quyền sở hữu thương hiệu hoặc giấy phép kinh doanh; đây là rủi ro cần chủ site đối chiếu giấy tờ.")

    add_heading(doc, "6. Tệp kèm theo", 1)
    add_bullet(doc, "sitemap_audit_results.csv: danh sách 121 URL sitemap, HTTP status, thời gian phản hồi, final URL.")
    add_bullet(doc, "html/cart_api.json: dữ liệu cart sau khi thêm thử sản phẩm, gồm shipping_rates và payment_methods.")

    doc.save(OUT_DOCX)
    print(OUT_DOCX)


if __name__ == "__main__":
    main()
