"""Pure-Python multi-page PDF 1.4 generator with standard Helvetica fonts.

Produces standards-compliant PDF documents extractable cleanly by `pypdf` and
viewable in any PDF reader without requiring external native libraries.
"""

from __future__ import annotations

import textwrap
from typing import Iterable


def _pdf_escape(text: str) -> str:
    """Escape characters reserved by PDF literal strings and normalize ASCII."""
    safe = (
        text.replace("\u2013", "-")
        .replace("\u2014", "-")
        .replace("\u2018", "'")
        .replace("\u2019", "'")
        .replace("\u201c", '"')
        .replace("\u201d", '"')
        .replace("\u2022", "*")
        .replace("\u20b9", "INR ")
    )
    ascii_only = safe.encode("latin-1", "replace").decode("latin-1")
    return ascii_only.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def build_pdf_bytes(
    *,
    title: str,
    subtitle: str,
    sections: Iterable[tuple[str, list[str]]],
    watermark: str = "DEMO DATA - FICTIONAL COMPANY (NEXORA TECHNOLOGIES PVT. LTD.)",
) -> bytes:
    """Render a crisp, paginated PDF 1.4 byte payload from structured sections."""
    page_w, page_h = 612, 792  # US Letter
    margin_x = 50
    top_y = 735
    bottom_y = 54
    wrap_width = 88

    # Flatten logical drawing commands: (font_key, size, text, space_after)
    lines: list[tuple[str, int, str, int]] = [
        ("F2", 16, title, 8),
        ("F1", 10, subtitle, 10),
        ("F2", 8, f"[{watermark}]", 14),
    ]
    for heading, paragraphs in sections:
        lines.append(("F2", 12, heading, 5))
        for para in paragraphs:
            if para.startswith("- "):
                wrapped = textwrap.wrap(para[2:], width=wrap_width - 3)
                for idx, chunk in enumerate(wrapped):
                    prefix = "- " if idx == 0 else "  "
                    lines.append(("F1", 9, f"{prefix}{chunk}", 3))
            elif para.startswith("|"):
                lines.append(("F3", 8, para[:98], 2))
            else:
                for chunk in textwrap.wrap(para, width=wrap_width):
                    lines.append(("F1", 10, chunk, 3))
                lines.append(("F1", 6, "", 4))
        lines.append(("F1", 8, "", 6))

    # Paginate commands
    pages_ops: list[list[str]] = []
    current_ops: list[str] = []
    y = top_y

    def flush_page() -> None:
        nonlocal current_ops, y
        if current_ops:
            pages_ops.append(current_ops)
        current_ops = []
        y = top_y

    for font, size, text, space_after in lines:
        step = size + space_after
        if y - step < bottom_y:
            flush_page()
        if text:
            escaped = _pdf_escape(text)
            current_ops.append(
                f"BT /{font} {size} Tf 1 0 0 1 {margin_x} {y} Tm ({escaped}) Tj ET"
            )
        y -= step
    flush_page()

    if not pages_ops:
        pages_ops.append(["BT /F1 10 Tf 1 0 0 1 50 720 Tm (Empty Document) Tj ET"])

    total_pages = len(pages_ops)
    for page_idx, ops in enumerate(pages_ops, start=1):
        footer = _pdf_escape(
            f"Nexora Technologies Pvt. Ltd. (DEMO DATA)  |  {title}  |  Page {page_idx} of {total_pages}"
        )
        ops.append(f"BT /F1 8 Tf 1 0 0 1 {margin_x} 30 Tm ({footer}) Tj ET")

    # Assemble PDF objects
    # 1: Catalog, 2: Pages, 3: F1 Helvetica, 4: F2 Helvetica-Bold, 5: F3 Courier
    objects: list[bytes] = []
    page_obj_ids: list[int] = []

    objects.append(b"")  # placeholder 1 Catalog
    objects.append(b"")  # placeholder 2 Pages
    objects.append(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>")
    objects.append(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold >>")
    objects.append(b"<< /Type /Font /Subtype /Type1 /BaseFont /Courier >>")

    for ops in pages_ops:
        stream_data = ("\n".join(ops) + "\n").encode("latin-1")
        content_obj_id = len(objects) + 1
        objects.append(
            f"<< /Length {len(stream_data)} >>\nstream\n".encode("latin-1")
            + stream_data
            + b"endstream"
        )
        page_obj_id = len(objects) + 1
        page_obj_ids.append(page_obj_id)
        objects.append(
            (
                f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {page_w} {page_h}] "
                f"/Resources << /Font << /F1 3 0 R /F2 4 0 R /F3 5 0 R >> >> "
                f"/Contents {content_obj_id} 0 R >>"
            ).encode("latin-1")
        )

    kids = " ".join(f"{pid} 0 R" for pid in page_obj_ids)
    objects[0] = b"<< /Type /Catalog /Pages 2 0 R >>"
    objects[1] = f"<< /Type /Pages /Kids [{kids}] /Count {len(page_obj_ids)} >>".encode("latin-1")

    out = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    offsets: list[int] = [0]
    for idx, obj_body in enumerate(objects, start=1):
        offsets.append(len(out))
        out.extend(f"{idx} 0 obj\n".encode("latin-1"))
        out.extend(obj_body)
        out.extend(b"\nendobj\n")

    xref_offset = len(out)
    out.extend(f"xref\n0 {len(objects) + 1}\n".encode("latin-1"))
    out.extend(b"0000000000 65535 f \n")
    for off in offsets[1:]:
        out.extend(f"{off:010d} 00000 n \n".encode("latin-1"))

    out.extend(
        (
            f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\n"
            f"startxref\n{xref_offset}\n%%EOF\n"
        ).encode("latin-1")
    )
    return bytes(out)
