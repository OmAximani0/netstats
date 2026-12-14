"""Generate NetStats_Course_Project_Report.docx from scratch.

Extracts the KLS GIT college emblem from ``DCC Course project report.docx``,
renders the NetStats end-to-end system architecture diagram with Pillow, and
builds the formatted 17-page course project report in ``course/``.
"""

import os
import subprocess
import tempfile
import zipfile
from typing import Dict, List, Optional, Tuple

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Inches, Pt, RGBColor
from PIL import Image, ImageChops, ImageDraw, ImageFont

COURSE_DIR = os.path.dirname(os.path.abspath(__file__))
TEMPLATE_DOCX = os.path.join(COURSE_DIR, "DCC Course project report.docx")
OUTPUT_PATH = os.path.join(COURSE_DIR, "NetStats_Course_Project_Report.docx")

FONT_BOLD = "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"
FONT_REG = "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf"

FONT_NAME = "Times New Roman"
CODE_FONT = "Courier New"
COLOR_BLACK = RGBColor(0x00, 0x00, 0x00)
COLOR_RED = RGBColor(0xC0, 0x00, 0x00)
COLOR_NAVY = RGBColor(0x1F, 0x4E, 0x79)
COLOR_MUTED = RGBColor(0x47, 0x55, 0x69)


# ---------------------------------------------------------------------------
# Asset Preparation: College Logo Extraction & Architecture Diagram Rendering
# ---------------------------------------------------------------------------


def extract_college_logo(template_docx: str, work_dir: str) -> Optional[str]:
    """Extract and crop the KLS GIT emblem (image1.emf) to a crisp PNG."""
    if not os.path.exists(template_docx):
        return None
    emf_path = os.path.join(work_dir, "image1.emf")
    png_path = os.path.join(work_dir, "image1.png")
    with zipfile.ZipFile(template_docx, "r") as zf:
        if "word/media/image1.emf" not in zf.namelist():
            return None
        with open(emf_path, "wb") as out:
            out.write(zf.read("word/media/image1.emf"))

    subprocess.run(
        ["libreoffice", "--headless", "--convert-to", "png", "--outdir", work_dir, emf_path],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    if not os.path.exists(png_path):
        return None

    im = Image.open(png_path).convert("RGB")
    bg = Image.new("RGB", im.size, (255, 255, 255))
    bbox = ImageChops.difference(im, bg).getbbox()
    if bbox:
        pad = 16
        box = (
            max(0, bbox[0] - pad),
            max(0, bbox[1] - pad),
            min(im.width, bbox[2] + pad),
            min(im.height, bbox[3] + pad),
        )
        im = im.crop(box)
    im.save(png_path)
    return png_path


def _load_font(path: str, size: int) -> ImageFont.FreeTypeFont:
    if os.path.exists(path):
        return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def _draw_centered_text(
    draw: ImageDraw.ImageDraw,
    box: Tuple[int, int, int, int],
    lines: List[Tuple[str, ImageFont.FreeTypeFont, str]],
    line_gap: int = 8,
) -> None:
    x0, y0, x1, y1 = box
    widths, heights = [], []
    for text, font, _ in lines:
        bbox = draw.textbbox((0, 0), text, font=font)
        widths.append(bbox[2] - bbox[0])
        heights.append(bbox[3] - bbox[1])
    total_h = sum(heights) + line_gap * (len(lines) - 1)
    curr_y = y0 + (y1 - y0 - total_h) / 2
    for (text, font, color), w, h in zip(lines, widths, heights):
        curr_x = x0 + (x1 - x0 - w) / 2
        draw.text((curr_x, curr_y), text, font=font, fill=color)
        curr_y += h + line_gap


def _draw_box(
    draw: ImageDraw.ImageDraw,
    box: Tuple[int, int, int, int],
    fill: str,
    outline: str,
    width: int = 3,
    radius: int = 16,
) -> None:
    draw.rounded_rectangle(box, radius=radius, fill=fill, outline=outline, width=width)


def _draw_arrow(
    draw: ImageDraw.ImageDraw,
    start: Tuple[int, int],
    end: Tuple[int, int],
    color: str = "#334155",
    width: int = 4,
    bidirectional: bool = False,
) -> None:
    draw.line([start, end], fill=color, width=width)
    dx = end[0] - start[0]
    dy = end[1] - start[1]
    length = (dx * dx + dy * dy) ** 0.5
    if length == 0:
        return
    ux, uy = dx / length, dy / length
    px, py = -uy, ux
    head_len = 16
    head_w = 9

    def head(tip: Tuple[int, int], dir_x: float, dir_y: float) -> None:
        base_x = tip[0] - dir_x * head_len
        base_y = tip[1] - dir_y * head_len
        p1 = (base_x + px * head_w, base_y + py * head_w)
        p2 = (base_x - px * head_w, base_y - py * head_w)
        draw.polygon([tip, p1, p2], fill=color)

    head(end, ux, uy)
    if bidirectional:
        head(start, -ux, -uy)


def render_architecture_diagram(out_path: str) -> str:
    """Render the high-resolution NetStats layered architecture PNG."""
    W, H = 2200, 1460
    img = Image.new("RGB", (W, H), "#FFFFFF")
    draw = ImageDraw.Draw(img)

    f_title = _load_font(FONT_BOLD, 38)
    f_sec = _load_font(FONT_BOLD, 28)
    f_box_t = _load_font(FONT_BOLD, 24)
    f_box_s = _load_font(FONT_REG, 20)
    f_label = _load_font(FONT_BOLD, 19)

    _draw_centered_text(draw, (0, 18, W, 82), [("NetStats End-to-End System Architecture", f_title, "#0F172A")])

    # Host Machine Layer
    _draw_box(draw, (60, 96, 2140, 290), fill="#F8FAFC", outline="#64748B", width=3, radius=18)
    draw.text((90, 110), "HOST MACHINE (Linux / Windows / macOS)", font=f_sec, fill="#1E293B")

    _draw_box(draw, (140, 160, 1180, 268), fill="#EFF6FF", outline="#2563EB", width=3, radius=14)
    _draw_centered_text(
        draw,
        (140, 160, 1180, 268),
        [
            ("Web Observability Dashboard (Browser @ http://localhost:8080)", f_box_t, "#1E3A8A"),
            ("HTML5 Canvas Live Charts (Throughput Mbps, PPS, Protocol Donut) + Controls", f_box_s, "#1E40AF"),
        ],
    )

    # Guest VM Layer
    _draw_box(draw, (60, 355, 2140, 1410), fill="#FFFFFF", outline="#0F172A", width=4, radius=20)
    draw.text((260, 370), "UBUNTU SERVER 24.04 LTS GUEST VM (Vagrant + VirtualBox, Linux Kernel 6.8+)", font=f_sec, fill="#0F172A")

    # User-Space Layer
    _draw_box(draw, (100, 425, 2100, 745), fill="#F0FDF4", outline="#16A34A", width=3, radius=16)
    draw.text((260, 440), "USER-SPACE LAYER", font=f_sec, fill="#166534")

    _draw_box(draw, (140, 495, 860, 710), fill="#FFFFFF", outline="#15803D", width=3, radius=14)
    _draw_centered_text(
        draw,
        (140, 495, 860, 710),
        [
            ("Python HTTP Backend (backend/server.py)", f_box_t, "#14532D"),
            ("Port 8080  |  JSON REST API & Static Assets", f_box_s, "#1E293B"),
            ("StatsManager: 60-sample Rolling Ring Buffer", f_box_s, "#334155"),
            ("KernelClient: fcntl.ioctl() + Binary struct Unpacker", f_box_s, "#334155"),
        ],
        line_gap=10,
    )

    _draw_box(draw, (910, 495, 1470, 710), fill="#FFFFFF", outline="#15803D", width=3, radius=14)
    _draw_centered_text(
        draw,
        (910, 495, 1470, 710),
        [
            ("C CLI Utility (tools/netstats_cli)", f_box_t, "#14532D"),
            ("--info, --stats, --json, --reset", f_box_s, "#1E293B"),
            ("--interval <ms>, --watch [N]", f_box_s, "#334155"),
            ("Direct ioctl() & poll() Diagnostics", f_box_s, "#334155"),
        ],
        line_gap=10,
    )

    _draw_box(draw, (1520, 495, 2060, 710), fill="#FFFFFF", outline="#0284C7", width=3, radius=14)
    _draw_centered_text(
        draw,
        (1520, 495, 2060, 710),
        [
            ("Traffic Generator (tools/traffic_gen.py)", f_box_t, "#0C4A6E"),
            ("Offline Loopback Workloads (127.0.0.1)", f_box_s, "#1E293B"),
            ("TCP, UDP, ICMP & Mixed Generators", f_box_s, "#334155"),
            ("Configurable Rate (PPS) & Duration", f_box_s, "#334155"),
        ],
        line_gap=10,
    )

    # Character Device Interface Boundary
    _draw_box(draw, (240, 795, 1340, 895), fill="#FEF3C7", outline="#D97706", width=3, radius=14)
    _draw_centered_text(
        draw,
        (240, 795, 1340, 895),
        [
            ("Character Device Interface: /dev/netstats (mode 0660, group: netstats)", f_box_t, "#92400E"),
            ("Shared UAPI (include/netstats_uapi.h): IOCTL (GET_STATS, RESET, SET_INTERVAL, GET_INFO) | read() | poll()", f_box_s, "#78350F"),
        ],
        line_gap=8,
    )

    # Kernel-Space Layer
    _draw_box(draw, (100, 945, 2100, 1375), fill="#FEF2F2", outline="#DC2626", width=3, radius=16)
    draw.text((130, 960), "LINUX KERNEL-SPACE LAYER (netstats.ko)", font=f_sec, fill="#991B1B")

    _draw_box(draw, (140, 1020, 620, 1335), fill="#FFFFFF", outline="#B91C1C", width=3, radius=14)
    _draw_centered_text(
        draw,
        (140, 1020, 620, 1335),
        [
            ("Character Device Driver", f_box_t, "#7F1D1D"),
            ("(netstats_device.c)", f_box_s, "#991B1B"),
            ("alloc_chrdev_region / cdev", f_box_s, "#1E293B"),
            ("open / release / read / poll", f_box_s, "#334155"),
            ("unlocked_ioctl (copy_to_user)", f_box_s, "#334155"),
            ("Per-FD Sequence Tracking", f_box_s, "#334155"),
        ],
        line_gap=10,
    )

    _draw_box(draw, (680, 1020, 1160, 1335), fill="#FFFFFF", outline="#B91C1C", width=3, radius=14)
    _draw_centered_text(
        draw,
        (680, 1020, 1160, 1335),
        [
            ("Sampling Timer & Rates", f_box_t, "#7F1D1D"),
            ("(netstats_timer.c)", f_box_s, "#991B1B"),
            ("struct timer_list (250–5000 ms)", f_box_s, "#1E293B"),
            ("Delta PPS & BPS Calculation", f_box_s, "#334155"),
            ("spin_lock_irqsave Protection", f_box_s, "#334155"),
            ("wait_queue_head_t Wakeup", f_box_s, "#334155"),
        ],
        line_gap=10,
    )

    _draw_box(draw, (1220, 1020, 1620, 1335), fill="#FFFFFF", outline="#B91C1C", width=3, radius=14)
    _draw_centered_text(
        draw,
        (1220, 1020, 1620, 1335),
        [
            ("Atomic Counters", f_box_t, "#7F1D1D"),
            ("(netstats_stats.c)", f_box_s, "#991B1B"),
            ("Lock-Free atomic64_t", f_box_s, "#1E293B"),
            ("RX / TX Packets & Bytes", f_box_s, "#334155"),
            ("TCP, UDP, ICMP, Other", f_box_s, "#334155"),
            ("SoftIRQ-Safe Updates", f_box_s, "#334155"),
        ],
        line_gap=10,
    )

    _draw_box(draw, (1680, 1020, 2060, 1335), fill="#FFF7ED", outline="#EA580C", width=3, radius=14)
    _draw_centered_text(
        draw,
        (1680, 1020, 2060, 1335),
        [
            ("Netfilter IPv4 Hooks", f_box_t, "#9A3412"),
            ("(netstats_netfilter.c)", f_box_s, "#C2410C"),
            ("NF_INET_LOCAL_IN (RX)", f_box_s, "#1E293B"),
            ("NF_INET_LOCAL_OUT (TX)", f_box_s, "#1E293B"),
            ("skb_header_pointer()", f_box_s, "#334155"),
            ("Returns NF_ACCEPT", f_box_s, "#334155"),
        ],
        line_gap=10,
    )

    # Arrows
    _draw_arrow(draw, (210, 268), (210, 495), color="#2563EB", width=4, bidirectional=True)
    draw.rectangle((235, 304, 580, 342), fill="#EFF6FF", outline="#2563EB", width=2)
    draw.text((251, 313), "HTTP / JSON REST (Port 8080)", font=f_label, fill="#1D4ED8")

    _draw_arrow(draw, (500, 710), (500, 795), color="#B45309", width=4, bidirectional=True)
    _draw_arrow(draw, (1160, 710), (1160, 795), color="#B45309", width=4, bidirectional=True)
    _draw_arrow(draw, (380, 895), (380, 1020), color="#B91C1C", width=4, bidirectional=True)

    _draw_arrow(draw, (1870, 710), (1870, 1020), color="#0284C7", width=4, bidirectional=False)
    draw.rectangle((1640, 825, 2095, 865), fill="#E0F2FE", outline="#0284C7", width=2)
    draw.text((1660, 834), "Linux IPv4 Stack (sk_buff)", font=f_label, fill="#0369A1")

    _draw_arrow(draw, (1680, 1178), (1620, 1178), color="#991B1B", width=4, bidirectional=False)
    _draw_arrow(draw, (1220, 1178), (1160, 1178), color="#991B1B", width=4, bidirectional=False)
    _draw_arrow(draw, (680, 1178), (620, 1178), color="#991B1B", width=4, bidirectional=True)

    img.save(out_path, "PNG", dpi=(300, 300))
    return out_path


# ---------------------------------------------------------------------------
# DOCX Helpers
# ---------------------------------------------------------------------------


def set_page_setup(section, top: float = 0.65, bottom: float = 0.65, left: float = 0.85, right: float = 0.65) -> None:
    section.page_width = Inches(8.27)
    section.page_height = Inches(11.69)
    section.top_margin = Inches(top)
    section.bottom_margin = Inches(bottom)
    section.left_margin = Inches(left)
    section.right_margin = Inches(right)
    section.footer_distance = Inches(0.35)
    section.header_distance = Inches(0.35)


def set_double_page_border(section, enabled: bool) -> None:
    sectPr = section._sectPr
    existing = sectPr.find(qn("w:pgBorders"))
    if existing is not None:
        sectPr.remove(existing)
    if not enabled:
        return
    pgBorders = parse_xml(
        f'<w:pgBorders {nsdecls("w")} w:offsetFrom="page" w:display="allPages">'
        '  <w:top w:val="double" w:sz="6" w:space="16" w:color="000000"/>'
        '  <w:left w:val="double" w:sz="6" w:space="16" w:color="000000"/>'
        '  <w:bottom w:val="double" w:sz="6" w:space="16" w:color="000000"/>'
        '  <w:right w:val="double" w:sz="6" w:space="16" w:color="000000"/>'
        "</w:pgBorders>"
    )
    sectPr.append(pgBorders)


def set_page_number_format(section, fmt: str = "decimal", start: Optional[int] = None) -> None:
    sectPr = section._sectPr
    existing = sectPr.find(qn("w:pgNumType"))
    if existing is not None:
        sectPr.remove(existing)
    pgNumType = OxmlElement("w:pgNumType")
    pgNumType.set(qn("w:fmt"), fmt)
    if start is not None:
        pgNumType.set(qn("w:start"), str(start))
    sectPr.append(pgNumType)


def configure_page_number_footer(section) -> None:
    section.different_first_page_header_footer = False
    section.header.is_linked_to_previous = False
    for p in section.header.paragraphs:
        p.text = ""

    footer = section.footer
    footer.is_linked_to_previous = False
    p = footer.paragraphs[0]
    p.text = ""
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(0)

    run = p.add_run()
    run.font.name = FONT_NAME
    run.font.size = Pt(11)
    run.font.color.rgb = COLOR_BLACK

    fldChar1 = OxmlElement("w:fldChar")
    fldChar1.set(qn("w:fldCharType"), "begin")
    instrText = OxmlElement("w:instrText")
    instrText.set(qn("xml:space"), "preserve")
    instrText.text = " PAGE "
    fldChar2 = OxmlElement("w:fldChar")
    fldChar2.set(qn("w:fldCharType"), "separate")
    fldChar3 = OxmlElement("w:fldChar")
    fldChar3.set(qn("w:fldCharType"), "end")

    r = run._r
    r.append(fldChar1)
    r.append(instrText)
    r.append(fldChar2)
    r.append(fldChar3)


def set_table_borders(table, color: str = "000000", sz: str = "4") -> None:
    tblPr = table._tbl.tblPr
    borders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        f'  <w:top w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'  <w:left w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'  <w:bottom w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'  <w:right w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'  <w:insideH w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'  <w:insideV w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        "</w:tblBorders>"
    )
    tblPr.append(borders)


