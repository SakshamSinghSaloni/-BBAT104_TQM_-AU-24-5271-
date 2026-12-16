"""
Generates the comprehensive Reviews 1–4 Presentation Deck for BBAT104 TQM:
  D:/AU/Notes/Semester 5/TQM/Project/BBAT104_TQM_Review_3_4_Presentation.pptx

Incorporates all Review 1–2 Audit corrections (updated to QuizzUp v3.0) and all
Review 3–4 Professor Notice deliverables (GitHub repo, Stakeholder Excel,
Module- & Process-Mapped FMEA + RPN, House of Quality / QFD, SQC, PDCA, QA).
"""

from __future__ import annotations

from pathlib import Path
import tempfile
from PIL import Image
import matplotlib.pyplot as plt
import numpy as np
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

REPO_DIR = Path(__file__).resolve().parent.parent
PROJECT_ROOT = REPO_DIR.parent
OUT_PPTX = PROJECT_ROOT / "BBAT104_TQM_Review_3_4_Presentation.pptx"
SCRATCH_CHART_DIR = Path(tempfile.gettempdir())
FMEA_CHART_PNG = SCRATCH_CHART_DIR / "quizzup_fmea_module_chart.png"

# Brand & Presentation Palette (Aligned with QuizzUp EdTech UI & Executive Readability)
C_DARK_HERO = RGBColor(0x16, 0x0B, 0x2E)     # Deep midnight violet
C_HEADER = RGBColor(0x2E, 0x10, 0x65)        # Primary QuizzUp Deep Purple
C_ACCENT_P = RGBColor(0x6D, 0x28, 0xD9)      # Vibrant Violet
C_ACCENT_C = RGBColor(0x06, 0xB6, 0xD4)      # Electric Cyan
C_ACCENT_E = RGBColor(0x10, 0xB9, 0x81)      # Emerald Green
C_ACCENT_A = RGBColor(0xD9, 0x77, 0x06)      # Amber Gold
C_ACCENT_R = RGBColor(0xDC, 0x26, 0x26)      # Crisp Coral Red
C_CANVAS = RGBColor(0xF8, 0xFA, 0xFC)        # Light Slate Canvas
C_WHITE = RGBColor(0xFF, 0xFF, 0xFF)
C_CARD_ALT = RGBColor(0xF1, 0xF5, 0xF9)
C_PALE_P = RGBColor(0xED, 0xE9, 0xFE)
C_PALE_C = RGBColor(0xCF, 0xFA, 0xFE)
C_PALE_G = RGBColor(0xDC, 0xFC, 0xE7)
C_PALE_A = RGBColor(0xFE, 0xF3, 0xC7)
C_BORDER = RGBColor(0xCB, 0xD5, 0xE1)
C_TEXT = RGBColor(0x0F, 0x17, 0x2A)          # Dark Slate Ink
C_MUTED = RGBColor(0x47, 0x55, 0x69)         # Muted Slate
C_GOLD_TXT = RGBColor(0xFD, 0xE6, 0x8A)

FONT_UI = "Calibri"


def build_fmea_module_chart(out_png: Path = FMEA_CHART_PNG) -> Path:
    """Render a crisp 300 DPI Module-Wise Pre vs Post RPN chart for Slide 10."""
    modules = [
        "M04 Assess/Grade (3)",
        "M02 Quiz/Bank (4)",
        "M12 CBT Runner (1)",
        "M01 Auth/Acct (1)",
        "M09 Multi-Tenant (1)",
        "M10 Plans/Admin (1)",
        "M11 CBT Roster (1)",
        "M03 Session Join (1)",
        "M13 Proctor/Pub (1)",
        "M05 Learning (1)",
        "M07 Security/Q06 (1)",
        "M08 QA/Migrations (1)",
        "M06 Analytics (1)",
    ]
    pre_rpns = [1232, 1074, 441, 336, 336, 336, 324, 320, 315, 288, 288, 288, 252]
    post_rpns = [8, 15, 3, 3, 3, 3, 3, 4, 3, 3, 3, 3, 2]

    y = np.arange(len(modules))
    h = 0.38
    plt.rcParams["font.sans-serif"] = "DejaVu Sans"
    fig, ax = plt.subplots(figsize=(7.2, 4.7), dpi=300)
    ax.barh(y - h / 2, pre_rpns, height=h, color="#7c3aed", label="Baseline Pre-Control RPN (Total 5,830)")
    ax.barh(y + h / 2, post_rpns, height=h, color="#10b981", label="Post-Control RPN v3.0 (Total 56)")

    for i, (pre_v, post_v) in enumerate(zip(pre_rpns, post_rpns)):
        ax.text(pre_v + 18, y[i] - h / 2, str(pre_v), va="center", ha="left", fontsize=8, fontweight="bold", color="#4c1d95")
        ax.text(max(post_v, 10) + 18, y[i] + h / 2, str(post_v), va="center", ha="left", fontsize=7.5, fontweight="bold", color="#047857")

    ax.set_yticks(y)
    ax.set_yticklabels(modules, fontsize=8.5, fontweight="bold", color="#0f172a")
    ax.invert_yaxis()
    ax.set_xlim(0, 1420)
    ax.set_xlabel("Cumulative RPN per Module (S × O × D)", fontsize=9, fontweight="bold", color="#334155")
    ax.set_title("Module-Wise Risk Reduction Across All 13 Modules (-99.04%)", fontsize=10.5, fontweight="bold", color="#0f172a", pad=10)
    ax.grid(axis="x", linestyle=":", alpha=0.5, color="#cbd5e1")
    ax.set_axisbelow(True)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.legend(loc="lower right", fontsize=8, frameon=True, facecolor="#ffffff", edgecolor="#cbd5e1")

    fig.tight_layout()
    plt.savefig(out_png, dpi=300, bbox_inches="tight")
    plt.close(fig)
    return out_png


def set_slide_bg(slide, color: RGBColor) -> None:
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = color


def add_rect(
    slide,
    left: float,
    top: float,
    width: float,
    height: float,
    fill_color: RGBColor,
    line_color: RGBColor | None = None,
    line_pt: float = 1.0,
    rounded: bool = False,
):
    shape_type = MSO_SHAPE.ROUNDED_RECTANGLE if rounded else MSO_SHAPE.RECTANGLE
    shp = slide.shapes.add_shape(shape_type, Inches(left), Inches(top), Inches(width), Inches(height))
    shp.fill.solid()
    shp.fill.fore_color.rgb = fill_color
    if line_color is not None:
        shp.line.color.rgb = line_color
        shp.line.width = Pt(line_pt)
    else:
        shp.line.fill.background()
    if rounded and len(shp.adjustments) > 0:
        shp.adjustments[0] = 0.06
    return shp


def add_textbox(
    slide,
    left: float,
    top: float,
    width: float,
    height: float,
    text: str,
    font_size: float = 12,
    bold: bool = False,
    color: RGBColor = C_TEXT,
    align=PP_ALIGN.LEFT,
    valign=MSO_ANCHOR.TOP,
):
    tb = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = valign
    tf.margin_left = Inches(0.04)
    tf.margin_right = Inches(0.04)
    tf.margin_top = Inches(0.02)
    tf.margin_bottom = Inches(0.02)
    for idx, line in enumerate(text.split("\n")):
        p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
        p.alignment = align
        p.space_after = Pt(2)
        run = p.add_run()
        run.text = line
        run.font.name = FONT_UI
        run.font.size = Pt(font_size)
        run.font.bold = bold
        run.font.color.rgb = color
    return tb


