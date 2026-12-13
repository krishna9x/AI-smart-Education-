"""
services/pdf_service.py — Pure-Python Valid PDF 1.4 Generator for
Certificates (with Krishna Tiwari digital signature) and Course Study Books.
Zero external C-library dependencies required.
"""
import re
import textwrap


def _pdf_escape(text):
    """Escape characters for PDF literal strings (Latin-1 safe)."""
    if text is None:
        return ""
    s = str(text)
    # Replace common Unicode punctuation with ASCII equivalents for PDF Type1 Helvetica/Times
    replacements = {
        "\u2014": "--", "\u2013": "-", "\u2018": "'", "\u2019": "'",
        "\u201c": '"', "\u201d": '"', "\u2022": "*", "\u2192": "->",
        "\u2264": "<=", "\u2265": ">=", "\u00d7": "x", "\u00b7": "*",
        "\u2026": "...", "\u00a9": "(c)",
    }
    for k, v in replacements.items():
        s = s.replace(k, v)
    s = s.encode("latin-1", errors="ignore").decode("latin-1")
    s = s.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
    return s


def _build_pdf_document(pages_streams, page_width=595, page_height=842):
    """
    Constructs a valid PDF 1.4 binary from a list of page content streams.
    Includes standard Type1 fonts:
      /F1 = Helvetica
      /F2 = Helvetica-Bold
      /F3 = Times-Roman
      /F4 = Times-BoldItalic
      /F5 = Courier
    """
    objects = []

    def add_obj(body_bytes):
        objects.append(body_bytes)
        return len(objects)  # 1-based object ID

    # 1: Catalog (placeholder, updated later)
    # 2: Pages (placeholder, updated later)
    catalog_id = add_obj(b"")
    pages_id = add_obj(b"")

    # Fonts (3..7)
    f1 = add_obj(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>")
    f2 = add_obj(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold >>")
    f3 = add_obj(b"<< /Type /Font /Subtype /Type1 /BaseFont /Times-Roman >>")
    f4 = add_obj(b"<< /Type /Font /Subtype /Type1 /BaseFont /Times-BoldItalic >>")
    f5 = add_obj(b"<< /Type /Font /Subtype /Type1 /BaseFont /Courier >>")

    font_dict = f"<< /F1 {f1} 0 R /F2 {f2} 0 R /F3 {f3} 0 R /F4 {f4} 0 R /F5 {f5} 0 R >>".encode("ascii")

    page_ids = []
    for stream_str in pages_streams:
        stream_bytes = stream_str.encode("latin-1", errors="ignore")
        content_obj = b"<< /Length " + str(len(stream_bytes)).encode("ascii") + b" >>\nstream\n" + stream_bytes + b"\nendstream"
        content_id = add_obj(content_obj)
        page_obj = (
            f"<< /Type /Page /Parent {pages_id} 0 R "
            f"/MediaBox [0 0 {page_width} {page_height}] "
            f"/Resources << /Font {font_dict.decode('ascii')} >> "
            f"/Contents {content_id} 0 R >>"
        ).encode("ascii")
        page_id = add_obj(page_obj)
        page_ids.append(page_id)

    kids_str = " ".join(f"{pid} 0 R" for pid in page_ids)
    objects[catalog_id - 1] = f"<< /Type /Catalog /Pages {pages_id} 0 R >>".encode("ascii")
    objects[pages_id - 1] = f"<< /Type /Pages /Kids [{kids_str}] /Count {len(page_ids)} >>".encode("ascii")

    # Serialize PDF with xref table
    out = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    offsets = [0]
    for idx, obj_body in enumerate(objects, start=1):
        offsets.append(len(out))
        out.extend(f"{idx} 0 obj\n".encode("ascii"))
        out.extend(obj_body)
        out.extend(b"\nendobj\n")

    xref_pos = len(out)
    out.extend(f"xref\n0 {len(objects) + 1}\n".encode("ascii"))
    out.extend(b"0000000000 65535 f \n")
    for off in offsets[1:]:
        out.extend(f"{off:010d} 00000 n \n".encode("ascii"))

    out.extend(
        f"trailer\n<< /Size {len(objects) + 1} /Root {catalog_id} 0 R >>\n"
        f"startxref\n{xref_pos}\n%%EOF\n".encode("ascii")
    )
    return bytes(out)


def _draw_centered_text(cmds, text, y, font="F2", size=16, page_width=842, color=(0.06, 0.13, 0.25)):
    escaped = _pdf_escape(text)
    # Approximate character width for centering
    avg_char_w = size * 0.50
    est_w = len(text) * avg_char_w
    x = max(50, (page_width - est_w) / 2.0)
    r, g, b = color
    cmds.append(f"BT /{font} {size} Tf {r:.3f} {g:.3f} {b:.3f} rg {x:.1f} {y:.1f} Td ({escaped}) Tj ET")


def generate_certificate_pdf(recipient_name, course_title, cert_code, issue_date_str, grade="A+", founder_name="KRISHNA TIWARI"):
    """
    Generates a landscape A4 (842 x 595 pt) professional Certificate of Completion PDF
    with candidate's registered full name, course name, unique ID, date, and
    Founder & Developer Krishna Tiwari's digital signature.
    """
    W, H = 842, 595
    cmds = []

    # Subtle cream/off-white background
    cmds.append(f"0.985 0.988 0.996 rg 0 0 {W} {H} re f")

    # Outer dark navy border
    cmds.append("0.043 0.125 0.231 RG 4 w 24 24 794 547 re S")
    # Inner gold accent border
    cmds.append("0.831 0.659 0.220 RG 1.8 w 34 34 774 527 re S")
    # Decorative corner accent lines
    cmds.append("0.129 0.549 1.000 RG 1 w 42 42 758 511 re S")

    # Top header banner bar
    cmds.append("0.043 0.125 0.231 rg 42 500 758 53 re f")
    _draw_centered_text(cmds, "SMART EDUCATION -- AI-POWERED LEARNING MANAGEMENT SYSTEM", 521, font="F2", size=12, page_width=W, color=(0.95, 0.97, 1.0))

    # Certificate Title
    _draw_centered_text(cmds, "CERTIFICATE OF COMPLETION", 448, font="F2", size=28, page_width=W, color=(0.043, 0.125, 0.231))
    # Gold underline under title
    cmds.append("0.831 0.659 0.220 RG 2 w 250 436 m 592 436 l S")

    _draw_centered_text(cmds, "THIS IS PROUDLY PRESENTED TO", 402, font="F1", size=11, page_width=W, color=(0.35, 0.42, 0.52))

    # Candidate Full Name
    _draw_centered_text(cmds, recipient_name.upper(), 356, font="F4", size=28, page_width=W, color=(0.08, 0.35, 0.72))
    cmds.append("0.75 0.80 0.88 RG 1 w 210 342 m 632 342 l S")

    _draw_centered_text(cmds, "for successfully completing all required curriculum modules, assessments,", 312, font="F3", size=13, page_width=W, color=(0.25, 0.30, 0.38))
    _draw_centered_text(cmds, "and passing the official final examination for the course:", 292, font="F3", size=13, page_width=W, color=(0.25, 0.30, 0.38))

    # Course Title (wrap if very long)
    wrapped_course = textwrap.wrap(course_title, width=54)
    cy = 250
    for line in wrapped_course[:2]:
        _draw_centered_text(cmds, line, cy, font="F2", size=18, page_width=W, color=(0.043, 0.125, 0.231))
        cy -= 24

    # Metadata row: Certificate ID, Date, Grade
    _draw_centered_text(
        cmds,
        f"Certificate ID: {cert_code}   |   Completion Date: {issue_date_str}   |   Grade: {grade}",
        196,
        font="F1",
        size=10.5,
        page_width=W,
        color=(0.35, 0.42, 0.52),
    )

    # Center Verification Seal (Gold circle)
    cx, seal_y, r = 421, 118, 34
    # Approximate circle with 4 cubic Bezier curves
    k = 0.5522847 * r
    cmds.append("0.831 0.659 0.220 RG 2 w")
    cmds.append(f"{cx} {seal_y+r} m {cx+k:.1f} {seal_y+r} {cx+r} {seal_y+k:.1f} {cx+r} {seal_y} c "
                f"{cx+r} {seal_y-k:.1f} {cx+k:.1f} {seal_y-r} {cx} {seal_y-r} c "
                f"{cx-k:.1f} {seal_y-r} {cx-r} {seal_y-k:.1f} {cx-r} {seal_y} c "
                f"{cx-r} {seal_y+k:.1f} {cx-k:.1f} {seal_y+r} {cx} {seal_y+r} c S")
    cmds.append(f"BT /F2 8 Tf 0.65 0.48 0.10 rg {cx-22} {seal_y+4} Td (VERIFIED) Tj ET")
    cmds.append(f"BT /F2 7 Tf 0.65 0.48 0.10 rg {cx-21} {seal_y-8} Td (OFFICIAL) Tj ET")

    # Left Block: Issue Date & Platform Verification
    cmds.append("0.20 0.25 0.35 RG 1.2 w 95 102 m 295 102 l S")
    cmds.append(f"BT /F2 11 Tf 0.043 0.125 0.231 rg 130 112 Td ({_pdf_escape(issue_date_str)}) Tj ET")
    cmds.append("BT /F1 9.5 Tf 0.40 0.45 0.55 rg 128 86 Td (Date of Accreditation) Tj ET")

    # Right Block: Digital Signature + KRISHNA TIWARI
    # Vector Bezier handwritten-style digital signature above name
    cmds.append("0.08 0.25 0.60 RG 1.8 w")
    cmds.append("565 132 m 578 156 592 122 605 144 c 615 158 628 128 645 140 c 662 150 680 126 705 138 c S")
    cmds.append("575 124 m 635 128 675 124 720 129 c S")
    cmds.append(f"BT /F4 13 Tf 0.08 0.25 0.60 rg 580 108 Td ({_pdf_escape(founder_name)}) Tj ET")
    cmds.append("0.20 0.25 0.35 RG 1.2 w 545 102 m 745 102 l S")
    cmds.append(f"BT /F2 10.5 Tf 0.043 0.125 0.231 rg 594 86 Td ({_pdf_escape(founder_name)}) Tj ET")
    cmds.append("BT /F1 9 Tf 0.40 0.45 0.55 rg 552 72 Td (Founder & Developer, Smart Education) Tj ET")

    stream = "\n".join(cmds)
    return _build_pdf_document([stream], page_width=W, page_height=H)


def generate_text_document_pdf(title, subtitle, sections):
    """
    Generates a clean multi-page A4 (595 x 842 pt) PDF study book or notes PDF.
    sections: list of tuples (heading, body_text)
    """
    W, H = 595, 842
    margin_x = 52
    max_chars = 82
    pages = []
    cmds = []
    y = H - 65

    def start_new_page():
        nonlocal cmds, y
        if cmds:
            pages.append("\n".join(cmds))
        cmds = []
        # Page header bar
        cmds.append("0.043 0.125 0.231 rg 0 806 595 36 re f")
        cmds.append(f"BT /F2 10 Tf 1 1 1 rg {margin_x} 820 Td ({_pdf_escape(title[:68])}) Tj ET")
        cmds.append(f"BT /F1 8.5 Tf 0.50 0.55 0.65 rg {margin_x} 28 Td (Smart Education LMS -- Founder: Krishna Tiwari | Page {len(pages)+1}) Tj ET")
        y = H - 72

    # Cover / First Page Header
    cmds.append("0.043 0.125 0.231 rg 0 710 595 132 re f")
    cmds.append("0.831 0.659 0.220 rg 0 706 595 4 re f")
    for idx, line in enumerate(textwrap.wrap(title, width=42)[:2]):
        cmds.append(f"BT /F2 20 Tf 1 1 1 rg {margin_x} {790 - idx*26} Td ({_pdf_escape(line)}) Tj ET")
    cmds.append(f"BT /F1 11 Tf 0.78 0.86 0.98 rg {margin_x} 730 Td ({_pdf_escape(subtitle[:75])}) Tj ET")
    cmds.append(f"BT /F1 8.5 Tf 0.50 0.55 0.65 rg {margin_x} 28 Td (Smart Education LMS -- Founder: Krishna Tiwari | Page 1) Tj ET")
    y = 678

    for heading, body in sections:
        if y < 110:
            start_new_page()

        # Section Heading
        cmds.append(f"BT /F2 13 Tf 0.043 0.28 0.58 rg {margin_x} {y} Td ({_pdf_escape(heading[:70])}) Tj ET")
        y -= 6
        cmds.append(f"0.80 0.85 0.92 RG 0.8 w {margin_x} {y} m {W - margin_x} {y} l S")
        y -= 16

        # Clean markdown symbols lightly for readable PDF prose
        clean_body = re.sub(r'[#*`]', '', body or '')
        for para in clean_body.splitlines():
            para = para.strip()
            if not para:
                y -= 8
                if y < 65:
                    start_new_page()
                continue
            for line in textwrap.wrap(para, width=max_chars):
                if y < 60:
                    start_new_page()
                cmds.append(f"BT /F1 10 Tf 0.15 0.18 0.24 rg {margin_x} {y} Td ({_pdf_escape(line)}) Tj ET")
                y -= 14
        y -= 10

    if cmds:
        pages.append("\n".join(cmds))

    return _build_pdf_document(pages, page_width=W, page_height=H)
