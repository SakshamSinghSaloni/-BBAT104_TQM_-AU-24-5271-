"""
Lightweight, zero-dependency pure-Python PDF 1.4 tabular report generator
for Official CBT Exam Grade Sheet exports (FR-CTRL-02).
"""

from __future__ import annotations

from typing import List, Optional, Sequence


def _pdf_escape(value: str) -> str:
    """Escape special characters inside PDF text string literals."""
    cleaned = "".join(ch if 32 <= ord(ch) <= 126 else "?" for ch in str(value or ""))
    return cleaned.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def paginate_report_blocks(
    intro_blocks: Sequence[Sequence[str]],
    list_blocks: Sequence[Sequence[str]],
    *,
    continuation_header: Sequence[str] = (),
    lines_per_page: int = 44,
) -> List[List[str]]:
    """
    Pack logical report blocks onto fixed-height pages without splitting any block.

    Used by multi-section reports so individual student/topic records never break
    across page boundaries, and repeating column headers are injected cleanly on
    continuation pages of `list_blocks`.
    """
    pages: List[List[str]] = []
    current: List[str] = []

    def _flush() -> None:
        nonlocal current
        if current:
            pages.append(current)
            current = []

    for block in intro_blocks:
        blk = list(block)
        if not blk:
            continue
        if current and len(current) + len(blk) > lines_per_page:
            _flush()
        current.extend(blk)

    cont_hdr = list(continuation_header)
    for idx, block in enumerate(list_blocks):
        blk = list(block)
        if not blk:
            continue
        # On overflow to a new page, reserve space for the repeated column header
        if current and len(current) + len(blk) > lines_per_page:
            _flush()
            if idx > 0 and cont_hdr:
                current.extend(cont_hdr)
        current.extend(blk)

    _flush()
    return pages or [[]]


def generate_gradesheet_pdf(
    *,
    title: str,
    subtitle: str,
    lines: List[str],
    pages_override: Optional[List[List[str]]] = None,
) -> bytes:
    """
    Generate a clean, multi-page standard Type1 Courier PDF document suitable for
    Exam Controller archival and printouts without external binary dependencies.
    """
    if pages_override is not None:
        pages: List[List[str]] = [list(p) for p in pages_override if p] or [[title, subtitle]]
    else:
        lines_per_page = 42
        all_lines = [title, subtitle, "-" * 86] + lines
        pages = [
            all_lines[i : i + lines_per_page]
            for i in range(0, max(1, len(all_lines)), lines_per_page)
        ]

    objects: List[bytes] = []
    # Obj 1: Catalog, Obj 2: Pages, Obj 3: Font (Helvetica / Courier)
    # Page & Content object numbers start at 4
    page_obj_ids: List[int] = []
    next_id = 4
    page_content_pairs: List[tuple[int, int, bytes]] = []

    for p_idx, page_lines in enumerate(pages, start=1):
        content_cmds = ["BT", "/F1 9 Tf", "40 755 Td", "14 TL"]
        for l_idx, txt in enumerate(page_lines):
            escaped = _pdf_escape(txt[:96])
            if l_idx == 0 and p_idx == 1:
                content_cmds.append(f"/F1 11 Tf ({escaped}) Tj /F1 9 Tf")
            else:
                content_cmds.append("T*")
                content_cmds.append(f"({escaped}) Tj")
        content_cmds.append("T*")
        content_cmds.append(f"(Page {p_idx} of {len(pages)}) Tj")
        content_cmds.append("ET")
        stream_bytes = "\n".join(content_cmds).encode("latin-1", errors="replace")

        page_id = next_id
        content_id = next_id + 1
        next_id += 2
        page_obj_ids.append(page_id)
        page_content_pairs.append((page_id, content_id, stream_bytes))

    objects.append(b"1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n")
    kids_str = " ".join(f"{pid} 0 R" for pid in page_obj_ids)
    objects.append(f"2 0 obj\n<< /Type /Pages /Kids [{kids_str}] /Count {len(page_obj_ids)} >>\nendobj\n".encode("ascii"))
    objects.append(b"3 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Courier >>\nendobj\n")

    for page_id, content_id, stream_bytes in page_content_pairs:
        page_obj = (
            f"{page_id} 0 obj\n"
            f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
            f"/Resources << /Font << /F1 3 0 R >> >> /Contents {content_id} 0 R >>\n"
            f"endobj\n"
        ).encode("ascii")
        content_obj = (
            f"{content_id} 0 obj\n<< /Length {len(stream_bytes)} >>\nstream\n".encode("ascii")
            + stream_bytes
            + b"\nendstream\nendobj\n"
        )
        objects.append(page_obj)
        objects.append(content_obj)

    buf = bytearray(b"%PDF-1.4\n")
    offsets: List[int] = [0]
    for obj in objects:
        offsets.append(len(buf))
        buf.extend(obj)

    xref_pos = len(buf)
    buf.extend(f"xref\n0 {len(offsets)}\n".encode("ascii"))
    buf.extend(b"0000000000 65535 f \n")
    for off in offsets[1:]:
        buf.extend(f"{off:010d} 00000 n \n".encode("ascii"))

    buf.extend(
        f"trailer\n<< /Size {len(offsets)} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n".encode(
            "ascii"
        )
    )
    return bytes(buf)