def add_bullets(
    slide,
    left: float,
    top: float,
    width: float,
    height: float,
    items: list[tuple[str, str]],
    font_size: float = 11,
    lead_color: RGBColor = C_HEADER,
    body_color: RGBColor = C_TEXT,
    space_after: float = 4,
):
    """Add formatted bold-lead bullet paragraphs cleanly inside a box."""
    tb = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = Inches(0.04)
    tf.margin_right = Inches(0.04)
    tf.margin_top = Inches(0.02)
    tf.margin_bottom = Inches(0.02)
    for idx, (lead, rest) in enumerate(items):
        p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
        p.space_after = Pt(space_after)
        r1 = p.add_run()
        r1.text = f"• {lead}"
        r1.font.name = FONT_UI
        r1.font.size = Pt(font_size)
        r1.font.bold = True
        r1.font.color.rgb = lead_color
        if rest:
            r2 = p.add_run()
            r2.text = f" {rest}"
            r2.font.name = FONT_UI
            r2.font.size = Pt(font_size)
            r2.font.bold = False
            r2.font.color.rgb = body_color
    return tb


def add_header_chrome(slide, title: str, kicker: str, slide_num: int, total_slides: int = 13) -> None:
    """Apply consistent crisp Deep Purple header bar + Cyan accent + subtle footer."""
    set_slide_bg(slide, C_CANVAS)
    add_rect(slide, 0, 0, 13.333, 0.88, C_HEADER)
    add_rect(slide, 0, 0.88, 13.333, 0.045, C_ACCENT_C)
    add_textbox(slide, 0.45, 0.08, 9.6, 0.24, kicker.upper(), font_size=9, bold=True, color=C_ACCENT_C)
    add_textbox(slide, 0.45, 0.30, 11.4, 0.50, title, font_size=21, bold=True, color=C_WHITE)

    # Top-right tag pill
    add_rect(slide, 11.65, 0.24, 1.30, 0.38, C_ACCENT_P, rounded=True)
    add_textbox(
        slide, 11.65, 0.26, 1.30, 0.34,
        "QuizzUp v3.0", font_size=10, bold=True, color=C_WHITE,
        align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE,
    )

    # Bottom footer rule
    add_rect(slide, 0.45, 7.12, 12.433, 0.015, C_BORDER)
    add_textbox(
        slide, 0.45, 7.16, 10.5, 0.26,
        "BBAT104 TQM (Reviews 1–4)  |  Q06: Reduce Duplicate Entries  |  Saksham Singh Saloni (AU-24-5271)",
        font_size=9, color=C_MUTED,
    )
    add_textbox(
        slide, 11.6, 7.16, 1.28, 0.26,
        f"Slide {slide_num} / {total_slides}", font_size=9, bold=True, color=C_MUTED, align=PP_ALIGN.RIGHT,
    )


def add_kpi_tile(
    slide, left: float, top: float, width: float, height: float,
    value: str, label: str, accent: RGBColor = C_ACCENT_P, bg: RGBColor = C_WHITE
) -> None:
    add_rect(slide, left, top, width, height, bg, line_color=C_BORDER, rounded=True)
    add_rect(slide, left, top, 0.08, height, accent)
    add_textbox(slide, left + 0.16, top + 0.08, width - 0.24, 0.42, value, font_size=20, bold=True, color=accent)
    add_textbox(slide, left + 0.16, top + 0.50, width - 0.24, height - 0.56, label, font_size=9.5, bold=True, color=C_MUTED)


def add_table(
    slide, left: float, top: float, width: float, height: float,
    headers: list[str], rows: list[list[str]], col_widths: list[float],
    font_size: float = 9.0, header_bg: RGBColor = C_HEADER,
):
    tbl_shape = slide.shapes.add_table(len(rows) + 1, len(headers), Inches(left), Inches(top), Inches(width), Inches(height))
    tbl = tbl_shape.table
    for idx, w in enumerate(col_widths):
        tbl.columns[idx].width = Inches(w)

    for c_idx, h_text in enumerate(headers):
        cell = tbl.cell(0, c_idx)
        cell.fill.solid()
        cell.fill.fore_color.rgb = header_bg
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        p = cell.text_frame.paragraphs[0]
        p.alignment = PP_ALIGN.LEFT if c_idx > 0 else PP_ALIGN.CENTER
        r = p.add_run()
        r.text = h_text
        r.font.name = FONT_UI
        r.font.size = Pt(font_size)
        r.font.bold = True
        r.font.color.rgb = C_WHITE

    for r_idx, row_vals in enumerate(rows, start=1):
        bg = C_WHITE if r_idx % 2 == 1 else C_CARD_ALT
        for c_idx, val in enumerate(row_vals):
            cell = tbl.cell(r_idx, c_idx)
            cell.fill.solid()
            cell.fill.fore_color.rgb = bg
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            p = cell.text_frame.paragraphs[0]
            p.alignment = PP_ALIGN.CENTER if c_idx == 0 else PP_ALIGN.LEFT
            r = p.add_run()
            r.text = val
            r.font.name = FONT_UI
            r.font.size = Pt(font_size)
            r.font.bold = (c_idx == 0)
            r.font.color.rgb = C_HEADER if c_idx == 0 else C_TEXT
    return tbl_shape


def fit_picture(
    slide, img_path: Path, left: float, top: float, box_w: float, box_h: float
) -> None:
    """Place an image centered inside (box_w, box_h) preserving exact aspect ratio."""
    with Image.open(img_path) as im:
        iw, ih = im.size
    scale = min(box_w / iw, box_h / ih)
    pw, ph = iw * scale, ih * scale
    px = left + (box_w - pw) / 2.0
    py = top + (box_h - ph) / 2.0
    slide.shapes.add_picture(str(img_path), Inches(px), Inches(py), width=Inches(pw), height=Inches(ph))


def add_framed_screenshot(
    slide, img_path: Path, left: float, top: float, width: float, height: float, caption: str
) -> None:
    add_rect(slide, left, top, width, height, C_WHITE, line_color=C_BORDER, rounded=True)
    cap_h = 0.30
    fit_picture(slide, img_path, left + 0.06, top + 0.06, width - 0.12, height - cap_h - 0.12)
    add_rect(slide, left, top + height - cap_h, width, cap_h, C_HEADER)
    add_textbox(
        slide, left + 0.08, top + height - cap_h + 0.02, width - 0.16, cap_h - 0.04,
        caption, font_size=9.0, bold=True, color=C_WHITE, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE,
    )