def set_table_fixed_widths(table, col_widths: List[float]) -> None:
    table.autofit = False
    tblPr = table._tbl.tblPr
    existing_layout = tblPr.find(qn("w:tblLayout"))
    if existing_layout is not None:
        tblPr.remove(existing_layout)
    tblLayout = OxmlElement("w:tblLayout")
    tblLayout.set(qn("w:type"), "fixed")
    tblPr.append(tblLayout)

    total_dxa = int(sum(col_widths) * 1440)
    existing_w = tblPr.find(qn("w:tblW"))
    if existing_w is not None:
        tblPr.remove(existing_w)
    tblW = OxmlElement("w:tblW")
    tblW.set(qn("w:w"), str(total_dxa))
    tblW.set(qn("w:type"), "dxa")
    tblPr.append(tblW)

    tblGrid = table._tbl.tblGrid
    if tblGrid is not None:
        for child in list(tblGrid):
            tblGrid.remove(child)
        for w in col_widths:
            gridCol = OxmlElement("w:gridCol")
            gridCol.set(qn("w:w"), str(int(w * 1440)))
            tblGrid.append(gridCol)

    for row in table.rows:
        for ci, cell in enumerate(row.cells):
            if ci < len(col_widths):
                tcPr = cell._tc.get_or_add_tcPr()
                existing_tcW = tcPr.find(qn("w:tcW"))
                if existing_tcW is not None:
                    tcPr.remove(existing_tcW)
                tcW = OxmlElement("w:tcW")
                tcW.set(qn("w:w"), str(int(col_widths[ci] * 1440)))
                tcW.set(qn("w:type"), "dxa")
                tcPr.append(tcW)


def set_cell_shading(cell, fill_hex: str) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    tcPr.append(parse_xml(f'<w:shd {nsdecls("w")} w:fill="{fill_hex}"/>'))


def set_cell_margins(cell, top: int = 80, bottom: int = 80, left: int = 120, right: int = 120) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = parse_xml(
        f'<w:tcMar {nsdecls("w")}>'
        f'  <w:top w:w="{top}" w:type="dxa"/>'
        f'  <w:bottom w:w="{bottom}" w:type="dxa"/>'
        f'  <w:left w:w="{left}" w:type="dxa"/>'
        f'  <w:right w:w="{right}" w:type="dxa"/>'
        "</w:tcMar>"
    )
    tcPr.append(tcMar)


def set_row_cant_split(row) -> None:
    row._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))


def set_row_header(row) -> None:
    row._tr.get_or_add_trPr().append(OxmlElement("w:tblHeader"))


def add_p(
    doc: Document,
    text: str = "",
    size: float = 12,
    bold: bool = False,
    italic: bool = False,
    underline: bool = False,
    color: RGBColor = COLOR_BLACK,
    align: WD_ALIGN_PARAGRAPH = WD_ALIGN_PARAGRAPH.JUSTIFY,
    space_before: float = 0,
    space_after: float = 6,
    line_spacing: float = 1.15,
    keep_with_next: bool = False,
    first_line_indent: float = 0,
):
    p = doc.add_paragraph()
    p.alignment = align
    pf = p.paragraph_format
    pf.space_before = Pt(space_before)
    pf.space_after = Pt(space_after)
    pf.line_spacing = line_spacing
    pf.keep_with_next = keep_with_next
    if first_line_indent:
        pf.first_line_indent = Inches(first_line_indent)
    if text:
        run = p.add_run(text)
        run.font.name = FONT_NAME
        run.font.size = Pt(size)
        run.bold = bold
        run.italic = italic
        run.underline = underline
        run.font.color.rgb = color
    return p


def add_run_styled(
    p,
    text: str,
    size: float = 12,
    bold: bool = False,
    italic: bool = False,
    underline: bool = False,
    color: RGBColor = COLOR_BLACK,
    superscript: bool = False,
    font_name: str = FONT_NAME,
):
    run = p.add_run(text)
    run.font.name = font_name
    run.font.size = Pt(size)
    run.bold = bold
    run.italic = italic
    run.underline = underline
    run.font.color.rgb = color
    run.font.superscript = superscript
    return run


