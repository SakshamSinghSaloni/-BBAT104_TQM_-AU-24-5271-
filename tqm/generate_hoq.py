"""
Generates the House of Quality (HOQ / QFD) Excel Workbook (with live SUMPRODUCT & RANK formulas)
and a high-resolution 300 DPI publication-grade House of Quality visual diagram.

Outputs:
  tqm/BBAT104_House_of_Quality_HOQ_[AU-24-5271].xlsx
  tqm/hoq_diagram.png
"""

from __future__ import annotations

from pathlib import Path
import matplotlib.pyplot as plt
import matplotlib.patches as patches
import numpy as np
from openpyxl import Workbook
from openpyxl.chart import BarChart, Reference
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from tqm.excel_styles import (
    CELL_BORDER,
    COLOR_AMBER_BG,
    COLOR_AMBER_FG,
    COLOR_CYAN_BG,
    COLOR_CYAN_FG,
    COLOR_GREEN_BG,
    COLOR_GREEN_FG,
    COLOR_HEADER,
    COLOR_RED_BG,
    COLOR_RED_FG,
    COLOR_SECTION,
    COLOR_SUBHEADER,
    COLOR_WHITE,
    COLOR_ZEBRA,
    apply_title_banner,
    auto_adjust_row_heights,
    configure_sheet_view,
    style_data_cell,
    style_header_row,
)

OUT_DIR = Path(__file__).resolve().parent
XLSX_FILE = OUT_DIR / "BBAT104_House_of_Quality_HOQ_[AU-24-5271].xlsx"
PNG_FILE = OUT_DIR / "hoq_diagram.png"

# Customer Requirements ("WHATs") derived from VoS-01..VoS-33
WHATS = [
    # (ID, Requirement, Importance 1-5, Legacy v1.0, Uncontrolled Form, QuizzUp v3.0)
    ("CR-01", "Zero duplicate quizzes & questions across tenants", 5, 2, 1, 5),
    ("CR-02", "Zero duplicate enrollments & exam submissions", 5, 2, 1, 5),
    ("CR-03", "Mistake-proof confirmations & sticky error recovery", 4, 2, 1, 5),
    ("CR-04", "Fair normalized grading & skipped-item tolerance", 4, 3, 2, 5),
    ("CR-05", "Hidden answer keys & anti-copy option shuffling", 5, 3, 1, 5),
    ("CR-06", "Strict tenant isolation & logout cache protection", 5, 1, 1, 5),
    ("CR-07", "Engaging Learning Mode streaks without score abuse", 4, 1, 1, 5),
    ("CR-08", "Tamper-proof CBT timer, 5-state palette & resume", 5, 1, 1, 5),
    ("CR-09", "Live browser proctoring & delayed CBT publish", 4, 1, 1, 5),
    ("CR-10", "Cross-DB portability & zero-install browser access", 4, 1, 3, 5),
]

# Engineering / Technical Characteristics ("HOWs")
HOWS = [
    ("EC-01", "DB UNIQUE & func.lower() Constraints", "▲", "0 duplicate rows; PG/SQLite parity"),
    ("EC-02", "Pydantic Whitespace & Bounds Validation", "▲", "100% ingress normalized (422)"),
    ("EC-03", "Search-Before-Add HTTP 409 Guards", "▲", "100% pre-insert collision block"),
    ("EC-04", "Poka-Yoke Modals & Submit Locks", "▲", "100% destructive/submit confirmation"),
    ("EC-05", "Answer Stripping & Seeded Shuffling", "▲", "0 key leaks; deterministic order"),
    ("EC-06", "Normalized Skip-Tolerant Grading", "◎", "strip().casefold() (<100ms)"),
    ("EC-07", "Tenant Scoping, CSP3 & no-store Headers", "▲", "0 cross-tenant / bfcache leaks"),
    ("EC-08", "Server UTC Timer & cbt_responses Upsert", "▲", "0 lost answers across reloads"),
    ("EC-09", "Proctor Telemetry & AuditLog Trail", "▲", "100% audited CBT interventions"),
    ("EC-10", "Automated Regression & Alembic CI Gate", "▲", "152/152 pytest + 13 PG migrations"),
]