def build_deck() -> Path:
    build_fmea_module_chart()

    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank_layout = prs.slide_layouts[6]

    # ------------------------------------------------------------------
    # SLIDE 1: TITLE HERO
    # ------------------------------------------------------------------
    s1 = prs.slides.add_slide(blank_layout)
    set_slide_bg(s1, C_DARK_HERO)
    add_rect(s1, 0, 0, 0.22, 7.5, C_ACCENT_C)
    add_rect(s1, 0.75, 0.72, 4.9, 0.40, C_ACCENT_P, rounded=True)
    add_textbox(
        s1, 0.85, 0.76, 4.7, 0.32,
        "BBAT104 FUNDAMENTALS OF TQM  |  REVIEWS 1–4",
        font_size=11, bold=True, color=C_GOLD_TXT, valign=MSO_ANCHOR.MIDDLE,
    )
    add_textbox(s1, 0.75, 1.38, 11.8, 0.90, "QuizzUp v3.0 — Online Quiz & Proctored CBT System", font_size=36, bold=True, color=C_WHITE)
    add_textbox(
        s1, 0.75, 2.30, 11.4, 0.55,
        "Quality Goal Q06: Reduce Duplicate Entries   •   Multi-Tenant SaaS & High-Stakes CBT Platform",
        font_size=18, bold=True, color=C_ACCENT_C,
    )
    add_rect(s1, 0.75, 3.05, 11.8, 0.03, C_ACCENT_P)

    # 4 Hero Metric Cards
    hero_cards = [
        ("188 / 188", "QA Checks Passing (100%)\n152 Pytest + 36 Browser Checks", C_ACCENT_E),
        ("99.04% Drop", "Module-Mapped FMEA RPN\n5,830 Baseline → 56 Post-Control", C_ACCENT_C),
        ("10 × 10 HOQ", "QFD Top Priority: EC-01 (14.9%)\nDB Uniqueness & func.lower() Parity", C_GOLD_TXT),
        ("16 ORM / 78+ Git", "13 Alembic PG/SQLite Revisions\n13 Modules (M01–M13) Verified", C_ACCENT_P),
    ]
    for i, (val, lbl, col) in enumerate(hero_cards):
        cx = 0.75 + i * 3.00
        add_rect(s1, cx, 3.45, 2.80, 1.55, C_HEADER, line_color=col, line_pt=1.5, rounded=True)
        add_textbox(s1, cx + 0.16, 3.62, 2.48, 0.48, val, font_size=22, bold=True, color=col)
        add_textbox(s1, cx + 0.16, 4.18, 2.48, 0.72, lbl, font_size=10.5, color=C_WHITE)

    add_rect(s1, 0.75, 5.45, 11.8, 1.25, RGBColor(0x23, 0x11, 0x47), line_color=C_ACCENT_C, rounded=True)
    add_textbox(
        s1, 0.98, 5.58, 7.6, 0.38,
        "Presented By:  Saksham Singh Saloni   |   Roll No. AU-24-5271 (2410301060)",
        font_size=14, bold=True, color=C_WHITE,
    )
    add_textbox(
        s1, 0.98, 6.00, 11.3, 0.56,
        "Repository: https://github.com/SakshamSinghSaloni/-BBAT104_TQM_-AU-24-5271-    |    Deliverables: Updated Codebase + Stakeholder Excel + Module FMEA Excel + HOQ Excel & Diagram",
        font_size=10.5, color=C_PALE_C,
    )

    # ------------------------------------------------------------------
    # SLIDE 2: REVIEW 1-2 AUDIT-CORRECTED PROBLEM STATEMENT & EVOLUTION
    # ------------------------------------------------------------------
    s2 = prs.slides.add_slide(blank_layout)
    add_header_chrome(s2, "Problem Statement & Platform Evolution (Review 1–2 Audit Aligned)", "Review 1–2 Corrections & Baseline", 2)

    add_rect(s2, 0.45, 1.12, 12.433, 0.92, C_PALE_P, line_color=C_ACCENT_P, rounded=True)
    add_textbox(
        s2, 0.65, 1.20, 12.0, 0.76,
        "Qualified Q06 Problem Statement: Uncontrolled online assessment workflows suffer from duplicate entity creation, double test submissions, ambiguous grading rules, and single-machine isolation. Under BBAT104 Quality Goal Q06 (Reduce Duplicate Entries), QuizzUp engineers four structural barriers enforcing zero duplicate entries across classroom quizzes and high-stakes CBT.",
        font_size=11.5, bold=True, color=C_HEADER, valign=MSO_ANCHOR.MIDDLE,
    )

    pains = [
        ("1. Authoring & Tenant Collisions", C_ACCENT_R, [
            ("Whitespace & Casing Leaks:", "'  Quiz  1 ' vs 'quiz 1' bypassed naive case-sensitive indexes."),
            ("Missing Tenant Scope:", "One college's 'Midterm' blocked peer organizations or leaked edits."),
            ("Q06 Remediation:", "Canonical ' '.join(v.split()) + tenant func.lower() indexes + HTTP 409."),
        ]),
        ("2. Duplicate Joins & Submissions", C_ACCENT_A, [
            ("Double-Click / Back-Button Replay:", "Network jitter or double clicks created duplicate rows."),
            ("Roll Number Typo Lockouts:", "Zero-login PIN students entered typos without pre-submit confirmation."),
            ("Q06 Remediation:", "Composite UNIQUE keys + CSV dry-run preview + Roll No. Poka-Yoke modal."),
        ]),
        ("3. Legacy v1.0 Desktop Limits", C_ACCENT_P, [
            ("PySide6 Single-PC Lock-In:", "Desktop binary required per-machine installs & lacked remote join."),
            ("No Tamper-Proof CBT Controls:", "Missing UTC timer, proctoring telemetry, KYB & paper locking."),
            ("Q06 Remediation:", "Unified FastAPI + SSR web SaaS with Proctored CBT & PG parity (v3.0)."),
        ]),
    ]
    for i, (ptitle, pcol, items) in enumerate(pains):
        px = 0.45 + i * 4.21
        add_rect(s2, px, 2.24, 4.01, 2.75, C_WHITE, line_color=C_BORDER, rounded=True)
        add_rect(s2, px, 2.24, 4.01, 0.46, pcol)
        add_textbox(s2, px + 0.14, 2.28, 3.75, 0.38, ptitle, font_size=12.5, bold=True, color=C_WHITE, valign=MSO_ANCHOR.MIDDLE)
        add_bullets(s2, px + 0.14, 2.80, 3.74, 2.08, items, font_size=10.5, lead_color=pcol)

    # Bottom Evolution Ribbon (v1.0 -> v2.0 -> v3.0)
    stages = [
        ("v1.0 Desktop Baseline", "PySide6 GUI + SQLite\n6 Tables • 29 Unit Tests • Local Only", C_CARD_ALT, C_MUTED),
        ("v2.0 Web Pivot & Streaks", "FastAPI + Jinja2 + QuizzUp UI\n4 Alembic • Learning Mode • 99+26 QA", C_PALE_C, C_HEADER),
        ("v3.1 SaaS, CBT & Diagnostics", "Multi-Tenant • 5-State CBT • Diagnostics\n16 ORM • 13 PG/SQLite Alembic • 152+36 QA", C_PALE_G, C_ACCENT_E),
    ]
    add_textbox(s2, 0.45, 5.16, 12.4, 0.28, "Verified Engineering Progression Across PDCA Kaizen Cycles:", font_size=11, bold=True, color=C_HEADER)
    for i, (stitle, sbody, sbg, scol) in enumerate(stages):
        sx = 0.45 + i * 4.21
        add_rect(s2, sx, 5.48, 4.01, 1.38, sbg, line_color=scol, line_pt=1.5, rounded=True)
        add_textbox(s2, sx + 0.16, 5.56, 3.70, 0.36, stitle, font_size=12, bold=True, color=scol)
        add_textbox(s2, sx + 0.16, 5.95, 3.70, 0.80, sbody, font_size=10.5, bold=True, color=C_TEXT)

    # ------------------------------------------------------------------
    # SLIDE 3: Q06 FOUR LINES OF DEFENSE ARCHITECTURE
    # ------------------------------------------------------------------
    s3 = prs.slides.add_slide(blank_layout)
    add_header_chrome(s3, "Q06 Architecture — Four Lines of Anti-Duplicate Defense", "Quality Goal Q06 Engineering", 3)

    tiers = [
        ("TIER 4 — Presentation & Poka-Yoke", "Mistake-Proof UI Controls",
         "• /join Roll No. Confirmation Modal blocks irreversible typos before POST\n"
         "• Secondary Poka-Yoke modals protect Delete, Session End, Force-Submit & Official Publish\n"
         "• Client double-submit lock + sticky error forms retain student name on collision",
         C_ACCENT_R, 12.433),
        ("TIER 3 — Application Service Layer", "Search-Before-Add & Pre-Commit Guards",
         "• Service pre-insert lookups raise HTTP 409 Conflict before database writes\n"
         "• Canonical Institution deduplication & token-rotating invite resend\n"
         "• Pre-commit CSV candidate dry-run detector flags duplicate rolls/emails before atomic import",
         C_ACCENT_A, 11.40),
        ("TIER 2 — Data Contracts", "Pydantic v2 Pre-Add Normalization",
         "• Canonical whitespace normalization (' '.join(v.split())) prevents '  A   B ' bypasses\n"
         "• Strict bounds checks (MCQ 2–6 options, positive points, key ∈ options → HTTP 422)\n"
         "• Consumer domain exclusion prevents gmail/outlook auto-joining corporate tenants",
         C_ACCENT_E, 10.35),
        ("TIER 1 — Relational Database Storage", "PostgreSQL & SQLite Parity Constraints",
         "• Dialect-safe func.lower() indexes: uq_institution_quiz_title_ci, uq_quiz_question_text_ci (0 COLLATE NOCASE)\n"
         "• Composite keys: uq_session_participant, uq_participant_question, uq_cbt_session_user, uq_cbt_session_roll\n"
         "• CBT UPSERT (uq_cbt_participant_question) + webhook ix_audit_logs_idempotency_key",
         C_HEADER, 9.30),
    ]
    for idx, (t_title, t_sub, t_desc, t_col, box_w) in enumerate(tiers):
        ty = 1.15 + idx * 1.44
        left_x = 0.45 + (12.433 - box_w) / 2.0
        add_rect(s3, left_x, ty, box_w, 1.28, C_WHITE, line_color=t_col, line_pt=1.5, rounded=True)
        add_rect(s3, left_x, ty, 3.25, 1.28, t_col)
        add_textbox(s3, left_x + 0.14, ty + 0.16, 2.98, 0.44, t_title, font_size=11.5, bold=True, color=C_WHITE)
        add_textbox(s3, left_x + 0.14, ty + 0.62, 2.98, 0.48, t_sub, font_size=10, color=C_GOLD_TXT)
        add_textbox(s3, left_x + 3.42, ty + 0.12, box_w - 3.60, 1.06, t_desc, font_size=10.2, color=C_TEXT, valign=MSO_ANCHOR.MIDDLE)

    # ------------------------------------------------------------------
    # SLIDE 4: SYSTEM ARCHITECTURE & 16-TABLE ERD (AUDIT 1->N FIXED)
    # ------------------------------------------------------------------
    s4 = prs.slides.add_slide(blank_layout)
    add_header_chrome(s4, "Unified Web Architecture & 16-Table Multi-Tenant / CBT Schema", "Architecture & Database Design (v3.0)", 4)

    # Left: 4-Layer Architecture
    add_textbox(s4, 0.45, 1.08, 5.4, 0.32, "4-Layer FastAPI + SSR Component Stack", font_size=13, bold=True, color=C_HEADER)
    layers = [
        ("1. Presentation Layer (frontend/)", "33 Jinja2 templates • Strict CSP3 (0 inline JS)\nResponsive CSS • 5-State CBT, Diagnostics & Audio (app.js)", C_ACCENT_P),
        ("2. Routing & Security (main.py / middleware/)", "6 SSR Routers + 7 REST API Routers (/docs)\nslowapi 429 limits • Anti-bfcache no-store • HMAC Cookie", C_ACCENT_C),
        ("3. Domain Service Layer (backend/services/)", "11 Services: Quiz, Question, Session (SSOT stats), Grading, Game,\nInstitution, PlanQuota, SuperAdmin, CBT, Diagnostic & Auth", C_ACCENT_E),
        ("4. Data Access & Alembic (repositories/)", "7 Repositories • SQLAlchemy 2.0 • 13 Alembic revisions\nhead: f4a9c2e81b15 • SQLite WAL / PostgreSQL parity", C_HEADER),
    ]
    for i, (l_t, l_b, l_c) in enumerate(layers):
        ly = 1.48 + i * 1.36
        add_rect(s4, 0.45, ly, 5.55, 1.20, C_WHITE, line_color=l_c, line_pt=1.5, rounded=True)
        add_rect(s4, 0.45, ly, 0.12, 1.20, l_c)
        add_textbox(s4, 0.68, ly + 0.10, 5.18, 0.32, l_t, font_size=11, bold=True, color=l_c)
        add_textbox(s4, 0.68, ly + 0.42, 5.18, 0.70, l_b, font_size=9.8, color=C_TEXT)

    # Right: Clean 1->N ERD Hierarchy across 3 Domains
    add_textbox(s4, 6.25, 1.08, 6.6, 0.32, "16-Entity Relational Hierarchy (1 → N Ownership & Cascades)", font_size=13, bold=True, color=C_HEADER)
    domains = [
        ("Domain A — Core Classroom Assessment (v2.0+)", C_PALE_P, C_HEADER,
         "users (PK email) ── 1:N ──▶ quizzes (institution_id + lower(title) UNIQUE)\n"
         "quizzes ── 1:N CASCADE ─▶ questions (uq_quiz_question_text_ci) & sessions (code)\n"
         "sessions ── 1:N CASCADE ▶ participants (uq_session_participant) ─▶ submissions (uq_participant_question)"),
        ("Domain B — Multi-Tenant SaaS, Plans & Governance (v3.0 M09–M10)", C_PALE_C, C_ACCENT_P,
         "institutions (canonical_name, join_code, KYB) ── 1:N ─▶ institution_memberships & institution_invites\n"
         "subscription_plans ── 1:N ─▶ subscriptions (seat/quiz/CBT quotas per institution)\n"
         "audit_logs (UNIQUE idempotency_key) ──▶ tracks webhooks, Super Admin & Proctor actions"),
        ("Domain C — High-Stakes Real CBT & Proctoring (v3.0 M11–M13)", C_PALE_G, C_ACCENT_E,
         "sessions ── 1:1 ─▶ cbt_exam_configs (UTC window, duration, neg_mark, paper_locked, results_published)\n"
         "sessions ── 1:N ─▶ cbt_registrations (uq_cbt_session_user, uq_cbt_session_roll, admit_code)\n"
         "participants ── 1:N ─▶ cbt_responses (uq_cbt_participant_question) & proctor_events"),
    ]
    for i, (d_t, d_bg, d_c, d_body) in enumerate(domains):
        dy = 1.48 + i * 1.82
        add_rect(s4, 6.25, dy, 6.63, 1.66, d_bg, line_color=d_c, line_pt=1.2, rounded=True)
        add_textbox(s4, 6.42, dy + 0.08, 6.30, 0.32, d_t, font_size=10.8, bold=True, color=d_c)
        add_textbox(s4, 6.42, dy + 0.42, 6.30, 1.15, d_body, font_size=9.5, color=C_TEXT)

    # ------------------------------------------------------------------
    # SLIDE 5: PRODUCT SHOWCASE PART 1 — 3 MODES & POKA-YOKE SCREENS
    # ------------------------------------------------------------------
    s5 = prs.slides.add_slide(blank_layout)
    add_header_chrome(s5, "Three-Mode Assessment Taxonomy & Poka-Yoke UX (Live Captures)", "Product Walkthrough — Part 1", 5)

    modes = [
        ("learning (PIN: LRN101)", "Account-free PIN join • Streaks, max 3 distinct powerups & 3-Q spaced recovery", C_ACCENT_C),
        ("class_test (PIN: TQM101)", "Zero-login PIN + /join Roll No. confirm modal • Powerups blocked (403)", C_ACCENT_P),
        ("cbt (PIN: CBT101)", "KYB-verified institutions • CSV dry-run, Admit Cards, UTC timer & Proctor console", C_ACCENT_E),
    ]
    for i, (mt, md, mc) in enumerate(modes):
        mx = 0.45 + i * 4.21
        add_rect(s5, mx, 1.08, 4.01, 1.00, C_WHITE, line_color=mc, line_pt=1.5, rounded=True)
        add_rect(s5, mx, 1.08, 4.01, 0.30, mc)
        add_textbox(s5, mx + 0.10, 1.10, 3.80, 0.26, mt, font_size=10.5, bold=True, color=C_WHITE, align=PP_ALIGN.CENTER)
        add_textbox(s5, mx + 0.12, 1.42, 3.78, 0.60, md, font_size=9.5, color=C_TEXT, valign=MSO_ANCHOR.MIDDLE)

    add_framed_screenshot(s5, REPO_DIR / "screenshots" / "01-landing-page.png", 0.45, 2.24, 4.01, 2.86, "01: Unified QuizzUp v3.0 Portal (/)")
    add_framed_screenshot(s5, REPO_DIR / "screenshots" / "09-poka-yoke-modal.png", 4.66, 2.24, 4.01, 2.86, "09: Tier 4 Poka-Yoke Confirmation Modal")
    add_framed_screenshot(s5, REPO_DIR / "screenshots" / "12-duplicate-rejection.png", 8.87, 2.24, 4.01, 2.86, "12: Tier 3 HTTP 409 Duplicate Intercept")

    s5_notes = [
        ("Zero-Friction vs. Proctored Entry", "Students enter 6-char PINs in 1 click without accounts while Verified CBT Candidates check in with issued Admit Codes.", C_ACCENT_C),
        ("Custom Modal Interception", "Strict CSP Level 3 event-delegated modal pauses submission & destructive deletes with explicit review summary.", C_ACCENT_P),
        ("Search-Before-Add Recovery", "Canonical duplicate titles, prompts & Roll No. collisions return HTTP 409 inline alerts while preserving form input.", C_ACCENT_R),
    ]
    for i, (nt, nb, nc) in enumerate(s5_notes):
        nx = 0.45 + i * 4.21
        add_rect(s5, nx, 5.26, 4.01, 1.66, C_WHITE, line_color=nc, line_pt=1.2, rounded=True)
        add_rect(s5, nx, 5.26, 0.08, 1.66, nc)
        add_textbox(s5, nx + 0.18, 5.36, 3.72, 0.34, nt, font_size=11, bold=True, color=nc)
        add_textbox(s5, nx + 0.18, 5.74, 3.72, 1.08, nb, font_size=9.8, color=C_TEXT)

    # ------------------------------------------------------------------
    # SLIDE 6: PRODUCT SHOWCASE PART 2 — SAAS & REAL CBT SCREENS
    # ------------------------------------------------------------------
    s6 = prs.slides.add_slide(blank_layout)
    add_header_chrome(s6, "Multi-Tenant SaaS & Proctored Real CBT (v3.0 Live Screenshots)", "Product Walkthrough — Part 2", 6)

    caps = [
        (REPO_DIR / "screenshots" / "14-super-admin-console.png", 0.45, 1.08, "14: Super Admin KYB", "Two-key KYB approval gates Real CBT; overrides & audit log trail.", C_ACCENT_P),
        (REPO_DIR / "screenshots" / "16-cbt-5state-runner.png", 6.80, 1.08, "16: 5-State CBT Runner", "Server UTC timer, NTA 5-state palette & idempotent autosave.", C_ACCENT_C),
        (REPO_DIR / "screenshots" / "17-proctor-telemetry.png", 0.45, 3.96, "17: Proctor Console", "Live telemetry (blur/exit/flags), warn, time-extend & force-submit.", C_ACCENT_A),
        (REPO_DIR / "screenshots" / "18-cbt-published-scorecard.png", 6.80, 3.96, "18: Official Scorecard", "Negative-marked scores revealed strictly after Controller publish.", C_ACCENT_E),
    ]
    for path_img, x, y, cap_t, cap_d, col in caps:
        add_rect(s6, x, y, 6.08, 2.74, C_WHITE, line_color=C_BORDER, rounded=True)
        fit_picture(s6, path_img, x + 0.10, y + 0.12, 3.98, 2.50)
        add_rect(s6, x + 4.18, y + 0.12, 1.80, 2.50, C_CARD_ALT, rounded=True)
        add_rect(s6, x + 4.18, y + 0.12, 1.80, 0.42, col)
        add_textbox(s6, x + 4.24, y + 0.16, 1.68, 0.34, cap_t, font_size=9.5, bold=True, color=C_WHITE, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)
        add_textbox(s6, x + 4.26, y + 0.64, 1.64, 1.88, cap_d, font_size=9.4, color=C_TEXT)

    add_textbox(
        s6, 0.45, 6.78, 12.43, 0.28,
        "Visual Kaizen Note: All 19 updated v3.1 captures (incl. 19-diagnostic-report.png) live in screenshots/ while 12 earlier Nov 27 captures are in screenshots/legacy-web/.",
        font_size=9.5, bold=True, color=C_MUTED, align=PP_ALIGN.CENTER,
    )

    # ------------------------------------------------------------------
    # SLIDE 7: REVIEW 3/4 DELIVERABLE #1 — WORKING GITHUB REPO
    # ------------------------------------------------------------------
    s7 = prs.slides.add_slide(blank_layout)
    add_header_chrome(s7, "Review 3/4 Deliverable #1: Working Updated GitHub Repository", "Version Control & Documentation Health", 7)

    add_rect(s7, 0.45, 1.12, 12.433, 0.72, C_PALE_C, line_color=C_ACCENT_C, line_pt=1.5, rounded=True)
    add_textbox(
        s7, 0.65, 1.24, 12.0, 0.48,
        "Repository URL:   https://github.com/SakshamSinghSaloni/-BBAT104_TQM_-AU-24-5271-     (Branch: main  |  78+ Empirical Commits)",
        font_size=12.5, bold=True, color=C_HEADER, valign=MSO_ANCHOR.MIDDLE,
    )

    repo_kpis = [
        ("78+ Commits", "Exceeds >=30 Commit Rubric\nIterative PDCA Traceability", C_ACCENT_E),
        ("13 Migrations", "alembic upgrade head\nPG & SQLite Parity Verified", C_ACCENT_P),
        ("3 Excel Sheets", "Stakeholder, FMEA, HOQ\nWith Live Formulas & Charts", C_ACCENT_C),
        ("12 Docs + 4 ADRs", "SRS, Manual, API, Schema\n& 26 Closed Empirical Defects", C_ACCENT_A),
    ]
    for i, (kv, kl, kc) in enumerate(repo_kpis):
        add_kpi_tile(s7, 0.45 + i * 3.16, 2.02, 2.95, 1.15, kv, kl, accent=kc)

    add_table(
        s7, 0.45, 3.36, 12.433, 2.78,
        ["Directory", "Key Contents Updated for QuizzUp v3.1", "Verification Status"],
        [
            ["backend/", "16 ORM tables, 7 API routers, 11 services (incl. DiagnosticService), 7 repos, manage_admin CLI, seed.py, pdf_export.py", "152/152 Pytest Verified"],
            ["frontend/", "6 SSR routes, 33 CSP Level 3 HTML templates (0 inline JS), app.js (5-state CBT, diagnostics filter, live sync)", "36/36 Browser Verified"],
            ["alembic/", "13 sequential migrations (5280994aae39 → f4a9c2e81b15); 0 COLLATE NOCASE clauses", "PG --sql Offline Verified"],
            ["tqm/", "3 Excel workbooks (Stakeholder, FMEA, HOQ) + 3 300-DPI charts + 7 Markdown reports + Python generators", "0 Formula Errors"],
            ["docs/ & screenshots/", "Updated v3.1 README, SRS, Manual, Architecture, Schema, API + 19 v3.1 PNGs (+12 legacy-web/)", "0 Broken Links"],
        ],
        col_widths=[2.1, 8.2, 2.133],
        font_size=9.5,
    )
    add_rect(s7, 0.45, 6.28, 12.433, 0.66, C_HEADER, rounded=True)
    add_textbox(
        s7, 0.65, 6.36, 12.0, 0.50,
        "Live Demo Bootstrap Commands:    alembic upgrade head    |    python -m backend.seed --demo-v3    |    uvicorn backend.main:app --reload",
        font_size=11, bold=True, color=C_GOLD_TXT, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE,
    )

    # ------------------------------------------------------------------
    # SLIDE 8: REVIEW 3/4 DELIVERABLE #2 — STAKEHOLDER EXCEL MATRIX
    # ------------------------------------------------------------------
    s8 = prs.slides.add_slide(blank_layout)
    add_header_chrome(s8, "Review 3/4 Deliverable #2: Stakeholder Excel & Module Traceability", "Stakeholder Analysis (SH-01 to SH-12)", 8)

    s_kpis = [
        ("12 Groups", "SH-01 to SH-12\nAcademic & SaaS Roles", C_HEADER),
        ("33 Voices", "VoS-01 to VoS-33\n100% CTQ Traceability", C_ACCENT_P),
        ("25 Rows", "Full 11-Col Matrix\nM01 to M13 Coverage", C_ACCENT_C),
        ("4 Excel Tabs", "Traceability, Register,\nVoS CTQ & COUNTIF Chart", C_ACCENT_E),
    ]
    for i, (kv, kl, kc) in enumerate(s_kpis):
        add_kpi_tile(s8, 0.45 + i * 3.16, 1.08, 2.95, 1.05, kv, kl, accent=kc)

    add_table(
        s8, 0.45, 2.30, 8.25, 4.60,
        ["Modules", "Stakeholder Owner(s)", "Core Functional Scope", "Q06 / Poka-Yoke Controls"],
        [
            ["M01 Auth", "SH-01 Instructor", "Register, login, profile, password", "ix_users_email + bcrypt + cache no-store"],
            ["M02 Quiz Bank", "SH-01 Instructor", "Quiz CRUD, 3 modes, Multi-Alias Short + Topic", "func.lower() title + spaces + Poka-Yoke del"],
            ["M03–M04 Live", "SH-02 Student, SH-04", "PIN join, answer strip, shuffle, grade", "Roll No. modal + uq_session_participant"],
            ["M05–M06 Game/MIS", "SH-01, SH-02", "Streaks, max 3 powerups, SSOT + Diagnostics", "Draw w/o replacement + SQL UPDATE + Pareto"],
            ["M07–M08 Ops/QA", "SH-03 QA, SH-05, SH-06", "CSP3, rate limits, Alembic, TQM", "33/33 CSP3 + 13 PG migrations + 188 QA"],
            ["M09–M10 SaaS", "SH-07 Admin, SH-08, SH-12", "Multi-org/Solo, RBAC, KYB & billing", "Canonical org 409 + idempotency_key"],
            ["M11–M13 CBT", "SH-09, SH-10, SH-11", "CSV roster, 5-state runner, Proctor", "CSV dry-run, paper_locked, UTC timer, AuditLog"],
        ],
        col_widths=[1.45, 1.75, 2.40, 2.65],
        font_size=8.8,
    )

    add_rect(s8, 8.92, 2.30, 3.96, 4.60, C_WHITE, line_color=C_ACCENT_P, line_pt=1.5, rounded=True)
    add_rect(s8, 8.92, 2.30, 3.96, 0.48, C_ACCENT_P)
    add_textbox(s8, 9.06, 2.36, 3.70, 0.36, "Excel Workbook Structure", font_size=12, bold=True, color=C_WHITE, valign=MSO_ANCHOR.MIDDLE)
    add_bullets(
        s8, 9.08, 2.92, 3.65, 3.85,
        [
            ("File:", "tqm/BBAT104_Stakeholder_Analysis_[AU-24-5271].xlsx"),
            ("Sheet 1 — Module_Traceability_Matrix:", "All 25 rows across exact 11 TQM matrix columns mapped from docs/stakeholders.md."),
            ("Sheet 2 — Stakeholder_Register:", "SH-01 to SH-12 Mendelow Power/Interest classification & live COUNTIF row counts."),
            ("Sheet 3 — VoS_CTQ_Flowdown:", "All 33 Customer Voices translated to quantified CTQ specs & SRS requirements."),
            ("Sheet 4 — Summary_Dashboard:", "Live COUNTIF formula summary + embedded Excel Bar Chart by Module."),
        ],
        font_size=9.8,
        space_after=7,
    )

    # ------------------------------------------------------------------
    # SLIDE 9: REVIEW 3/4 DELIVERABLE #3 — HOUSE OF QUALITY (HOQ / QFD)
    # ------------------------------------------------------------------
    s9 = prs.slides.add_slide(blank_layout)
    add_header_chrome(s9, "Review 3/4 Deliverable #3: House of Quality (QFD)", "Customer WHATs vs. Engineering HOWs", 9)

    add_rect(s9, 0.45, 1.08, 8.55, 5.85, C_WHITE, line_color=C_BORDER, rounded=True)
    fit_picture(s9, REPO_DIR / "tqm" / "hoq_diagram.png", 0.52, 1.14, 8.41, 5.73)

    add_rect(s9, 9.18, 1.08, 3.70, 5.85, C_WHITE, line_color=C_HEADER, line_pt=1.5, rounded=True)
    add_rect(s9, 9.18, 1.08, 3.70, 0.48, C_HEADER)
    add_textbox(s9, 9.30, 1.14, 3.45, 0.36, "HOQ Key Engineering Insights", font_size=12, bold=True, color=C_WHITE, valign=MSO_ANCHOR.MIDDLE)
    add_bullets(
        s9, 9.32, 1.68, 3.42, 5.15,
        [
            ("#1 EC-01 (14.9%, Wt 172):", "DB UNIQUE & func.lower() parity enforces foundational Q06 integrity."),
            ("#2 EC-10 (13.7%, Wt 159):", "Automated 152-test + 13 PG migrations CI gate locks regression stability."),
            ("#3 EC-07 (11.9%, Wt 138):", "Tenant scoping, CSP3 & no-store headers protect privacy across roles."),
            ("#4 EC-04 (11.5%) & #5 EC-03 (11.2%):", "Poka-Yoke modals & HTTP 409 Search-Before-Add yield 40.5% top-3 leverage."),
            ("Benchmarking (1–5 Scale):", "QuizzUp v3.1 achieves 5.0/5 vs. Legacy v1.0 (1.7/5) & Uncontrolled (1.3/5)."),
            ("Roof Trade-Off Mitigated (-):", "EC-08 autosave vs. EC-09 telemetry solved via event-driven save + 429 caps."),
            ("Excel Workbook:", "BBAT104_House_of_Quality_HOQ_[AU-24-5271].xlsx (SUMPRODUCT + RANK)."),
        ],
        font_size=9.4,
        space_after=5,
    )

    # ------------------------------------------------------------------
    # SLIDE 10: REVIEW 3/4 DELIVERABLE #4 — MODULE-MAPPED FMEA & RPN
    # ------------------------------------------------------------------
    s10 = prs.slides.add_slide(blank_layout)
    add_header_chrome(s10, "Review 3/4 Deliverable #4: Module- & Process-Mapped FMEA", "AIAG/VDA Risk Priority Number (S × O × D)", 10)

    f_kpis = [
        ("18 Modes", "FM-01 to FM-18\nAll M01–M13 Mapped", C_HEADER),
        ("5,830 → 56", "Cumulative RPN Drop\nMean: 323.9 → 3.1", C_ACCENT_E),
        ("-99.04%", "Verified Risk Reduction\nHighest: 504 → 2 (FM-06)", C_ACCENT_P),
        ("3 Excel Sheets", "Live =S*O*D, SUMIF,\nCOUNTIF & S/O/D Rubric", C_ACCENT_C),
    ]
    for i, (kv, kl, kc) in enumerate(f_kpis):
        add_kpi_tile(s10, 0.45 + i * 3.16, 1.06, 2.95, 1.02, kv, kl, accent=kc)

    add_rect(s10, 0.45, 2.22, 7.20, 4.72, C_WHITE, line_color=C_BORDER, rounded=True)
    fit_picture(s10, FMEA_CHART_PNG, 0.52, 2.28, 7.06, 4.60)

    add_table(
        s10, 7.82, 2.22, 5.06, 3.65,
        ["FM ID / Mod", "Lifecycle & Failure Mode", "Pre", "Post"],
        [
            ["FM-06 (M04)", "L2: Key leak / desk copying", "504", "2"],
            ["FM-13 (M12)", "L3: Clock spoof / lost CBT state", "441", "3"],
            ["FM-07 (M04)", "L2: False negative short answer", "392", "2"],
            ["FM-09 (M01)", "L1: Auth crash / logout bfcache", "336", "3"],
            ["FM-11 (M09)", "L3: Tenant leak / dup orgs", "336", "3"],
            ["FM-14 (M10)", "L3: Webhook replay / CBT bypass", "336", "3"],
            ["FM-12 (M11)", "L3: Paper edit / CSV dup roll", "324", "3"],
            ["FM-18 (M13)", "L3: Unaudited intervene / early key", "315", "3"],
        ],
        col_widths=[1.15, 2.65, 0.63, 0.63],
        font_size=8.6,
    )
    add_rect(s10, 7.82, 5.98, 5.06, 0.96, C_PALE_G, line_color=C_ACCENT_E, rounded=True)
    add_textbox(
        s10, 7.96, 6.06, 4.80, 0.80,
        "Workbook: tqm/BBAT104_FMEA_Module_Risk_Matrix_[AU-24-5271].xlsx\nMaps every failure mode to exact Python modules, SIPOC stages & verification tests.",
        font_size=9.2, bold=True, color=C_TEXT, valign=MSO_ANCHOR.MIDDLE,
    )

    # ------------------------------------------------------------------
    # SLIDE 11: SIPOC PROCESS ARCHITECTURE & PRE-RELEASE QA DEFECT LOG
    # ------------------------------------------------------------------
    s11 = prs.slides.add_slide(blank_layout)
    add_header_chrome(s11, "Process Architecture (SIPOC) & Pre-Release QA Defect Governance", "ISO 9001 SIPOC & Internal QA Scope", 11)

    add_textbox(s11, 0.45, 1.04, 12.4, 0.30, "End-to-End 3-Lifecycle SIPOC Flow (tqm/sipoc.md)", font_size=12, bold=True, color=C_HEADER)
    add_table(
        s11, 0.45, 1.38, 12.433, 2.52,
        ["Lifecycle", "Supplier", "Input", "Core Process & Q06 Gateways", "Output", "Customer"],
        [
            ["L1: Authoring", "Instructor / Admin", "Titles, MCQs, 3 Modes", "Bcrypt Auth → Pydantic Collapse → Search-Before-Add 409 → func.lower() DB", "Deduplicated Quiz Bank", "Teacher & Learners"],
            ["L2: Classroom", "Teacher / Student", "PIN, Roll No., Responses", "/join Roll Modal → uq_session_participant → Strip Keys & Shuffle → Normalized Grade", "Instant Scorecard / Streaks", "Students & Faculty"],
            ["L3: SaaS & CBT", "Super Admin / Ctrl / Proctor", "KYB, CSV Roster, UTC Window", "KYB Verify → CSV Dry-Run + Paper Lock → 5-State UPSERT + Proctor → Official Publish", "Admit Cards, Audit & PDF", "Examinees & Auditors"],
        ],
        col_widths=[1.35, 1.75, 1.95, 3.85, 1.85, 1.683],
        font_size=8.8,
    )

    # Bottom Left: Pre-Release QA Defect Summary (DEF-001 to DEF-026)
    add_textbox(s11, 0.45, 4.06, 6.4, 0.30, "Pre-Release Internal QA Defect Log (DEF-001–DEF-026 — 0 Open)", font_size=11.5, bold=True, color=C_HEADER)
    add_table(
        s11, 0.45, 4.38, 6.45, 2.56,
        ["QA Defect Category", "Logged IDs", "Count", "Status"],
        [
            ["UI / Real-Time & Ergonomics", "DEF-010, 014, 015, 017, 018, 022, 023, 025", "8 (31%)", "Closed"],
            ["Multi-Tenancy & Isolation", "DEF-011, DEF-012, DEF-021, DEF-024", "4 (15%)", "Closed"],
            ["Validation & Contracts", "DEF-004, 006, 013 + 003, 005, 008", "6 (23%)", "Closed"],
            ["HTTP Caching, CSP & Assets", "DEF-009, DEF-020, DEF-026", "3 (12%)", "Closed"],
            ["Game / State / Deps / DB / Sandbox", "DEF-019, 016, 002, 001, 007", "5 (19%)", "Closed"],
        ],
        col_widths=[2.45, 2.25, 0.90, 0.85],
        font_size=8.8,
    )

    # Bottom Right: Methodological Honesty Callout (Pre-Release QA vs Real-World Field)
    add_rect(s11, 7.10, 4.08, 5.78, 2.86, C_WHITE, line_color=C_ACCENT_C, line_pt=1.5, rounded=True)
    add_rect(s11, 7.10, 4.08, 5.78, 0.46, C_ACCENT_C)
    add_textbox(s11, 7.24, 4.12, 5.50, 0.38, "Methodological Scope: Pre-Release QA vs. Field Testing", font_size=11, bold=True, color=C_WHITE, valign=MSO_ANCHOR.MIDDLE)
    add_bullets(
        s11, 7.24, 4.64, 5.50, 2.20,
        [
            ("No Fabricated User Data:", "Live-production field Pareto requires real-world deployment over time, so no external user complaint metrics are simulated or claimed."),
            ("Internal QA Documentation:", "tqm/pareto.md and tqm/fishbone.md are explicitly labeled Pre-Release Internal QA Defect Analysis (dev & browser QA DEF-001–DEF-026)."),
            ("Core Review 3–4 Focus:", "Evaluation relies on verified engineering artefacts: Stakeholder Excel, Module FMEA (RPN), HOQ/QFD & 188 passing QA checks."),
        ],
        font_size=9.5,
        lead_color=C_HEADER,
        space_after=6,
    )

    # ------------------------------------------------------------------
    # SLIDE 12: PDCA CYCLES & FULL VERIFICATION METRICS
    # ------------------------------------------------------------------
    s12 = prs.slides.add_slide(blank_layout)
    add_header_chrome(s12, "Deming PDCA Continuous Improvement & QA Verification (188 / 188)", "Verification & Release Readiness", 12)

    add_textbox(s12, 0.45, 1.04, 12.4, 0.30, "5 Iterative Kaizen Cycles (tqm/pdca.md)", font_size=12, bold=True, color=C_HEADER)
    cycles = [
        ("Cycle 1: Core DB", "6 tables, 4 Alembic\n29 unit tests", C_ACCENT_P),
        ("Cycle 2: Web Pivot", "FastAPI + Jinja2 SSR\nNo PySide6 install", C_ACCENT_C),
        ("Cycle 3: Learning", "Streaks, 3-Q Cooldown\nDraw w/o replacement", C_ACCENT_E),
        ("Cycle 4: Hardening", "CSP3, no-store cache\n99+26 QA • 20 DEFs", C_ACCENT_A),
        ("Cycle 5: v3.1 SaaS/CBT", "16 tables, 13 PG migs\nCBT/Diag + 26 DEFs", C_HEADER),
    ]
    for i, (ct, cb, cc) in enumerate(cycles):
        cx = 0.45 + i * 2.52
        add_rect(s12, cx, 1.38, 2.34, 1.25, C_WHITE, line_color=cc, line_pt=1.5, rounded=True)
        add_rect(s12, cx, 1.38, 2.34, 0.34, cc)
        add_textbox(s12, cx + 0.08, 1.40, 2.18, 0.30, ct, font_size=10, bold=True, color=C_WHITE, align=PP_ALIGN.CENTER)
        add_textbox(s12, cx + 0.10, 1.78, 2.14, 0.78, cb, font_size=9.3, color=C_TEXT, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)

    add_textbox(s12, 0.45, 2.78, 12.4, 0.30, "Verified Quality Gates & Cross-Database Parity", font_size=12, bold=True, color=C_HEADER)
    add_table(
        s12, 0.45, 3.12, 12.433, 3.78,
        ["Verification Suite", "Scope Verified", "Observed Result"],
        [
            ["Automated Suite (pytest tests/ -v)", "16 test modules: API (15), Auth (14), DB (6), Diag (5), INR (5), Game (22), Grading (5), Pages (30), Svc (7), Sess (12), Phase 2–6 (31)", "152 / 152 Passed (100%)"],
            ["Live Browser QA (manual-test-plan.md)", "Suites 1–12 (TC-MAN-01 to TC-MAN-36): Auth, Q06, Learning, SaaS, CSV, CBT, Proctor, Aliases, Diagnostics", "36 / 36 Passed (100%)"],
            ["PostgreSQL & SQLite Parity Gate", "alembic upgrade head --sql (postgres) across all 13 revisions; func.lower() indexes", "0 COLLATE NOCASE Errors"],
            ["CSP Level 3 & Cache Security Audit", "All 33 HTML templates scanned for inline JS handlers + scoped /docs CSP + HTTP no-store", "0 Inline CSP Violations"],
            ["TQM Excel & Visual Validation", "openpyxl formula validation & 300 DPI diagram inspection across Stakeholder, FMEA & HOQ", "0 Formula Errors"],
        ],
        col_widths=[3.25, 6.75, 2.433],
        font_size=9.5,
    )

    # ------------------------------------------------------------------
    # SLIDE 13: THANK YOU & LIVE DEMO CHEAT SHEET (DARK HERO)
    # ------------------------------------------------------------------
    s13 = prs.slides.add_slide(blank_layout)
    set_slide_bg(s13, C_DARK_HERO)
    add_rect(s13, 0, 0, 0.22, 7.5, C_ACCENT_E)
    add_textbox(s13, 0.75, 0.65, 11.8, 0.65, "Thank You — Ready for Reviews 3 & 4 Demonstration", font_size=32, bold=True, color=C_WHITE)
    add_textbox(
        s13, 0.75, 1.32, 11.8, 0.42,
        "Saksham Singh Saloni (Roll No. AU-24-5271)   •   BBAT104 Online Quiz System (QuizzUp v3.1)   •   Q06: Reduce Duplicate Entries",
        font_size=14, bold=True, color=C_ACCENT_C,
    )

    # Left: Deliverable Checklist
    add_rect(s13, 0.75, 2.02, 5.75, 4.55, C_HEADER, line_color=C_ACCENT_E, line_pt=1.5, rounded=True)
    add_textbox(s13, 0.98, 2.18, 5.30, 0.40, "Professor Notice Checklist (100% Complete)", font_size=14, bold=True, color=C_GOLD_TXT)
    add_bullets(
        s13, 0.98, 2.68, 5.30, 3.70,
        [
            ("Review 1–2 Audit Fixes:", "Incorporated (QuizzUp v3.0, qualified Q06, 1→N ERD)."),
            ("Working GitHub Repo:", "SakshamSinghSaloni/-BBAT104_TQM_-AU-24-5271- (78+ commits)."),
            ("Stakeholder Excel:", "tqm/BBAT104_Stakeholder_Analysis_[AU-24-5271].xlsx (25 rows)."),
            ("Module FMEA Excel:", "tqm/BBAT104_FMEA_Module_Risk_Matrix_[AU-24-5271].xlsx (5,830→56)."),
            ("House of Quality:", "tqm/BBAT104_House_of_Quality_HOQ_[AU-24-5271].xlsx & hoq_diagram.png."),
            ("QA Evidence:", "152 Pytest + 36 Manual = 188/188 Passing Checks."),
        ],
        font_size=10.5,
        lead_color=C_ACCENT_C,
        body_color=C_WHITE,
        space_after=8,
    )

    # Right: Live Demo Seeded Credentials
    add_rect(s13, 6.80, 2.02, 5.75, 4.55, C_HEADER, line_color=C_ACCENT_C, line_pt=1.5, rounded=True)
    add_textbox(s13, 7.02, 2.18, 5.30, 0.40, "Live Demo Reference (--demo-v3)", font_size=14, bold=True, color=C_ACCENT_C)
    add_bullets(
        s13, 7.02, 2.68, 5.30, 3.70,
        [
            ("Class Test (Baseline):", "teacher@university.edu / password123  |  PIN: TQM101"),
            ("Learning Mode:", "Student joins PIN: LRN101 on /join (streaks + powerups)"),
            ("Super Admin:", "superadmin@quizzup.io / supersecret123  (/super-admin)"),
            ("Institution Admin:", "admin@apex.edu / password123 (Apex Engineering Univ)"),
            ("Controller & Proctor:", "controller@apex.edu  |  proctor@apex.edu (password123)"),
            ("Scheduled Real CBT:", "PIN: CBT101  |  Admit Codes: ADM-CBT101-5271..5273"),
        ],
        font_size=10.5,
        lead_color=C_GOLD_TXT,
        body_color=C_WHITE,
        space_after=8,
    )

    prs.save(OUT_PPTX)
    print(f"Presentation saved: {OUT_PPTX}")

    # Automated Geometry & Bounds Sanity Check across all 13 slides
    max_w_emu = int(13.333 * 914400) + 5000
    max_h_emu = int(7.5 * 914400) + 5000
    oob = []
    for s_idx, sl in enumerate(prs.slides, 1):
        for sh in sl.shapes:
            if sh.left < -1000 or sh.top < -1000 or (sh.left + sh.width) > max_w_emu or (sh.top + sh.height) > max_h_emu:
                oob.append((s_idx, sh.name, sh.left / 914400, sh.top / 914400, sh.width / 914400, sh.height / 914400))
    print("Slides count:", len(prs.slides), "| Out-of-bounds shapes:", oob)
    return OUT_PPTX


if __name__ == "__main__":
    build_deck()