def add_bullet(doc: Document, lead_bold: Optional[str], text: str, size: float = 11.5, space_after: float = 4) -> None:
    p = doc.add_paragraph(style="List Bullet")
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.line_spacing = 1.15
    if lead_bold:
        add_run_styled(p, lead_bold, size=size, bold=True)
    add_run_styled(p, text, size=size)


def add_section_heading(doc: Document, title: str, space_before: float = 12, page_break_before: bool = False):
    p = add_p(
        doc,
        title,
        size=13.5,
        bold=True,
        align=WD_ALIGN_PARAGRAPH.LEFT,
        space_before=space_before,
        space_after=6,
        keep_with_next=True,
    )
    if page_break_before:
        p.paragraph_format.page_break_before = True
    return p


def add_sub_heading(doc: Document, title: str, space_before: float = 8):
    return add_p(
        doc,
        title,
        size=12,
        bold=True,
        align=WD_ALIGN_PARAGRAPH.LEFT,
        space_before=space_before,
        space_after=4,
        keep_with_next=True,
    )


def add_code_block(doc: Document, code: str, caption: Optional[str] = None, trailing_space: bool = True) -> None:
    if caption:
        add_p(
            doc,
            caption,
            size=10.5,
            bold=True,
            italic=True,
            color=COLOR_NAVY,
            align=WD_ALIGN_PARAGRAPH.LEFT,
            space_before=6,
            space_after=2,
            keep_with_next=True,
        )
    tbl = doc.add_table(rows=1, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_borders(tbl, color="CBD5E1", sz="6")
    set_table_fixed_widths(tbl, [6.6])
    cell = tbl.cell(0, 0)
    set_cell_shading(cell, "F8FAFC")
    set_cell_margins(cell, top=90, bottom=90, left=140, right=140)
    set_row_cant_split(tbl.rows[0])
    p = cell.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.line_spacing = 1.05
    add_run_styled(p, code.strip("\n"), size=9, font_name=CODE_FONT, color=RGBColor(0x0F, 0x17, 0x2A))
    if trailing_space:
        add_p(doc, "", size=4, space_before=0, space_after=4)


def add_screenshot_placeholder(
    doc: Document,
    fig_num: int,
    title: str,
    guidance: str,
    height_in: float = 2.95,
    caption_space_after: float = 14,
) -> None:
    tbl = doc.add_table(rows=1, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_fixed_widths(tbl, [6.4])
    tblPr = tbl._tbl.tblPr
    borders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        '  <w:top w:val="dashed" w:sz="8" w:space="0" w:color="64748B"/>'
        '  <w:left w:val="dashed" w:sz="8" w:space="0" w:color="64748B"/>'
        '  <w:bottom w:val="dashed" w:sz="8" w:space="0" w:color="64748B"/>'
        '  <w:right w:val="dashed" w:sz="8" w:space="0" w:color="64748B"/>'
        "</w:tblBorders>"
    )
    tblPr.append(borders)

    row = tbl.rows[0]
    set_row_cant_split(row)
    trPr = row._tr.get_or_add_trPr()
    trHeight = OxmlElement("w:trHeight")
    trHeight.set(qn("w:val"), str(int(height_in * 1440)))
    trHeight.set(qn("w:hRule"), "exact")
    trPr.append(trHeight)

    cell = tbl.cell(0, 0)
    cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
    set_cell_shading(cell, "F8FAFC")
    set_cell_margins(cell, top=100, bottom=100, left=160, right=160)

    p = cell.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(4)
    add_run_styled(p, f"[ INSERT SCREENSHOT — FIGURE {fig_num} ]", size=11, bold=True, color=COLOR_NAVY)

    p2 = cell.add_paragraph()
    p2.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p2.paragraph_format.space_before = Pt(0)
    p2.paragraph_format.space_after = Pt(0)
    add_run_styled(p2, guidance, size=9.8, italic=True, color=COLOR_MUTED)

    add_p(
        doc,
        f"Figure {fig_num}: {title}",
        size=10.5,
        bold=True,
        italic=True,
        align=WD_ALIGN_PARAGRAPH.CENTER,
        space_before=4,
        space_after=caption_space_after,
    )


def add_styled_table(
    doc: Document,
    headers: List[str],
    rows: List[List[str]],
    col_widths: List[float],
    font_size: float = 10,
    center_cols: Optional[List[int]] = None,
    trailing_space: bool = True,
) -> None:
    center_cols = center_cols or []
    tbl = doc.add_table(rows=1 + len(rows), cols=len(headers))
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_borders(tbl, color="334155", sz="4")
    set_table_fixed_widths(tbl, col_widths)

    hdr_row = tbl.rows[0]
    set_row_header(hdr_row)
    set_row_cant_split(hdr_row)
    for ci, text in enumerate(headers):
        cell = hdr_row.cells[ci]
        cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        set_cell_shading(cell, "E2E8F0")
        set_cell_margins(cell, top=70, bottom=70, left=90, right=90)
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        add_run_styled(p, text, size=font_size, bold=True)

    for ri, rdata in enumerate(rows):
        row = tbl.rows[ri + 1]
        set_row_cant_split(row)
        for ci, val in enumerate(rdata):
            cell = row.cells[ci]
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            set_cell_margins(cell, top=60, bottom=60, left=90, right=90)
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER if ci in center_cols else WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.1
            add_run_styled(p, val, size=font_size)

    if trailing_space:
        add_p(doc, "", size=4, space_before=0, space_after=4)


# ---------------------------------------------------------------------------
# Report Section Builders
# ---------------------------------------------------------------------------


def build_cover_page(doc: Document, logo_path: Optional[str]) -> None:
    add_p(doc, "THE KARNATAKA LAW SOCIETY’S", size=13, align=WD_ALIGN_PARAGRAPH.CENTER, space_before=6, space_after=4)
    add_p(doc, "GOGTE INSTITUTE OF TECHNOLOGY", size=20, align=WD_ALIGN_PARAGRAPH.CENTER, space_before=2, space_after=4)
    add_p(doc, "UDYAMBAG, BELAGAVI-590008", size=12, align=WD_ALIGN_PARAGRAPH.CENTER, space_before=0, space_after=4)
    add_p(
        doc,
        "(An Autonomous Institution under Visvesvaraya Technological University, Belagavi)",
        size=11,
        align=WD_ALIGN_PARAGRAPH.CENTER,
        space_before=0,
        space_after=4,
    )
    add_p(doc, "(APPROVED BY AICTE, NEW DELHI)", size=11, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_before=0, space_after=14)

    if logo_path and os.path.exists(logo_path):
        p_logo = doc.add_paragraph()
        p_logo.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_logo.paragraph_format.space_before = Pt(4)
        p_logo.paragraph_format.space_after = Pt(14)
        p_logo.add_run().add_picture(logo_path, width=Inches(1.55))

    add_p(doc, "Course Project Report on", size=13, italic=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_before=4, space_after=8)
    add_p(
        doc,
        "“NetStats: Linux Kernel Network Traffic Statistics Monitor”",
        size=15,
        bold=True,
        italic=True,
        color=COLOR_RED,
        align=WD_ALIGN_PARAGRAPH.CENTER,
        space_before=2,
        space_after=12,
    )

    p_subj = add_p(doc, "", align=WD_ALIGN_PARAGRAPH.CENTER, space_before=2, space_after=12)
    add_run_styled(p_subj, "For Subject: Linux Device Drivers – ", size=13, bold=True)
    add_run_styled(p_subj, "22EC756", size=13, bold=True, italic=True)

    add_p(
        doc,
        "Submitted in the partial fulfillment for the academic requirement of",
        size=12.5,
        italic=True,
        align=WD_ALIGN_PARAGRAPH.CENTER,
        space_before=2,
        space_after=8,
    )

    p_sem = add_p(doc, "", align=WD_ALIGN_PARAGRAPH.CENTER, space_before=0, space_after=8)
    add_run_styled(p_sem, "7", size=13, bold=True, italic=True)
    add_run_styled(p_sem, "th", size=13, bold=True, italic=True, superscript=True)
    add_run_styled(p_sem, " Semester B.E.", size=13, bold=True, italic=True)

    add_p(doc, "in", size=13, bold=True, italic=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_before=0, space_after=8)
    add_p(
        doc,
        "Computer Science & Engineering",
        size=13.5,
        bold=True,
        italic=True,
        align=WD_ALIGN_PARAGRAPH.CENTER,
        space_before=0,
        space_after=20,
    )

    add_p(doc, "Submitted by:", size=12.5, italic=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_before=4, space_after=8)

    tbl = doc.add_table(rows=3, cols=2)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_borders(tbl, color="000000", sz="4")
    set_table_fixed_widths(tbl, [3.1, 2.5])
    cover_rows = [
        ("Name", "USN", True),
        ("Vedant Dalavi", "2GI23CS177", False),
        ("Om Aximani", "2GI24CS405", False),
    ]
    for ri, (c0, c1, is_hdr) in enumerate(cover_rows):
        row = tbl.rows[ri]
        set_row_cant_split(row)
        for ci, val in enumerate([c0, c1]):
            cell = row.cells[ci]
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            set_cell_margins(cell, top=60, bottom=60, left=120, right=120)
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER if (is_hdr or ci == 1) else WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            add_run_styled(p, val, size=12, bold=is_hdr)

    add_p(
        doc,
        "Under the Guidance of",
        size=13.5,
        bold=True,
        color=COLOR_NAVY,
        align=WD_ALIGN_PARAGRAPH.CENTER,
        space_before=28,
        space_after=8,
    )
    add_p(doc, "Prof. Anusha Hodlur", size=12.5, align=WD_ALIGN_PARAGRAPH.CENTER, space_before=0, space_after=3)
    add_p(
        doc,
        "Dept. of Electronics and Communication Engineering (ECE)",
        size=12,
        align=WD_ALIGN_PARAGRAPH.CENTER,
        space_before=0,
        space_after=26,
    )
    add_p(doc, "2026 – 2027 (Odd Semester)", size=13.5, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_before=6, space_after=0)


def build_certificate_page(doc: Document, logo_path: Optional[str]) -> None:
    doc.add_page_break()
    add_p(doc, "THE KARNATAKA LAW SOCIETY’S", size=12.5, align=WD_ALIGN_PARAGRAPH.CENTER, space_before=4, space_after=4)
    add_p(doc, "GOGTE INSTITUTE OF TECHNOLOGY", size=14, align=WD_ALIGN_PARAGRAPH.CENTER, space_before=0, space_after=4)
    add_p(doc, "UDYAMBAG, BELAGAVI-590008", size=12, align=WD_ALIGN_PARAGRAPH.CENTER, space_before=0, space_after=4)
    add_p(
        doc,
        "(An Autonomous Institution under Visvesvaraya Technological University, Belagavi)",
        size=11.5,
        align=WD_ALIGN_PARAGRAPH.CENTER,
        space_before=0,
        space_after=4,
    )
    add_p(doc, "(APPROVED BY AICTE, NEW DELHI)", size=11.5, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_before=0, space_after=18)

    p_dept = add_p(doc, "", align=WD_ALIGN_PARAGRAPH.CENTER, space_before=4, space_after=16)
    add_run_styled(p_dept, "Department of ", size=12.5)
    add_run_styled(p_dept, "Computer Science & Engineering", size=12.5, bold=True)

    if logo_path and os.path.exists(logo_path):
        p_logo = doc.add_paragraph()
        p_logo.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_logo.paragraph_format.space_before = Pt(4)
        p_logo.paragraph_format.space_after = Pt(16)
        p_logo.add_run().add_picture(logo_path, width=Inches(1.45))

    add_p(doc, "CERTIFICATE", size=13, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_before=4, space_after=18)

    p_body = add_p(doc, "", align=WD_ALIGN_PARAGRAPH.JUSTIFY, space_before=0, space_after=12, line_spacing=1.35)
    add_run_styled(p_body, "This is to certify that ", size=12)
    add_run_styled(p_body, "Vedant Dalavi", size=12, bold=True)
    add_run_styled(p_body, " and ", size=12)
    add_run_styled(p_body, "Om Aximani", size=12, bold=True)
    add_run_styled(p_body, " of 7", size=12)
    add_run_styled(p_body, "th", size=12, superscript=True)
    add_run_styled(p_body, " semester and bearing USNs: ", size=12)
    add_run_styled(p_body, "2GI23CS177", size=12, bold=True)
    add_run_styled(p_body, " and ", size=12)
    add_run_styled(p_body, "2GI24CS405", size=12, bold=True)
    add_run_styled(p_body, " have satisfactorily completed the Course Project in ", size=12)
    add_run_styled(p_body, "Linux Device Drivers (22EC756)", size=12, bold=True, italic=True)
    add_run_styled(p_body, " titled ", size=12)
    add_run_styled(p_body, "“NetStats: Linux Kernel Network Traffic Statistics Monitor”", size=12, bold=True)
    add_run_styled(
        p_body,
        ". It can be considered as a bonafide work carried out in partial fulfillment for the academic requirement of 7",
        size=12,
    )
    add_run_styled(p_body, "th", size=12, superscript=True)
    add_run_styled(
        p_body,
        " Semester B.E. in Computer Science & Engineering prescribed by The Karnataka Law Society’s Gogte Institute of Technology, Belagavi during the academic year ",
        size=12,
    )
    add_run_styled(p_body, "2026–2027.", size=12, bold=True)

    add_p(
        doc,
        "The report has been approved as it satisfies the academic requirements in respect of Course Project prescribed for the said degree.",
        size=12,
        align=WD_ALIGN_PARAGRAPH.JUSTIFY,
        space_before=4,
        space_after=56,
        line_spacing=1.35,
    )

    sig_tbl = doc.add_table(rows=1, cols=2)
    sig_tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_fixed_widths(sig_tbl, [3.25, 3.25])
    for ci, txt in enumerate(["Signature of the Faculty Member", "Signature of the HoD"]):
        cell = sig_tbl.cell(0, ci)
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT if ci == 0 else WD_ALIGN_PARAGRAPH.RIGHT
        add_run_styled(p, txt, size=11.5)

    add_p(doc, "Date:", size=11.5, align=WD_ALIGN_PARAGRAPH.LEFT, space_before=42, space_after=6)
    add_p(doc, "Place: Belagavi", size=11.5, align=WD_ALIGN_PARAGRAPH.LEFT, space_before=0, space_after=0)


def build_marks_and_rubric_page(doc: Document) -> None:
    doc.add_page_break()
    add_p(doc, "Marks allocation:", size=11.5, bold=True, align=WD_ALIGN_PARAGRAPH.LEFT, space_before=0, space_after=6)

    t1 = doc.add_table(rows=10, cols=5)
    t1.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_borders(t1, color="000000", sz="4")
    col_w = [0.45, 2.85, 0.85, 1.2, 1.2]
    set_table_fixed_widths(t1, col_w)

    t1.cell(0, 1).merge(t1.cell(0, 4))
    t1.cell(1, 0).merge(t1.cell(3, 0))
    t1.cell(1, 1).merge(t1.cell(3, 1))
    t1.cell(1, 2).merge(t1.cell(3, 2))
    t1.cell(1, 3).merge(t1.cell(1, 4))

    cell_texts = {
        (0, 1): ("Batch No.:", False, WD_ALIGN_PARAGRAPH.LEFT),
        (1, 0): ("1.", False, WD_ALIGN_PARAGRAPH.CENTER),
        (1, 1): ("Project Title: NetStats — Linux Kernel Network Traffic Statistics Monitor", False, WD_ALIGN_PARAGRAPH.LEFT),
        (1, 2): ("Max marks", True, WD_ALIGN_PARAGRAPH.CENTER),
        (1, 3): ("USN", True, WD_ALIGN_PARAGRAPH.CENTER),
        (2, 3): ("2GI23CS177", True, WD_ALIGN_PARAGRAPH.CENTER),
        (2, 4): ("2GI24CS405", True, WD_ALIGN_PARAGRAPH.CENTER),
        (3, 3): ("Vedant Dalavi", False, WD_ALIGN_PARAGRAPH.CENTER),
        (3, 4): ("Om Aximani", False, WD_ALIGN_PARAGRAPH.CENTER),
        (4, 0): ("2.", False, WD_ALIGN_PARAGRAPH.CENTER),
        (4, 1): ("System Design (Architecture / Kernel-User Interface)", False, WD_ALIGN_PARAGRAPH.LEFT),
        (4, 2): ("4", False, WD_ALIGN_PARAGRAPH.CENTER),
        (5, 0): ("3.", False, WD_ALIGN_PARAGRAPH.CENTER),
        (5, 1): ("Implementation Correctness & Logic", False, WD_ALIGN_PARAGRAPH.LEFT),
        (5, 2): ("8", False, WD_ALIGN_PARAGRAPH.CENTER),
        (6, 0): ("4.", False, WD_ALIGN_PARAGRAPH.CENTER),
        (6, 1): ("Project Presentation", False, WD_ALIGN_PARAGRAPH.LEFT),
        (6, 2): ("2", False, WD_ALIGN_PARAGRAPH.CENTER),
        (7, 0): ("5.", False, WD_ALIGN_PARAGRAPH.CENTER),
        (7, 1): ("Individual Contribution", False, WD_ALIGN_PARAGRAPH.LEFT),
        (7, 2): ("4", False, WD_ALIGN_PARAGRAPH.CENTER),
        (8, 0): ("6.", False, WD_ALIGN_PARAGRAPH.CENTER),
        (8, 1): ("Code Quality, Documentation & Comments", False, WD_ALIGN_PARAGRAPH.LEFT),
        (8, 2): ("2", False, WD_ALIGN_PARAGRAPH.CENTER),
        (9, 1): ("Total", True, WD_ALIGN_PARAGRAPH.LEFT),
        (9, 2): ("20", True, WD_ALIGN_PARAGRAPH.CENTER),
    }

    for ri, row in enumerate(t1.rows):
        set_row_cant_split(row)
        for ci in range(5):
            cell = row.cells[ci]
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            set_cell_margins(cell, top=55, bottom=55, left=80, right=80)
            if (ri, ci) in cell_texts:
                txt, is_b, al = cell_texts[(ri, ci)]
                p = cell.paragraphs[0]
                p.alignment = al
                p.paragraph_format.space_before = Pt(0)
                p.paragraph_format.space_after = Pt(0)
                add_run_styled(p, txt, size=10.5, bold=is_b)

    add_p(doc, "", size=6, space_before=0, space_after=8)

    t2 = doc.add_table(rows=7, cols=6)
    t2.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_borders(t2, color="000000", sz="4")
    r_widths = [1.25, 0.55, 1.25, 1.2, 1.15, 1.15]
    set_table_fixed_widths(t2, r_widths)
    t2.cell(0, 0).merge(t2.cell(0, 5))

    p0 = t2.cell(0, 0).paragraphs[0]
    p0.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p0.paragraph_format.space_before = Pt(0)
    p0.paragraph_format.space_after = Pt(0)
    set_cell_margins(t2.cell(0, 0), top=60, bottom=60, left=80, right=80)
    add_run_styled(p0, "Course Project Evaluation Rubric (20 Marks)", size=10.5, bold=True)

    rubric_headers = [
        "Criteria",
        "Marks",
        "Exemplary – A (Far Exceeds Standard)",
        "Above Average – B (Exceeds Standard)",
        "Adequate – C (Meets Standard)",
        "Inadequate – D (Below Standard)",
    ]
    rubric_rows = [
        (
            "System Design (Architecture / Kernel-User Interface)",
            "4",
            "Clear architecture; correct and effective use of kernel subsystems and interfaces (4)",
            "Mostly clear design with good modular structure (3)",
            "Basic design; limited modularity or interface clarity (2)",
            "Poor or missing design; incorrect architecture (1)",
        ),
        (
            "Implementation Correctness & Logic",
            "8",
            "Fully functional; correct logic; handles all cases, concurrency, and teardown safely (8)",
            "Mostly correct; minor logical or runtime issues (6)",
            "Partially functional; noticeable logical errors (4)",
            "Incorrect or incomplete implementation (2)",
        ),
        (
            "Project Presentation",
            "2",
            "Clear, confident, well-structured presentation (2)",
            "Clear but lacks engagement or polish (1.5)",
            "Understandable but poorly structured (1)",
            "Unclear or disorganized presentation (0.5)",
        ),
        (
            "Individual Contribution",
            "4",
            "Significant and consistent contribution across all phases (4)",
            "Active participation with minor gaps (3)",
            "Partial or uneven contribution (2)",
            "Minimal or unclear contribution (1)",
        ),
        (
            "Code Quality, Documentation & Comments",
            "2",
            "Clean, readable, well-commented code with proper documentation (2)",
            "Mostly clean code with minor documentation gaps (1.5)",
            "Readable code with limited comments (1)",
            "Poorly written code with no documentation (0.5)",
        ),
    ]

    set_row_cant_split(t2.rows[1])
    for ci, txt in enumerate(rubric_headers):
        cell = t2.rows[1].cells[ci]
        cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        set_cell_shading(cell, "F1F5F9")
        set_cell_margins(cell, top=55, bottom=55, left=65, right=65)
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        add_run_styled(p, txt, size=9.5, bold=True)

    for ri, rdata in enumerate(rubric_rows):
        row = t2.rows[ri + 2]
        set_row_cant_split(row)
        for ci, txt in enumerate(rdata):
            cell = row.cells[ci]
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            set_cell_margins(cell, top=50, bottom=50, left=65, right=65)
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER if ci == 1 else WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.05
            add_run_styled(p, txt, size=9.2, bold=(ci in (0, 1)))


def build_program_outcomes_page(doc: Document) -> None:
    doc.add_page_break()
    pos = [
        ("1.", "Engineering knowledge: ", "Apply the knowledge of mathematics, science, engineering fundamentals, and an engineering specialization to the solution of complex engineering problems."),
        ("2.", "Problem analysis: ", "Identify, formulate, research literature, and analyze complex engineering problems reaching substantiated conclusions using first principles of mathematics, natural sciences, and engineering sciences."),
        ("3.", "Design/development of solutions: ", "Design solutions for complex engineering problems and design system components or processes that meet the specified needs with appropriate consideration for the public health and safety, and the cultural, societal, and environmental considerations."),
        ("4.", "Conduct investigations of complex problems: ", "Use research-based knowledge and research methods including design of experiments, analysis and interpretation of data, and synthesis of the information to provide valid conclusions."),
        ("5.", "Modern tool usage: ", "Create, select, and apply appropriate techniques, resources, and modern engineering and IT tools including prediction and modeling to complex engineering activities with an understanding of the limitations."),
        ("6.", "The Engineer and The World: ", "Analyze and evaluate societal and environmental aspects while solving complex engineering problems for its impact on sustainability with reference to economy, health, safety, legal framework, culture and environment."),
        ("7.", "Ethics: ", "Apply ethical principles and commit to professional ethics and responsibilities and norms of the engineering practice."),
        ("8.", "Individual and collaborative team work: ", "Function effectively as an individual, and as a member or leader in diverse teams, and in multidisciplinary settings."),
        ("9.", "Communication: ", "Communicate effectively on complex engineering activities with the engineering community and with society at large, such as, being able to comprehend and write effective reports and design documentation, make effective presentations, and give and receive clear instructions."),
        ("10.", "Project management and finance: ", "Demonstrate knowledge and understanding of the engineering and management principles and apply these to one’s own work, as a member and leader in a team, to manage projects and in multidisciplinary environments."),
        ("11.", "Life-long learning: ", "Recognize the need for, and have the preparation and ability to engage in independent and life-long learning in the broadest context of technological change."),
    ]

    t = doc.add_table(rows=1 + len(pos), cols=2)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_borders(t, color="000000", sz="4")
    set_table_fixed_widths(t, [0.48, 6.07])
    t.cell(0, 0).merge(t.cell(0, 1))
    p0 = t.cell(0, 0).paragraphs[0]
    p0.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p0.paragraph_format.space_before = Pt(0)
    p0.paragraph_format.space_after = Pt(0)
    set_cell_margins(t.cell(0, 0), top=55, bottom=55, left=80, right=80)
    add_run_styled(p0, "PROGRAM OUTCOMES (POs)", size=11, bold=True)

    for ri, (num, lead, desc) in enumerate(pos):
        row = t.rows[ri + 1]
        set_row_cant_split(row)
        c0, c1 = row.cells[0], row.cells[1]
        c0.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        c1.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        set_cell_margins(c0, top=42, bottom=42, left=60, right=60)
        set_cell_margins(c1, top=42, bottom=42, left=80, right=80)

        p_num = c0.paragraphs[0]
        p_num.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_num.paragraph_format.space_before = Pt(0)
        p_num.paragraph_format.space_after = Pt(0)
        add_run_styled(p_num, num, size=10)

        p_desc = c1.paragraphs[0]
        p_desc.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p_desc.paragraph_format.space_before = Pt(0)
        p_desc.paragraph_format.space_after = Pt(0)
        p_desc.paragraph_format.line_spacing = 1.06
        add_run_styled(p_desc, lead, size=10, bold=True)
        add_run_styled(p_desc, desc, size=10)


def build_front_matter_unbordered(doc: Document, toc_pages: Dict[str, str]) -> None:
    sec2 = doc.add_section(WD_SECTION.NEW_PAGE)
    set_page_setup(sec2, top=0.75, bottom=0.75, left=0.85, right=0.75)
    set_double_page_border(sec2, enabled=False)
    set_page_number_format(sec2, fmt="lowerRoman", start=None)
    configure_page_number_footer(sec2)

    add_p(doc, "ACKNOWLEDGEMENTS", size=14, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_before=6, space_after=18)

    add_p(
        doc,
        "The satisfaction that accompanies the successful completion of this course project would be incomplete without acknowledging the people who made it possible, without whose constant guidance and encouragement our efforts would have gone in vain. We consider ourselves privileged to express our sincere gratitude and respect towards all those who guided us through the completion of this project.",
        size=12,
        first_line_indent=0.45,
        space_after=12,
        line_spacing=1.35,
    )

    p2 = add_p(doc, "", first_line_indent=0.45, space_after=12, line_spacing=1.35)
    add_run_styled(p2, "We convey our sincere thanks to our Principal, ", size=12)
    add_run_styled(p2, "Dr. Vijay Athavale", size=12, bold=True)
    add_run_styled(p2, " and the ", size=12)
    add_run_styled(p2, "Management at The Karnataka Law Society’s Gogte Institute of Technology, Belagavi", size=12, bold=True)
    add_run_styled(
        p2,
        ", for their continuous support and for providing the infrastructure and academic environment required for the successful completion of this project.",
        size=12,
    )

    p3 = add_p(doc, "", first_line_indent=0.45, space_after=12, line_spacing=1.35)
    add_run_styled(p3, "We express our deep sense of gratitude to ", size=12)
    add_run_styled(p3, "Dr. Rudragoud Patil, HOD of the Dept. of Computer Science & Engineering", size=12, bold=True)
    add_run_styled(p3, ", and our course project guide, ", size=12)
    add_run_styled(p3, "Prof. Anusha Hodlur", size=12, bold=True)
    add_run_styled(p3, " (", size=12)
    add_run_styled(p3, "Dept. of Electronics and Communication Engineering", size=12, bold=True)
    add_run_styled(
        p3,
        "), for their invaluable technical guidance, constructive feedback, and constant encouragement throughout the design, kernel implementation, and verification of NetStats.",
        size=12,
    )

    add_p(
        doc,
        "Our heartfelt gratitude also goes out to our parents and friends for their unwavering encouragement, cooperation, and moral support throughout this endeavor.",
        size=12,
        first_line_indent=0.45,
        space_after=0,
        line_spacing=1.35,
    )

    # Abstract
    doc.add_page_break()
    add_p(doc, "ABSTRACT", size=14, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_before=6, space_after=18)

    add_p(
        doc,
        "NetStats is a lightweight, high-performance Linux network traffic statistics monitoring system powered by a custom out-of-tree Linux kernel module (netstats.ko). Conventional userspace packet-inspection tools such as packet sniffers and socket-capture utilities incur substantial overhead because packets must be copied across the kernel-to-user boundary for classification and accounting. NetStats eliminates this bottleneck by performing real-time IPv4 packet inspection and protocol classification directly inside the Linux kernel networking stack.",
        size=12,
        space_after=10,
        line_spacing=1.35,
    )
    add_p(
        doc,
        "The kernel module registers two Netfilter IPv4 hooks—NF_INET_LOCAL_IN for incoming (RX) traffic and NF_INET_LOCAL_OUT for outgoing (TX) traffic—and classifies every IPv4 packet into TCP, UDP, ICMP, or Other categories without dropping or delaying traffic (always returning NF_ACCEPT). Directional packet and byte totals are maintained using lock-free 64-bit atomic counters (atomic64_t), ensuring concurrency safety across SoftIRQ and multi-core SMP contexts. A configurable periodic kernel timer (struct timer_list, 250 ms to 5000 ms) computes instantaneous packet rates (PPS) and byte throughput (BPS) while waking blocking userspace consumers via kernel wait queues.",
        size=12,
        space_after=10,
        line_spacing=1.35,
    )
    add_p(
        doc,
        "Metrics and runtime controls are exposed through a custom character device driver (/dev/netstats, mode 0660) implementing open(), release(), read(), poll(), and unlocked_ioctl() with a fixed-width binary ABI (include/netstats_uapi.h). A zero-dependency Python HTTP backend interacts with the driver via fcntl.ioctl(), maintains a 60-sample rolling ring buffer, and serves a responsive dark-themed HTML5 Canvas observability dashboard alongside a standalone C CLI debugger and an offline loopback traffic generator inside an Ubuntu Server 24.04 LTS Vagrant VM.",
        size=12,
        space_after=0,
        line_spacing=1.35,
    )

    # Table of Contents
    doc.add_page_break()
    add_p(doc, "Table of Contents", size=15, bold=True, underline=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_before=6, space_after=22)

    toc_rows = [
        ["1", "Problem Statement", toc_pages["1"]],
        ["2", "Objectives and Scope of the Project", toc_pages["2"]],
        ["3", "System Design (Architecture)", toc_pages["3"]],
        ["4", "Implementation and Logic", toc_pages["4"]],
        ["5", "Results and Outputs", toc_pages["5"]],
        ["6", "Conclusion", toc_pages["6"]],
        ["7", "References", toc_pages["7"]],
    ]
    tbl = doc.add_table(rows=1 + len(toc_rows), cols=3)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_borders(tbl, color="000000", sz="4")
    widths = [0.85, 4.35, 1.15]
    set_table_fixed_widths(tbl, widths)

    for ci, htxt in enumerate(["S. No.", "Content", "Page No."]):
        cell = tbl.rows[0].cells[ci]
        cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        set_cell_margins(cell, top=110, bottom=110, left=100, right=100)
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER if ci != 1 else WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        add_run_styled(p, htxt, size=12, bold=True)

    for ri, rdata in enumerate(toc_rows):
        row = tbl.rows[ri + 1]
        set_row_cant_split(row)
        for ci, val in enumerate(rdata):
            cell = row.cells[ci]
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            set_cell_margins(cell, top=110, bottom=110, left=100, right=100)
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER if ci != 1 else WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            add_run_styled(p, val, size=12)


def build_main_body(doc: Document, arch_img_path: str) -> None:
    sec3 = doc.add_section(WD_SECTION.NEW_PAGE)
    set_page_setup(sec3, top=0.72, bottom=0.70, left=0.85, right=0.72)
    set_double_page_border(sec3, enabled=False)
    set_page_number_format(sec3, fmt="decimal", start=1)
    configure_page_number_footer(sec3)

    p_title = add_p(doc, "", align=WD_ALIGN_PARAGRAPH.LEFT, space_before=0, space_after=6)
    add_run_styled(p_title, "PROJECT TITLE: ", size=13, bold=True, italic=True)
    add_run_styled(p_title, "NetStats — Linux Kernel Network Traffic Statistics Monitor", size=13, italic=True)

    # 1. Problem Statement
    add_section_heading(doc, "1. Problem Statement", space_before=2)
    add_p(
        doc,
        "Modern Linux servers, embedded gateways, and virtualized cloud hosts process continuous streams of IPv4 network traffic across multiple transport protocols. Accurate, low-overhead visibility into directional packet counts, byte volume, instantaneous throughput, and protocol composition is essential for diagnosing network bottlenecks, validating service behavior, and detecting anomalous traffic patterns.",
        size=11,
        space_after=5,
        line_spacing=1.12,
    )
    add_p(
        doc,
        "Existing monitoring approaches exhibit a clear trade-off between granularity and performance overhead. Interface-level counters exposed via /proc/net/dev or sysfs report aggregate RX/TX totals but lack per-protocol (TCP, UDP, ICMP, Other) visibility and configurable kernel-driven rate sampling. Conversely, userspace packet capture utilities built on AF_PACKET or libpcap (such as tcpdump) copy packet frames across the kernel-to-user boundary and trigger frequent context switches, introducing measurable CPU and memory overhead under sustained traffic loads.",
        size=11,
        space_after=5,
        line_spacing=1.12,
    )
    add_p(
        doc,
        "Therefore, there is a need for a lightweight, concurrency-safe Linux kernel device driver that inspects IPv4 packets directly inside the kernel networking stack, aggregates directional and protocol-level statistics without lock contention on the packet fast path, computes periodic throughput rates using kernel timers, and exposes structured snapshots cleanly to userspace applications via a standard character device interface (/dev/netstats).",
        size=11,
        space_after=6,
        line_spacing=1.12,
    )

    # 2. Objectives and Scope
    add_section_heading(doc, "2. Objectives and Scope of the Project", space_before=6)
    add_sub_heading(doc, "Objectives:", space_before=2)
    objectives = [
        ("Kernel-Level Packet Accounting: ", "Develop an out-of-tree Linux kernel module (netstats.ko) that attaches to Netfilter IPv4 hooks (NF_INET_LOCAL_IN and NF_INET_LOCAL_OUT) to passively monitor incoming and outgoing traffic without altering or dropping packets."),
        ("Protocol Classification: ", "Parse IPv4 headers safely using skb_header_pointer() to classify traffic into TCP, UDP, ICMP, and Other protocols while tracking both packet counts and byte totals."),
        ("Lock-Free Concurrency: ", "Maintain all packet and byte counters using 64-bit atomic primitives (atomic64_t) so SoftIRQ packet paths remain completely lock-free across multi-core SMP systems."),
        ("Periodic Kernel Sampling & Rate Calculation: ", "Implement a configurable Linux kernel timer (struct timer_list) supporting 250 ms to 5000 ms intervals to compute delta-based packets-per-second (PPS) and bytes-per-second (BPS) rates and notify waiting readers through wait queues."),
        ("Character Device Driver Interface: ", "Expose a dynamic character device (/dev/netstats, mode 0660) implementing open(), release(), read(), poll(), and unlocked_ioctl() commands over a versioned, fixed-width binary ABI (include/netstats_uapi.h)."),
        ("Userspace Observability & Tooling: ", "Build a standalone C debugging CLI (netstats_cli), a zero-dependency Python HTTP REST backend communicating via fcntl.ioctl(), a real-time HTML5 Canvas web dashboard, and an offline loopback traffic generator."),
        ("Reproducible VM Environment & Safe Lifecycle: ", "Package the build, udev permissions, and demonstration workflow inside an Ubuntu Server 24.04 LTS Vagrant VM while verifying clean module load/unload and counter reset under active traffic."),
    ]
    for lead, desc in objectives:
        add_bullet(doc, lead, desc, size=11, space_after=2.5)

    add_sub_heading(doc, "Scope:", space_before=5)
    add_p(
        doc,
        "The project focuses on local host IPv4 traffic accounting, Linux character device driver architecture, Netfilter hook integration, kernel timer rate estimation, binary kernel-to-userspace IOCTL communication, and live browser-based visualization. The system runs cleanly inside a portable VirtualBox/Vagrant Ubuntu 24.04 LTS environment (Linux Kernel 6.8+) and operates completely offline using loopback traffic workloads. Its modular design allows straightforward extension to IPv6 hooks, per-interface statistics, netlink streaming, or Prometheus/Grafana observability pipelines.",
        size=11,
        space_after=4,
        line_spacing=1.12,
    )

    # 3. System Design (Architecture)
    add_section_heading(doc, "3. System Design (Architecture)", space_before=0, page_break_before=True)
    add_p(
        doc,
        "NetStats follows a strictly layered kernel-to-userspace architecture that separates high-frequency packet accounting inside the Linux kernel from low-frequency presentation, history buffering, and user control in userspace. The system is deployed inside an Ubuntu Server 24.04 LTS guest virtual machine managed by Vagrant and VirtualBox, with port 8080 forwarded to the host machine so the observability dashboard can be accessed from any host web browser.",
        size=11.5,
        space_after=8,
    )

    if os.path.exists(arch_img_path):
        p_img = doc.add_paragraph()
        p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_img.paragraph_format.space_before = Pt(2)
        p_img.paragraph_format.space_after = Pt(2)
        p_img.add_run().add_picture(arch_img_path, width=Inches(6.2))
        add_p(
            doc,
            "Figure 1: NetStats End-to-End Layered System Architecture (Host Browser, Userspace Stack, /dev/netstats UAPI, and Kernel Subsystems)",
            size=9.8,
            bold=True,
            italic=True,
            align=WD_ALIGN_PARAGRAPH.CENTER,
            space_before=2,
            space_after=6,
        )

    add_sub_heading(doc, "3.1 Architectural Layers and Subsystems", space_before=6)
    arch_items = [
        ("Netfilter IPv4 Hook Subsystem (netstats_netfilter.c): ", "Registers two passive hooks at priority NF_IP_PRI_FIRST on init_net: NF_INET_LOCAL_IN for incoming packets delivered to local sockets (RX) and NF_INET_LOCAL_OUT for outgoing packets originating locally (TX). Each hook validates the sk_buff and IPv4 header before invoking the statistics recorder and unconditionally returns NF_ACCEPT."),
        ("Atomic Statistics Engine (netstats_stats.c): ", "Encapsulates 12 lock-free atomic64_t counters covering directional packets/bytes (rx_packets, tx_packets, rx_bytes, tx_bytes) and per-protocol packets/bytes (TCP, UDP, ICMP, Other). Lock-free increments prevent deadlocks and contention in SoftIRQ context."),
        ("Periodic Sampling Timer & Rate Engine (netstats_timer.c): ", "Uses a kernel timer_list callback firing at a configurable interval (default 1000 ms, range 250–5000 ms). On each tick, it snapshots cumulative counters, computes unsigned wrap-safe deltas, derives rx_pps, tx_pps, rx_bps, and tx_bps, updates the shared netstats_snapshot under spin_lock_irqsave(), increments sample_seq, and wakes waiting readers via wake_up_interruptible()."),
        ("Character Device Driver (netstats_device.c): ", "Dynamically allocates a major/minor number via alloc_chrdev_region(), registers a cdev, creates the netstats device class with a custom devnode callback setting mode 0660, and publishes /dev/netstats. Supports open(), release(), read(), poll(), and unlocked_ioctl() with per-file-descriptor sequence tracking."),
        ("Userspace Backend & Dashboard (backend/ & dashboard/): ", "A Python HTTP server (0.0.0.0:8080) communicates with /dev/netstats through fcntl.ioctl() and binary struct unpacking, buffers the latest 60 periodic samples in a thread-safe deque, and serves both JSON REST endpoints and an interactive HTML5 Canvas web dashboard."),
        ("CLI Debugger & Traffic Generator (tools/): ", "Includes a native C diagnostic tool (netstats_cli) exercising direct ioctl() and poll() calls, plus an offline Python loopback traffic generator (traffic_gen.py) capable of producing controlled TCP, UDP, ICMP, and mixed workloads."),
    ]
    for lead, desc in arch_items:
        add_bullet(doc, lead, desc, size=10.5, space_after=2.5)

    add_sub_heading(doc, "3.2 Shared Binary ABI and IOCTL Command Specification", space_before=8)
    add_p(
        doc,
        "Kernel-space and userspace share a single header file (include/netstats_uapi.h) defining fixed-width integer types (__u32, __u64) and four type-safe IOCTL commands under magic character 'N' (0x4E). Using explicit fixed-width types ensures identical binary layout (152 bytes for struct netstats_snapshot and 32 bytes for struct netstats_info) across C and Python consumers without alignment ambiguity.",
        size=11.5,
        space_after=6,
    )
    add_styled_table(
        doc,
        headers=["IOCTL Command", "Direction & Macro", "Hex Code", "Payload / Purpose"],
        rows=[
            ["NETSTATS_IOC_GET_STATS", "_IOR('N', 1, struct netstats_snapshot)", "0x80984E01", "Copies latest 152-byte cumulative counters and rate snapshot to userspace"],
            ["NETSTATS_IOC_RESET_STATS", "_IO('N', 2)", "0x00004E02", "Atomically zeroes all cumulative counters and resets timer delta baseline"],
            ["NETSTATS_IOC_SET_INTERVAL", "_IOW('N', 3, __u32)", "0x40044E03", "Updates sampling interval (validated to 250–5000 ms; returns -EINVAL otherwise)"],
            ["NETSTATS_IOC_GET_INFO", "_IOR('N', 4, struct netstats_info)", "0x80204E04", "Returns 32-byte driver version, ABI version, and interval bounds"],
        ],
        col_widths=[1.95, 1.75, 0.90, 2.00],
        font_size=9.0,
        center_cols=[2],
    )

    add_sub_heading(doc, "3.3 Concurrency, Locking, and Safe Teardown Design", space_before=6)
    add_p(
        doc,
        "Linux kernel network hooks execute in SoftIRQ (atomic) context where sleeping is strictly forbidden, whereas character device system calls execute in process context and timer callbacks execute in SoftIRQ context. To guarantee zero race conditions and zero deadlocks:",
        size=11.5,
        space_after=5,
    )
    add_bullet(doc, "Packet Fast Path: ", "Uses only atomic64_inc() and atomic64_add()—no spinlocks or mutexes are ever acquired per packet.", size=11, space_after=3)
    add_bullet(doc, "Snapshot Synchronization: ", "Shared sampler state (latest_snapshot, prev_counters, interval_ms, sample_seq) is guarded by spin_lock_irqsave()/spin_unlock_irqrestore(), preventing deadlocks between process-context IOCTLs and SoftIRQ timer ticks.", size=11, space_after=3)
    add_bullet(doc, "Reverse-Order Teardown: ", "Initialization proceeds strictly in order: Stats -> Character Device -> Netfilter Hooks -> Sampling Timer. On unload (netstats_exit), teardown reverses the sequence: stop timer synchronously via del_timer_sync(), unregister Netfilter hooks, then destroy /dev/netstats and cdev—ensuring no callback accesses freed state.", size=11, space_after=6)

    add_sub_heading(doc, "3.4 REST API Interface Specification", space_before=6)
    add_styled_table(
        doc,
        headers=["Endpoint", "Method", "Description & Error Semantics"],
        rows=[
            ["/", "GET", "Serves the static HTML5/CSS/JS observability dashboard"],
            ["/api/stats", "GET", "Returns latest snapshot JSON (cumulative totals, PPS, BPS, Mbps); HTTP 503 if module unloaded"],
            ["/api/history", "GET", "Returns rolling array of up to 60 periodic snapshots collected in background"],
            ["/api/health", "GET", "Reports backend uptime, /dev/netstats availability, and driver ABI metadata"],
            ["/api/config", "POST", "Updates kernel sampling interval via JSON body {\"interval_ms\": 500}"],
            ["/api/reset", "POST", "Invokes NETSTATS_IOC_RESET_STATS and clears userspace rolling history"],
        ],
        col_widths=[1.15, 0.75, 4.7],
        font_size=9.5,
        center_cols=[1],
        trailing_space=False,
    )

    # 4. Implementation and Logic
    add_section_heading(doc, "4. Implementation and Logic", space_before=0, page_break_before=True)
    add_p(
        doc,
        "The NetStats codebase is organized into cleanly decoupled kernel-space C modules (kernel/), a shared UAPI header (include/netstats_uapi.h), a Python 3 backend (backend/), a vanilla JavaScript HTML5 Canvas frontend (dashboard/), userspace utilities (tools/), and shell automation scripts (scripts/). All kernel source files compile cleanly against Linux Kernel 6.8+ headers via Kbuild into a single loadable kernel object, netstats.ko.",
        size=11.5,
        space_after=8,
    )

    add_sub_heading(doc, "4.1 Module Lifecycle Management (kernel/netstats_main.c)", space_before=4)
    add_p(
        doc,
        "The entry point netstats_init() orchestrates subsystem startup using standard Linux kernel goto error-unwinding labels. If Netfilter registration fails, the character device is cleanly torn down; if timer setup fails, both Netfilter hooks and the character device are released before returning the negative errno code. On module removal, netstats_exit() invokes netstats_timer_exit(), netstats_netfilter_exit(), and netstats_device_exit() in strict reverse order.",
        size=11.5,
        space_after=6,
    )

    add_sub_heading(doc, "4.2 Netfilter IPv4 Packet Interception (kernel/netstats_netfilter.c)", space_before=4)
    add_p(
        doc,
        "Two struct nf_hook_ops structures are registered against init_net using nf_register_net_hook() for NFPROTO_IPV4 at NF_INET_LOCAL_IN and NF_INET_LOCAL_OUT with priority NF_IP_PRI_FIRST. Inside each callback, skb_header_pointer(skb, 0, sizeof(_iph), &_iph) safely accesses the IPv4 header even for non-linear socket buffers, falling back to ip_hdr(skb) when appropriate. After confirming iph->version == 4, the hook passes direction, iph->protocol, and skb->len to netstats_stats_record() and returns NF_ACCEPT.",
        size=11.5,
        space_after=6,
    )
    add_code_block(
        doc,
        """static unsigned int netstats_hook_rx(void *priv, struct sk_buff *skb,
                                     const struct nf_hook_state *state)
{
    const struct iphdr *iph;
    struct iphdr _iph;

    if (unlikely(!skb))
        return NF_ACCEPT;

    iph = skb_header_pointer(skb, 0, sizeof(_iph), &_iph);
    if (!iph)
        iph = ip_hdr(skb);
    if (unlikely(!iph || iph->version != 4))
        return NF_ACCEPT;

    netstats_stats_record(NETSTATS_DIR_RX, iph->protocol, skb->len);
    return NF_ACCEPT;
}""",
        caption="Listing 1: Passive Netfilter RX Hook Implementation (kernel/netstats_netfilter.c)",
    )

    add_sub_heading(doc, "4.3 Lock-Free Atomic Counters (kernel/netstats_stats.c)", space_before=4)
    add_p(
        doc,
        "All traffic counters are stored in a static struct netstats_atomic_counters containing atomic64_t fields for RX/TX packets and bytes as well as TCP (IPPROTO_TCP), UDP (IPPROTO_UDP), ICMP (IPPROTO_ICMP), and Other protocols. netstats_stats_record() updates the directional counters and switches on the IPv4 protocol byte to increment the matching protocol bucket. Because atomic64_inc() and atomic64_add() compile to single lock-prefixed hardware instructions on x86_64, packet accounting adds negligible latency and requires no spinlock acquisition.",
        size=11.5,
        space_after=6,
    )

    add_sub_heading(doc, "4.4 Periodic Kernel Timer & Rate Calculation (kernel/netstats_timer.c)", space_before=4)
    add_p(
        doc,
        "The sampling subsystem initializes a struct timer_list via timer_setup() and schedules it with mod_timer(&sampler.timer, jiffies + msecs_to_jiffies(interval)). On each expiration, netstats_timer_callback() reads the cumulative atomic counters, acquires spin_lock_irqsave(&sampler.lock, flags), and computes guarded deltas against prev_counters (preventing underflow if a concurrent reset occurs). Instantaneous rates are scaled to per-second units using integer arithmetic: rate = (delta * 1000) / interval_ms. Finally, the callback stamps the snapshot with ktime_get_real_ns(), increments sample_seq, releases the lock, wakes any poll() waiters with wake_up_interruptible(&sampler.waitq), and re-arms the timer.",
        size=11.5,
        space_after=6,
    )
    add_code_block(
        doc,
        """sampler.latest_snapshot.sample_seq   = ++sampler.sample_seq;
sampler.latest_snapshot.timestamp_ns = ktime_get_real_ns();
sampler.latest_snapshot.rates.rx_pps = (rx_pkts_delta * 1000) / interval;
sampler.latest_snapshot.rates.tx_pps = (tx_pkts_delta * 1000) / interval;
sampler.latest_snapshot.rates.rx_bps = (rx_bytes_delta * 1000) / interval;
sampler.latest_snapshot.rates.tx_bps = (tx_bytes_delta * 1000) / interval;
spin_unlock_irqrestore(&sampler.lock, flags);
wake_up_interruptible(&sampler.waitq);""",
        caption="Listing 2: Periodic Rate Computation and Wait-Queue Notification (kernel/netstats_timer.c)",
    )

    add_sub_heading(doc, "4.5 Character Device Driver & IOCTL Handling (kernel/netstats_device.c)", space_before=4)
    add_p(
        doc,
        "During initialization, netstats_device_init() allocates a dynamic device number with alloc_chrdev_region(), registers netstats_fops via cdev_init()/cdev_add(), creates the sysfs class using the Linux 6.4+ single-argument class_create(NETSTATS_CLASS_NAME), attaches a netstats_devnode() callback setting *mode = 0660, and invokes device_create() to instantiate /dev/netstats.",
        size=11.5,
        space_after=6,
    )
    add_p(
        doc,
        "Each open() allocates a per-file-descriptor struct netstats_file_ctx tracking last_seq, which is freed in release(). This allows multiple concurrent readers (e.g., the Python backend and netstats_cli --watch) to independently block in poll() via poll_wait() until netstats_timer_get_seq() exceeds their own last_seq, returning EPOLLIN | EPOLLRDNORM. The unlocked_ioctl() handler validates _IOC_TYPE(cmd) == 'N' (returning -ENOTTY for unrecognized commands), copies structs safely with copy_to_user()/copy_from_user(), and supports both 64-bit and CONFIG_COMPAT callers.",
        size=11.5,
        space_after=6,
    )

    add_sub_heading(doc, "4.6 Shared UAPI Header (include/netstats_uapi.h)", space_before=4)
    add_code_block(
        doc,
        """struct netstats_snapshot {
    __u32 version;                        /* NETSTATS_ABI_VERSION (1) */
    __u32 interval_ms;                    /* Active sampling interval (ms) */
    __u64 timestamp_ns;                   /* Snapshot timestamp (ns) */
    __u64 sample_seq;                     /* Monotonic sample sequence */
    struct netstats_counters cumulative;  /* RX/TX + TCP/UDP/ICMP/Other */
    struct netstats_rates rates;          /* rx_pps, tx_pps, rx_bps, tx_bps */
};""",
        caption="Listing 3: Shared 152-Byte Snapshot ABI Structure (include/netstats_uapi.h)",
    )

    add_sub_heading(doc, "4.7 Python Backend, Web Dashboard, CLI & Automation", space_before=4)
    add_bullet(doc, "KernelClient (backend/kernel_client.py): ", "Opens /dev/netstats using os.open(), issues binary fcntl.ioctl() calls matching the exact hex command codes (0x80984E01, 0x4E02, 0x40044E03, 0x80204E04), unpacks the 152-byte snapshot via struct.unpack('=IIQQ12Q4Q', buf), and derives rx_mbps/tx_mbps.", size=10.5, space_after=2.5)
    add_bullet(doc, "StatsManager & HTTP Server (backend/api.py, backend/server.py): ", "Runs a daemon collector thread polling every 500 ms and appending new sample_seq entries into a thread-safe deque(maxlen=60). Built solely on Python’s standard http.server module, it serves static dashboard files and JSON endpoints with honest HTTP 503 diagnostics whenever the kernel module is unloaded.", size=10.5, space_after=2.5)
    add_bullet(doc, "Observability Dashboard (dashboard/index.html, styles.css, app.js): ", "Renders real-time dual-series HTML5 Canvas line charts for Throughput (Mbps) and Packet Rate (PPS), a Protocol Breakdown donut chart (TCP/UDP/ICMP/Other), cumulative KPI cards, a sampling interval selector (250/500/1000/2000/5000 ms), and a live Reset Counters button.", size=10.5, space_after=2.5)
    add_bullet(doc, "C CLI & Traffic Generator (tools/netstats_cli.c, tools/traffic_gen.py): ", "netstats_cli supports --info, --stats, --json, --summary, --reset, --interval, and --watch [count] (using POSIX poll()). traffic_gen.py generates reproducible loopback TCP, UDP, ICMP, and mixed workloads without requiring external internet access.", size=10.5, space_after=2.5)
    add_bullet(doc, "Vagrant & Udev Provisioning (Vagrantfile, scripts/provision.sh): ", "Provisions Ubuntu 24.04 LTS (2 vCPUs, 2 GB RAM), installs matching linux-headers-$(uname -r), creates the netstats system group, adds the vagrant user to it, and installs /etc/udev/rules.d/99-netstats.rules (KERNEL==\"netstats\", GROUP=\"netstats\", MODE=\"0660\") so non-root users can query /dev/netstats securely.", size=10.5, space_after=4)

    # 5. Results and Outputs
    add_section_heading(doc, "5. Results and Outputs", space_before=0, page_break_before=True)
    add_p(
        doc,
        "NetStats was compiled, loaded, and evaluated inside an Ubuntu Server 24.04 LTS guest virtual machine (Linux Kernel 6.8.0-151-generic, 2 vCPUs, 2048 MB RAM) using the automated loopback traffic generator (tools/traffic_gen.py) and verified across idle, single-protocol, and mixed-protocol workloads.",
        size=11.5,
        space_after=6,
    )

    add_sub_heading(doc, "5.1 Performance Benchmarks and Workload Verification", space_before=4)
    add_styled_table(
        doc,
        headers=["Workload", "Requested Rate", "Measured Rate (Loopback)", "Measured Throughput (RX / TX)", "Protocol Breakdown"],
        rows=[
            ["1. Idle System", "0 PPS", "1 PPS (SSH keepalive)", "40 B/s / 100 B/s", "2 TCP"],
            ["2. Low-Volume TCP", "50 PPS", "100 PPS", "165 KB/s / 165 KB/s", "598 TCP"],
            ["3. High-Volume TCP", "300 PPS", "550 PPS", "918 KB/s / 918 KB/s", "3,270 TCP"],
            ["4. High-Volume UDP", "300 PPS", "279 PPS", "860 KB/s / 860 KB/s", "1,636 UDP"],
            ["5. Mixed (TCP+UDP+ICMP)", "200 PPS", "440 PPS", "1.93 Mbps / 1.93 Mbps", "2,250 TCP, 1,120 UDP, 48 ICMP"],
        ],
        col_widths=[1.45, 0.9, 1.3, 1.45, 1.5],
        font_size=9.3,
        center_cols=[1],
    )
    add_p(
        doc,
        "Note: On the Linux loopback interface (127.0.0.1), locally generated packets traverse both NF_INET_LOCAL_OUT (TX) and NF_INET_LOCAL_IN (RX), producing symmetric directional counts (RX = TX) and confirming accurate dual-hook interception.",
        size=10.5,
        italic=True,
        space_after=6,
    )

    add_sub_heading(doc, "5.2 Reliability, Concurrency & Teardown Verification", space_before=4)
    add_bullet(doc, "Rapid Load/Unload Stress Test: ", "Executed 5 consecutive insmod/rmmod cycles via scripts/load.sh and scripts/unload.sh with zero kernel warnings, memory leaks, or orphaned device nodes.", size=11, space_after=3)
    add_bullet(doc, "Counter Reset Under Active Load: ", "Triggered NETSTATS_IOC_RESET_STATS during sustained 100 PPS mixed traffic; cumulative totals and rate baselines reset cleanly without race conditions or negative delta underflow.", size=11, space_after=3)
    add_bullet(doc, "Graceful Unload Behavior: ", "When netstats.ko is unloaded while the backend is running, /api/stats and /api/health transparently return HTTP 503 Service Unavailable with diagnostic details rather than fabricated metrics.", size=11, space_after=8)

    add_sub_heading(doc, "5.3 Experimental Output Screenshots", space_before=4)
    add_p(
        doc,
        "The following five figures capture the runtime verification of NetStats—from driver status and C CLI statistics to loopback traffic generation and the live web observability dashboard.",
        size=11,
        space_after=8,
    )

    # 5 logical, natural-aspect-ratio single-window screenshots (Figures 2-6)
    add_screenshot_placeholder(
        doc,
        fig_num=2,
        title="Driver Status and /dev/netstats Verification (./scripts/status.sh)",
        guidance="Single terminal capture of ./scripts/status.sh showing loaded netstats module, /dev/netstats permissions (0660), and running backend.",
        height_in=2.45,
        caption_space_after=8,
    )

    doc.add_page_break()
    add_screenshot_placeholder(
        doc,
        fig_num=3,
        title="C CLI Real-Time Statistics Snapshot (./tools/netstats_cli --stats)",
        guidance="Single terminal capture of ./tools/netstats_cli --stats displaying RX/TX packets, bytes, PPS, Mbps, and TCP/UDP/ICMP/Other counters.",
        height_in=2.95,
        caption_space_after=16,
    )
    add_screenshot_placeholder(
        doc,
        fig_num=4,
        title="Automated Loopback Traffic Generator Output (tools/traffic_gen.py)",
        guidance="Single terminal capture of python3 tools/traffic_gen.py --protocol all --duration 15 generating mixed TCP, UDP, and ICMP traffic.",
        height_in=2.95,
        caption_space_after=8,
    )

    doc.add_page_break()
    add_screenshot_placeholder(
        doc,
        fig_num=5,
        title="Live Web Dashboard — Throughput (Mbps) and Packet Rate (PPS) Charts",
        guidance="Single browser capture of http://localhost:8080 during active traffic showing KPI cards and live RX/TX Throughput & PPS canvas charts.",
        height_in=2.95,
        caption_space_after=16,
    )
    add_screenshot_placeholder(
        doc,
        fig_num=6,
        title="Web Dashboard — Protocol Breakdown Donut Chart and Controls",
        guidance="Single browser capture showing the TCP/UDP/ICMP/Other protocol breakdown donut chart, sampling interval selector, and Reset button.",
        height_in=2.95,
        caption_space_after=8,
    )

    # 6. Conclusion
    add_section_heading(doc, "6. Conclusion", space_before=0, page_break_before=True)
    add_p(
        doc,
        "NetStats successfully demonstrates the end-to-end design, implementation, and verification of a production-style Linux kernel device driver for real-time network traffic monitoring. By combining passive Netfilter IPv4 hooks (NF_INET_LOCAL_IN and NF_INET_LOCAL_OUT) with lock-free atomic64_t counters and a configurable kernel sampling timer, the module achieves accurate directional and protocol-level traffic accounting directly in kernel space without copying packet payloads to userspace or introducing fast-path lock contention.",
        size=11.5,
        space_after=8,
        line_spacing=1.25,
    )
    add_p(
        doc,
        "Exposing metrics through a dynamic character device (/dev/netstats) with a versioned binary UAPI, wait-queue poll() notifications, and type-safe IOCTL commands bridges low-level Linux kernel programming with modern observability workflows. The accompanying C CLI debugger, zero-dependency Python REST backend, HTML5 Canvas dashboard, and Vagrant-managed Ubuntu 24.04 VM make the system immediately reproducible, testable offline, and easy to inspect.",
        size=11.5,
        space_after=8,
        line_spacing=1.25,
    )
    add_p(
        doc,
        "Future enhancements can extend NetStats to support IPv6 Netfilter hooks (NFPROTO_IPV6), per-network-interface statistics filtering via net_device names, per-CPU counter arrays (DEFINE_PER_CPU) for multi-gigabit scalability, and native Prometheus /metrics exposition for integration with enterprise monitoring stacks.",
        size=11.5,
        space_after=10,
        line_spacing=1.25,
    )

    # 7. References
    add_section_heading(doc, "7. References", space_before=10)
    refs = [
        "Jonathan Corbet, Alessandro Rubini, and Greg Kroah-Hartman, Linux Device Drivers, 3rd Edition, O’Reilly Media.",
        "Robert Love, Linux Kernel Development, 3rd Edition, Addison-Wesley Professional.",
        "The Linux Kernel Documentation — Character Devices, Kernel Timers, and Locking Primitives: https://docs.kernel.org/",
        "Linux Netfilter Architecture & Hook API Documentation: https://www.netfilter.org/documentation/",
        "Linux Kernel Atomic Operations (atomic64_t) Documentation: https://docs.kernel.org/core-api/wrappers/atomic_t.html",
        "Python 3 Standard Library Documentation (fcntl, struct, http.server): https://docs.python.org/3/",
        "Vagrant & VirtualBox Documentation: https://developer.hashicorp.com/vagrant/docs",
        "NetStats Project GitHub Repository: https://github.com/OmAximani0/netstats",
    ]
    for i, ref in enumerate(refs, start=1):
        p = add_p(doc, "", size=11, align=WD_ALIGN_PARAGRAPH.LEFT, space_before=0, space_after=5, line_spacing=1.2)
        p.paragraph_format.left_indent = Inches(0.32)
        p.paragraph_format.first_line_indent = Inches(-0.32)
        add_run_styled(p, f"[{i}] ", size=11, bold=True)
        add_run_styled(p, ref, size=11)


def generate(output_path: str = OUTPUT_PATH) -> None:
    toc_pages = {
        "1": "01",
        "2": "01",
        "3": "02 – 03",
        "4": "04 – 06",
        "5": "07 – 09",
        "6": "10",
        "7": "10",
    }

    with tempfile.TemporaryDirectory() as work_dir:
        logo_path = extract_college_logo(TEMPLATE_DOCX, work_dir)
        arch_img_path = render_architecture_diagram(os.path.join(work_dir, "netstats_architecture.png"))

        doc = Document()
        normal_style = doc.styles["Normal"]
        normal_style.font.name = FONT_NAME
        normal_style.font.size = Pt(12)

        # Section 1: Cover Page through Program Outcomes (Double Border + lowerRoman)
        sec1 = doc.sections[0]
        set_page_setup(sec1, top=0.62, bottom=0.78, left=0.80, right=0.65)
        sec1.footer_distance = Inches(0.46)
        set_double_page_border(sec1, enabled=True)
        set_page_number_format(sec1, fmt="lowerRoman", start=1)
        configure_page_number_footer(sec1)

        build_cover_page(doc, logo_path)
        build_certificate_page(doc, logo_path)
        build_marks_and_rubric_page(doc)
        build_program_outcomes_page(doc)

        # Section 2: Acknowledgements, Abstract, TOC (No Border + continuous lowerRoman)
        build_front_matter_unbordered(doc, toc_pages)

        # Section 3: Problem Statement through References (No Border + Arabic from 1)
        build_main_body(doc, arch_img_path)

        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        doc.save(output_path)

    print(f"Successfully generated {output_path}")


if __name__ == "__main__":
    generate()