# Relationship Matrix (10 WHATs x 10 HOWs): 9 = Strong, 3 = Moderate, 1 = Weak, 0 = None
REL_MATRIX = [
    # EC1 EC2 EC3 EC4 EC5 EC6 EC7 EC8 EC9 EC10
    [  9,  9,  9,  1,  0,  0,  9,  0,  0,  3],  # CR-01 Zero dup quizzes & questions
    [  9,  3,  9,  9,  0,  0,  0,  3,  0,  3],  # CR-02 Zero dup joins & submissions
    [  0,  3,  3,  9,  0,  0,  1,  1,  0,  3],  # CR-03 Poka-Yoke modals & sticky forms
    [  0,  1,  0,  1,  0,  9,  0,  0,  0,  3],  # CR-04 Fair normalized grading & skips
    [  0,  0,  0,  0,  9,  0,  3,  1,  3,  3],  # CR-05 Hidden keys & option shuffling
    [  3,  1,  3,  0,  3,  0,  9,  0,  3,  3],  # CR-06 Tenant isolation & no-store logout
    [  3,  0,  1,  3,  3,  3,  0,  0,  0,  3],  # CR-07 Learning Mode streaks & 2nd chance
    [  3,  1,  1,  3,  3,  3,  1,  9,  3,  3],  # CR-08 CBT UTC timer, 5-state & resume
    [  1,  0,  0,  3,  1,  1,  3,  3,  9,  3],  # CR-09 Live proctoring & delayed publish
    [  9,  1,  1,  1,  0,  0,  3,  3,  1,  9],  # CR-10 PG/SQLite parity & web delivery
]

# Roof Correlations between HOWs (upper triangle pairs (i, j) with symbol: "++", "+", "-")
ROOF_CORRS = {
    (0, 1): "++",  # DB constraints + Pydantic whitespace canonicalization eliminate bypasses
    (0, 2): "++",  # DB constraints + Search-Before-Add HTTP 409 enforce Tier 1 & Tier 3
    (1, 2): "++",  # Normalized input feeds exact Search-Before-Add matching
    (2, 3): "+",   # Early 409 conflicts reinforce Poka-Yoke modal feedback
    (0, 6): "+",   # Tenant scoping works with composite (institution_id, lower(title))
    (0, 7): "++",  # cbt_responses upsert relies on UNIQUE(participant_id, question_id)
    (0, 9): "++",  # Cross-DB functional lower() verified directly by PG Alembic CI checks
    (4, 7): "+",   # Shuffling stays deterministic across CBT disconnects/resumes
    (6, 8): "+",   # Tenant isolation scopes Proctor console access & AuditLog
    (7, 8): "-",   # Frequent autosave & telemetry pings increase server requests (mitigated via debouncing & 429 limits)
    (3, 7): "+",   # Pre-submit modal summary uses live 5-state palette buffer counts
    (4, 8): "+",   # Delayed official publish guards answer keys until proctor/controller audit
    (5, 7): "+",   # Negative marking & 5-state rules consume finalized cbt_responses states
}


