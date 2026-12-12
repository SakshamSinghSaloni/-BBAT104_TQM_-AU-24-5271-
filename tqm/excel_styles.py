"""
Shared OpenPyXL styling and layout helpers for BBAT104 TQM Excel workbooks.
Ensures consistent Deep Purple/Cyan typography, borders, wrapping, and print readiness.
"""

from __future__ import annotations

import math
from typing import Sequence

from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.worksheet import Worksheet

# Brand & Semantic Color Palette (QuizzUp EdTech)
COLOR_HEADER = "3B0764"       # Deep Royal Purple
COLOR_SUBHEADER = "5B21B6"    # Accent Purple
COLOR_SECTION = "EDE9FE"      # Soft Lavender Tint
COLOR_ZEBRA = "F8FAFC"        # Crisp Slate Tint
COLOR_WHITE = "FFFFFF"
COLOR_BORDER = "CBD5E1"
COLOR_DARK_TEXT = "0F172A"
COLOR_MUTED_TEXT = "475569"

COLOR_GREEN_BG = "DCFCE7"
COLOR_GREEN_FG = "166534"
COLOR_AMBER_BG = "FEF3C7"
COLOR_AMBER_FG = "92400E"
COLOR_RED_BG = "FEE2E2"
COLOR_RED_FG = "991B1B"
COLOR_CYAN_BG = "CFFAFE"
COLOR_CYAN_FG = "155E75"

THIN_SIDE = Side(border_style="thin", color=COLOR_BORDER)
CELL_BORDER = Border(left=THIN_SIDE, right=THIN_SIDE, top=THIN_SIDE, bottom=THIN_SIDE)
MED_BOTTOM = Side(border_style="medium", color=COLOR_SUBHEADER)
HEADER_BORDER = Border(left=THIN_SIDE, right=THIN_SIDE, top=THIN_SIDE, bottom=MED_BOTTOM)


def apply_title_banner(
    ws: Worksheet, max_col: int, title: str, subtitle: str
) -> None:
    """Create a 2-row merged banner across the top of a worksheet."""
    end_col_letter = get_column_letter(max_col)
    ws.merge_cells(f"A1:{end_col_letter}1")
    ws.merge_cells(f"A2:{end_col_letter}2")

    c1 = ws["A1"]
    c1.value = title
    c1.font = Font(name="Calibri", size=14, bold=True, color=COLOR_WHITE)
    c1.fill = PatternFill("solid", fgColor=COLOR_HEADER)
    c1.alignment = Alignment(horizontal="left", vertical="center", indent=1)
    ws.row_dimensions[1].height = 28

    c2 = ws["A2"]
    c2.value = subtitle
    c2.font = Font(name="Calibri", size=10, italic=True, color=COLOR_DARK_TEXT)
    c2.fill = PatternFill("solid", fgColor=COLOR_SECTION)
    c2.alignment = Alignment(horizontal="left", vertical="center", indent=1)
    ws.row_dimensions[2].height = 20
    ws.row_dimensions[3].height = 8


def style_header_row(
    ws: Worksheet,
    row_idx: int,
    headers: Sequence[str],
    col_widths: Sequence[float],
    fill_hex: str = COLOR_SUBHEADER,
) -> None:
    """Populate and style a table header row and set column widths."""
    ws.row_dimensions[row_idx].height = 28
    for idx, (text, width) in enumerate(zip(headers, col_widths), start=1):
        cell = ws.cell(row=row_idx, column=idx, value=text)
        cell.font = Font(name="Calibri", size=10, bold=True, color=COLOR_WHITE)
        cell.fill = PatternFill("solid", fgColor=fill_hex)
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = HEADER_BORDER
        ws.column_dimensions[get_column_letter(idx)].width = width


def style_data_cell(
    cell,
    *,
    bold: bool = False,
    center: bool = False,
    bg_hex: str | None = None,
    fg_hex: str = COLOR_DARK_TEXT,
    num_format: str | None = None,
) -> None:
    """Apply standard typography, border, wrapping, and optional status colors."""
    cell.font = Font(name="Calibri", size=9.5, bold=bold, color=fg_hex)
    if bg_hex:
        cell.fill = PatternFill("solid", fgColor=bg_hex)
    cell.alignment = Alignment(
        horizontal="center" if center else "left",
        vertical="top" if not center else "center",
        wrap_text=True,
    )
    cell.border = CELL_BORDER
    if num_format:
        cell.number_format = num_format


def auto_adjust_row_heights(
    ws: Worksheet,
    start_row: int,
    end_row: int,
    col_widths: Sequence[float],
    *,
    min_height: float = 22.0,
    line_height: float = 13.5,
) -> None:
    """Estimate wrapped line counts per row and size row height cleanly."""
    for r in range(start_row, end_row + 1):
        max_lines = 1
        for c_idx, width in enumerate(col_widths, start=1):
            val = ws.cell(row=r, column=c_idx).value
            if val is None or (isinstance(val, str) and val.startswith("=")):
                continue
            text = str(val)
            eff_width = max(8.0, width - 3.0)
            lines = 0
            for para in text.splitlines() or [""]:
                lines += max(1, math.ceil(len(para) / eff_width))
            if lines > max_lines:
                max_lines = lines
        ws.row_dimensions[r].height = max(min_height, max_lines * line_height + 6.0)


def configure_sheet_view(
    ws: Worksheet, *, freeze_cell: str = "A5", landscape: bool = True
) -> None:
    """Configure frozen header panes, gridlines, and page fit-to-width."""
    ws.views.sheetView[0].showGridLines = True
    if freeze_cell:
        ws.freeze_panes = freeze_cell
    ws.page_setup.orientation = ws.ORIENTATION_LANDSCAPE if landscape else ws.ORIENTATION_PORTRAIT
    ws.page_setup.paperSize = ws.PAPERSIZE_A4
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 0