def build_hoq_workbook(out_path: Path = XLSX_FILE) -> Path:
    wb = Workbook()
    ws = wb.active
    ws.title = "House_of_Quality"

    n_whats = len(WHATS)
    n_hows = len(HOWS)

    # Columns layout:
    # A: ID, B: Customer Requirement (WHAT), C: Importance (1-5)
    # D..M (cols 4..13): EC-01..EC-10
    # N, O, P (cols 14..16): Benchmarks (Uncontrolled, Legacy v1.0, QuizzUp v3.0)
    total_cols = 3 + n_hows + 3
    apply_title_banner(
        ws,
        total_cols,
        "BBAT104 TQM — House of Quality (QFD) Matrix for QuizzUp v3.0 (Q06: Reduce Duplicate Entries)",
        "Maps Customer Requirements (WHATs) against Engineering Characteristics (HOWs) with Roof Correlations, Benchmarking & Live SUMPRODUCT Priorities",
    )

    # Direction of Improvement row (Row 4) & Headers (Row 5) & Targets (Row 6)
    ws.merge_cells("A4:C4")
    ws["A4"] = "Direction of Improvement (HOWs)"
    ws["A4"].font = Font(name="Calibri", size=9.5, bold=True, color=COLOR_HEADER)
    ws["A4"].fill = PatternFill("solid", fgColor=COLOR_SECTION)
    ws["A4"].alignment = Alignment(horizontal="right", vertical="center")

    for j, (_ec_id, _ec_name, direction, _target) in enumerate(HOWS, start=4):
        c = ws.cell(row=4, column=j, value=direction)
        style_data_cell(c, bold=True, center=True, bg_hex=COLOR_CYAN_BG, fg_hex=COLOR_CYAN_FG)
    ws.merge_cells("N4:P4")
    ws["N4"] = "Competitive Benchmark (1–5)"
    ws["N4"].font = Font(name="Calibri", size=9.5, bold=True, color=COLOR_WHITE)
    ws["N4"].fill = PatternFill("solid", fgColor=COLOR_HEADER)
    ws["N4"].alignment = Alignment(horizontal="center", vertical="center")
    ws.row_dimensions[4].height = 20

    headers = (
        ["Req ID", "Customer Requirement (WHATs)", "Weight\n(1–5)"]
        + [f"{ec_id}\n{ec_name}" for ec_id, ec_name, _, _ in HOWS]
        + ["Uncontrolled\nForm", "Legacy\nv1.0", "QuizzUp\nv3.0"]
    )
    widths = [9, 36, 9] + [13] * n_hows + [12, 10, 10]
    style_header_row(ws, 5, headers, widths, fill_hex=COLOR_SUBHEADER)
    ws.row_dimensions[5].height = 42

    # Relationship Matrix rows start at row 6 -> 15
    rel_start_row = 6
    for i, (cr_id, cr_text, imp, v1_score, unctrl_score, v3_score) in enumerate(WHATS):
        r = rel_start_row + i
        bg = COLOR_WHITE if r % 2 == 0 else COLOR_ZEBRA
        style_data_cell(ws.cell(row=r, column=1, value=cr_id), bold=True, center=True, bg_hex=bg)
        style_data_cell(ws.cell(row=r, column=2, value=cr_text), bold=True, bg_hex=bg)
        style_data_cell(ws.cell(row=r, column=3, value=imp), bold=True, center=True, bg_hex=COLOR_SECTION, num_format="0")

        for j, weight in enumerate(REL_MATRIX[i]):
            c = ws.cell(row=r, column=4 + j, value=weight if weight > 0 else "")
            if weight == 9:
                style_data_cell(c, bold=True, center=True, bg_hex=COLOR_GREEN_BG, fg_hex=COLOR_GREEN_FG, num_format="0")
            elif weight == 3:
                style_data_cell(c, bold=True, center=True, bg_hex=COLOR_CYAN_BG, fg_hex=COLOR_CYAN_FG, num_format="0")
            elif weight == 1:
                style_data_cell(c, center=True, bg_hex=COLOR_AMBER_BG, fg_hex=COLOR_AMBER_FG, num_format="0")
            else:
                style_data_cell(c, center=True, bg_hex=bg)

        style_data_cell(ws.cell(row=r, column=14, value=unctrl_score), center=True, bg_hex=COLOR_RED_BG, fg_hex=COLOR_RED_FG, num_format="0")
        style_data_cell(ws.cell(row=r, column=15, value=v1_score), center=True, bg_hex=COLOR_AMBER_BG, fg_hex=COLOR_AMBER_FG, num_format="0")
        style_data_cell(ws.cell(row=r, column=16, value=v3_score), bold=True, center=True, bg_hex=COLOR_GREEN_BG, fg_hex=COLOR_GREEN_FG, num_format="0")

    rel_end_row = rel_start_row + n_whats - 1  # 15

    # Basement rows: Targets, Absolute Importance (SUMPRODUCT), Relative %, Rank
    target_row = rel_end_row + 1
    abs_row = rel_end_row + 2
    pct_row = rel_end_row + 3
    rank_row = rel_end_row + 4

    for r, label in [
        (target_row, "Engineering Target Specification"),
        (abs_row, "Absolute Technical Importance (SUMPRODUCT)"),
        (pct_row, "Relative Weight (%)"),
        (rank_row, "Engineering Priority Rank"),
    ]:
        ws.merge_cells(f"A{r}:C{r}")
        lbl_cell = ws.cell(row=r, column=1, value=label)
        lbl_cell.font = Font(name="Calibri", size=9.5, bold=True, color=COLOR_WHITE if r == abs_row else "0F172A")
        lbl_cell.fill = PatternFill("solid", fgColor=COLOR_HEADER if r == abs_row else COLOR_SECTION)
        lbl_cell.alignment = Alignment(horizontal="right", vertical="center")
        for c_i in range(1, 4):
            ws.cell(row=r, column=c_i).border = CELL_BORDER

    first_how_col_ltr = get_column_letter(4)
    last_how_col_ltr = get_column_letter(3 + n_hows)

    for j, (_ec_id, _ec_name, _dir, target_spec) in enumerate(HOWS):
        col_idx = 4 + j
        col_ltr = get_column_letter(col_idx)
        style_data_cell(ws.cell(row=target_row, column=col_idx, value=target_spec), center=True, bg_hex=COLOR_ZEBRA)

        c_abs = ws.cell(
            row=abs_row,
            column=col_idx,
            value=f"=SUMPRODUCT($C${rel_start_row}:$C${rel_end_row},{col_ltr}${rel_start_row}:{col_ltr}${rel_end_row})",
        )
        style_data_cell(c_abs, bold=True, center=True, bg_hex=COLOR_HEADER, fg_hex=COLOR_WHITE, num_format="#,##0")

        c_pct = ws.cell(
            row=pct_row,
            column=col_idx,
            value=f"={col_ltr}{abs_row}/SUM(${first_how_col_ltr}${abs_row}:${last_how_col_ltr}${abs_row})",
        )
        style_data_cell(c_pct, bold=True, center=True, bg_hex=COLOR_CYAN_BG, fg_hex=COLOR_CYAN_FG, num_format="0.0%")

        c_rank = ws.cell(
            row=rank_row,
            column=col_idx,
            value=f"=RANK({col_ltr}{abs_row},${first_how_col_ltr}${abs_row}:${last_how_col_ltr}${abs_row},0)",
        )
        style_data_cell(c_rank, bold=True, center=True, bg_hex=COLOR_GREEN_BG, fg_hex=COLOR_GREEN_FG, num_format="0")

    # Fill total check cell on benchmark columns
    ws.cell(row=abs_row, column=14, value=f"=AVERAGE(N{rel_start_row}:N{rel_end_row})").number_format = "0.0"
    ws.cell(row=abs_row, column=15, value=f"=AVERAGE(O{rel_start_row}:O{rel_end_row})").number_format = "0.0"
    ws.cell(row=abs_row, column=16, value=f"=AVERAGE(P{rel_start_row}:P{rel_end_row})").number_format = "0.0"
    for c_idx in (14, 15, 16):
        style_data_cell(ws.cell(row=abs_row, column=c_idx), bold=True, center=True, bg_hex=COLOR_SECTION, num_format="0.0")

    auto_adjust_row_heights(ws, rel_start_row, rank_row, widths, min_height=22)
    ws.row_dimensions[target_row].height = 36
    configure_sheet_view(ws, freeze_cell="D6", landscape=True)

    # Relationship legend row at bottom of House_of_Quality matrix (native BarChart lives on Sheet 2)
    ws.row_dimensions[rank_row + 1].height = 12
    ws.cell(row=rank_row + 2, column=1, value="Relationship Legend: 9 = Strong (●) | 3 = Moderate (◎) | 1 = Weak (▽) | Blank = No Correlation").font = Font(name="Calibri", size=9.5, italic=True, color="475569")

    # Sheet 2: Technical Roof Matrix & Priority Ranking Table
    ws_roof = wb.create_sheet("Roof_&_Priority_Analysis")
    roof_headers = ["Engineering Characteristic"] + [ec[0] for ec in HOWS] + ["Abs Weight", "Rel %", "Rank"]
    roof_widths = [34] + [8] * n_hows + [12, 10, 8]
    apply_title_banner(
        ws_roof,
        len(roof_headers),
        "BBAT104 TQM — HOQ Roof Correlation Matrix & Priority Ranking",
        "Technical Synergies (++, +) & Trade-offs (-) between Engineering Characteristics, paired with live Priority Ranks",
    )
    style_header_row(ws_roof, 4, roof_headers, roof_widths)

    for i, (ec_id, ec_name, _dir, _tgt) in enumerate(HOWS):
        r = 5 + i
        bg = COLOR_WHITE if r % 2 == 0 else COLOR_ZEBRA
        style_data_cell(ws_roof.cell(row=r, column=1, value=f"{ec_id}: {ec_name}"), bold=True, bg_hex=bg)
        for j in range(n_hows):
            c = ws_roof.cell(row=r, column=2 + j)
            if i == j:
                style_data_cell(c, bold=True, center=True, bg_hex=COLOR_SECTION)
                c.value = "—"
            else:
                pair = (min(i, j), max(i, j))
                sym = ROOF_CORRS.get(pair, "")
                c.value = sym
                if sym == "++":
                    style_data_cell(c, bold=True, center=True, bg_hex=COLOR_GREEN_BG, fg_hex=COLOR_GREEN_FG)
                elif sym == "+":
                    style_data_cell(c, bold=True, center=True, bg_hex=COLOR_CYAN_BG, fg_hex=COLOR_CYAN_FG)
                elif sym == "-":
                    style_data_cell(c, bold=True, center=True, bg_hex=COLOR_RED_BG, fg_hex=COLOR_RED_FG)
                else:
                    style_data_cell(c, center=True, bg_hex=bg)

        hoq_col = get_column_letter(4 + i)
        c_abs = ws_roof.cell(row=r, column=2 + n_hows, value=f"=House_of_Quality!{hoq_col}{abs_row}")
        c_pct = ws_roof.cell(row=r, column=3 + n_hows, value=f"=House_of_Quality!{hoq_col}{pct_row}")
        c_rnk = ws_roof.cell(row=r, column=4 + n_hows, value=f"=House_of_Quality!{hoq_col}{rank_row}")
        style_data_cell(c_abs, bold=True, center=True, bg_hex=bg, num_format="#,##0")
        style_data_cell(c_pct, bold=True, center=True, bg_hex=COLOR_CYAN_BG, fg_hex=COLOR_CYAN_FG, num_format="0.0%")
        style_data_cell(c_rnk, bold=True, center=True, bg_hex=COLOR_GREEN_BG, fg_hex=COLOR_GREEN_FG, num_format="0")

    end_roof_row = 4 + n_hows
    auto_adjust_row_heights(ws_roof, 5, end_roof_row, roof_widths, min_height=22)
    configure_sheet_view(ws_roof, freeze_cell="B5", landscape=True)

    # Bar chart on Roof_&_Priority_Analysis referencing clean vertical Priority columns
    bar = BarChart()
    bar.type = "col"
    bar.style = 10
    bar.title = "Technical Priority Scores Across Engineering Characteristics (EC-01 to EC-10)"
    bar.y_axis.title = "Absolute Technical Weight"
    bar.x_axis.title = "Engineering Characteristic"
    d_ref = Reference(ws_roof, min_col=2 + n_hows, min_row=4, max_row=end_roof_row)
    c_ref = Reference(ws_roof, min_col=1, min_row=5, max_row=end_roof_row)
    bar.add_data(d_ref, titles_from_data=True)
    bar.set_categories(c_ref)
    bar.width = 20
    bar.height = 11
    ws_roof.add_chart(bar, f"A{end_roof_row + 2}")

    wb.save(out_path)
    print(f"House of Quality workbook saved: {out_path}")
    return out_path


def generate_hoq_diagram(out_path: Path = PNG_FILE) -> Path:
    """Render a 300 DPI publication-grade House of Quality (QFD) visual diagram."""
    import textwrap

    plt.rcParams["font.sans-serif"] = "DejaVu Sans"
    fig, ax = plt.subplots(figsize=(17.5, 12.6), dpi=300)
    ax.set_xlim(-6.8, 15.2)
    ax.set_ylim(-3.6, 18.6)
    ax.axis("off")

    n_w = len(WHATS)
    n_h = len(HOWS)
    imp_arr = np.array([w[2] for w in WHATS])
    mat = np.array(REL_MATRIX)
    abs_weights = imp_arr @ mat
    rel_pcts = (abs_weights / abs_weights.sum()) * 100.0
    ranks = np.argsort(-abs_weights)
    rank_map = {idx: r + 1 for r, idx in enumerate(ranks)}

    # Geometry constants
    x0 = 0.0
    cell_w = 1.0
    y_top = 10.0
    row_h = 0.85
    y_bot = y_top - n_w * row_h  # 1.5
    ceil_h = 3.4
    roof_y0 = y_top + ceil_h  # 13.4

    # Title banner
    ax.text(
        4.2, 18.15,
        "House of Quality (QFD) — QuizzUp Online Quiz System (Q06: Reduce Duplicate Entries)",
        ha="center", va="center", fontsize=15, fontweight="bold", color="#0f172a",
    )

    # 1. ROOF TRIANGLE (Correlation Matrix above x=0..10, base y=13.4)
    roof_dx = cell_w / 2.0
    roof_dy = 0.42
    for i in range(n_h):
        for j in range(i + 1, n_h):
            cx = x0 + (i + j + 1) * roof_dx
            cy = roof_y0 + (j - i) * roof_dy
            diamond = patches.Polygon(
                [(cx, cy + roof_dy), (cx + roof_dx, cy), (cx, cy - roof_dy), (cx - roof_dx, cy)],
                closed=True,
                facecolor="#f8fafc",
                edgecolor="#cbd5e1",
                linewidth=0.8,
                zorder=2,
            )
            sym = ROOF_CORRS.get((i, j), "")
            if sym == "++":
                diamond.set_facecolor("#dcfce7")
                txt_col = "#166534"
            elif sym == "+":
                diamond.set_facecolor("#cffafe")
                txt_col = "#155e75"
            elif sym == "-":
                diamond.set_facecolor("#fee2e2")
                txt_col = "#991b1b"
            else:
                txt_col = "#64748b"
            ax.add_patch(diamond)
            if sym:
                ax.text(cx, cy, sym, ha="center", va="center", fontsize=7.5, fontweight="bold", color=txt_col, zorder=3)

    # Outer roof border
    apex_x = x0 + n_h * roof_dx
    apex_y = roof_y0 + n_h * roof_dy
    ax.plot([x0, apex_x, x0 + n_h * cell_w], [roof_y0, apex_y, roof_y0], color="#3b0764", linewidth=2.0, zorder=4)

    # 2. CEILING: HOWs Columns (y_top .. roof_y0 = 10.0 .. 13.4)
    band_h = 0.56
    for j, (ec_id, ec_name, direction, _tgt) in enumerate(HOWS):
        cx = x0 + j * cell_w
        # Lower vertical label compartment
        rect = patches.Rectangle((cx, y_top), cell_w, ceil_h - band_h, facecolor="#5b21b6", edgecolor="#ffffff", linewidth=1.0)
        # Top badge band right below the roof base for EC ID & optimization direction
        badge_rect = patches.Rectangle((cx, roof_y0 - band_h), cell_w, band_h, facecolor="#4c1d95", edgecolor="#ffffff", linewidth=1.0)
        ax.add_patch(rect)
        ax.add_patch(badge_rect)
        ax.text(
            cx + 0.5, roof_y0 - band_h / 2.0,
            f"{ec_id} ({direction})",
            ha="center", va="center", fontsize=7.4, fontweight="bold", color="#fde68a",
        )
        wrapped_lbl = textwrap.fill(ec_name, width=21)
        ax.text(
            cx + 0.5, y_top + (ceil_h - band_h) / 2.0,
            wrapped_lbl,
            ha="center", va="center", fontsize=6.7, color="#ffffff", rotation=90, linespacing=1.18,
        )

    # 3. LEFT WALL: Customer WHATs & Importance (x=-6.5 .. 0.0)
    hdr_what = patches.Rectangle((-6.5, y_top), 5.6, ceil_h, facecolor="#3b0764", edgecolor="#ffffff", linewidth=1.0)
    hdr_imp = patches.Rectangle((-0.9, y_top), 0.9, ceil_h, facecolor="#3b0764", edgecolor="#ffffff", linewidth=1.0)
    ax.add_patch(hdr_what)
    ax.add_patch(hdr_imp)
    ax.text(-3.7, y_top + ceil_h / 2.0, "Customer Requirements (WHATs)", ha="center", va="center", fontsize=10.5, fontweight="bold", color="#ffffff")
    ax.text(-0.45, y_top + ceil_h / 2.0, "Imp.\n(1–5)", ha="center", va="center", fontsize=8.8, fontweight="bold", color="#ffffff")

    for i, (cr_id, cr_text, imp, _v1, _unc, _v3) in enumerate(WHATS):
        ry = y_top - (i + 1) * row_h
        bg = "#ffffff" if i % 2 == 0 else "#f8fafc"
        r1 = patches.Rectangle((-6.5, ry), 5.6, row_h, facecolor=bg, edgecolor="#cbd5e1", linewidth=0.8)
        r2 = patches.Rectangle((-0.9, ry), 0.9, row_h, facecolor="#ede9fe", edgecolor="#cbd5e1", linewidth=0.8)
        ax.add_patch(r1)
        ax.add_patch(r2)
        ax.text(-6.35, ry + row_h / 2, f"{cr_id}: {cr_text}", ha="left", va="center", fontsize=8.0, fontweight="bold", color="#0f172a")
        ax.text(-0.45, ry + row_h / 2, str(imp), ha="center", va="center", fontsize=9.0, fontweight="bold", color="#3b0764")

    # 4. CENTER RELATIONSHIP MATRIX
    for i in range(n_w):
        ry = y_top - (i + 1) * row_h
        bg = "#ffffff" if i % 2 == 0 else "#f8fafc"
        for j in range(n_h):
            cx = x0 + j * cell_w
            w = REL_MATRIX[i][j]
            cell_rect = patches.Rectangle((cx, ry), cell_w, row_h, facecolor=bg, edgecolor="#cbd5e1", linewidth=0.8)
            if w == 9:
                cell_rect.set_facecolor("#dcfce7")
                sym, col = "● (9)", "#166534"
            elif w == 3:
                cell_rect.set_facecolor("#cffafe")
                sym, col = "◎ (3)", "#155e75"
            elif w == 1:
                cell_rect.set_facecolor("#fef3c7")
                sym, col = "▽ (1)", "#92400e"
            else:
                sym, col = "", "#94a3b8"
            ax.add_patch(cell_rect)
            if sym:
                ax.text(cx + 0.5, ry + row_h / 2, sym, ha="center", va="center", fontsize=7.6, fontweight="bold", color=col)

    # 5. RIGHT WALL: Competitive Benchmarking (x=10.2 .. 14.9)
    bx0 = 10.25
    bw = 4.65
    hdr_bench = patches.Rectangle((bx0, y_top), bw, ceil_h, facecolor="#3b0764", edgecolor="#ffffff", linewidth=1.0)
    ax.add_patch(hdr_bench)
    ax.text(bx0 + bw / 2, y_top + ceil_h * 0.62, "Competitive Assessment (1–5)", ha="center", va="center", fontsize=10.0, fontweight="bold", color="#ffffff")
    ax.text(bx0 + bw / 2, y_top + ceil_h * 0.34, "● QuizzUp v3.0   ■ Legacy v1.0   ▲ Uncontrolled", ha="center", va="center", fontsize=7.5, color="#fde68a")

    y_pts, q_pts, l_pts, u_pts = [], [], [], []
    for i, (_id, _txt, _imp, v1_s, unc_s, v3_s) in enumerate(WHATS):
        ry = y_top - (i + 1) * row_h
        bg = "#ffffff" if i % 2 == 0 else "#f8fafc"
        ax.add_patch(patches.Rectangle((bx0, ry), bw, row_h, facecolor=bg, edgecolor="#cbd5e1", linewidth=0.8))
        for grid_v in range(1, 6):
            gx = bx0 + 0.45 + (grid_v - 1) * 0.92
            ax.plot([gx, gx], [ry, ry + row_h], color="#e2e8f0", linewidth=0.7, linestyle=":")
            if i == n_w - 1:
                ax.text(gx, y_bot - 0.3, str(grid_v), ha="center", va="center", fontsize=7.5, color="#475569")
        cy = ry + row_h / 2
        y_pts.append(cy)
        u_pts.append(bx0 + 0.45 + (unc_s - 1) * 0.92)
        l_pts.append(bx0 + 0.45 + (v1_s - 1) * 0.92)
        q_pts.append(bx0 + 0.45 + (v3_s - 1) * 0.92)

    ax.plot(u_pts, y_pts, color="#ef4444", marker="^", linewidth=1.6, markersize=6, zorder=4)
    ax.plot(l_pts, y_pts, color="#f59e0b", marker="s", linewidth=1.6, markersize=5.5, zorder=4)
    ax.plot(q_pts, y_pts, color="#10b981", marker="o", linewidth=2.2, markersize=6.5, zorder=5)

    # 6. BASEMENT: Technical Priorities (y = -1.6 .. 1.5)
    base_rows = [
        ("Absolute Weight", [str(int(v)) for v in abs_weights], "#3b0764", "#ffffff"),
        ("Relative Weight", [f"{v:.1f}%" for v in rel_pcts], "#cffafe", "#155e75"),
        ("Priority Rank", [f"#{rank_map[j]}" for j in range(n_h)], "#dcfce7", "#166534"),
    ]
    b_h = 0.72
    for b_idx, (b_lbl, b_vals, b_bg, b_fg) in enumerate(base_rows):
        by = y_bot - (b_idx + 1) * b_h
        ax.add_patch(patches.Rectangle((-6.5, by), 6.5, b_h, facecolor="#ede9fe", edgecolor="#cbd5e1", linewidth=0.8))
        ax.text(-0.25, by + b_h / 2, b_lbl, ha="right", va="center", fontsize=8.5, fontweight="bold", color="#0f172a")
        for j, val_str in enumerate(b_vals):
            cx = x0 + j * cell_w
            ax.add_patch(patches.Rectangle((cx, by), cell_w, b_h, facecolor=b_bg, edgecolor="#cbd5e1", linewidth=0.8))
            ax.text(cx + 0.5, by + b_h / 2, val_str, ha="center", va="center", fontsize=8.0, fontweight="bold", color=b_fg)

    # Legend Box at bottom
    ax.text(
        -6.5, -2.55,
        "Legend — Relationship: ● Strong (9), ◎ Moderate (3), ▽ Weak (1)  |  Roof Correlation: ++ Strong Synergy, + Synergy, - Trade-off  |  All 10 EC Targets Verified in QuizzUp v3.0",
        ha="left", va="center", fontsize=8.3, color="#334155",
        bbox=dict(boxstyle="round,pad=0.45", facecolor="#f8fafc", edgecolor="#cbd5e1"),
    )

    fig.tight_layout()
    plt.savefig(out_path, dpi=300, bbox_inches="tight")
    plt.close(fig)
    print(f"House of Quality diagram saved: {out_path}")
    return out_path


if __name__ == "__main__":
    build_hoq_workbook()
    generate_hoq_diagram()
