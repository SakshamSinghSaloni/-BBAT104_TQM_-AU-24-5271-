"""
Generates the formatted BBAT104 TQM FMEA (Failure Mode and Effects Analysis) Excel Workbook
mapping every Failure Mode (FM-01 to FM-18) against individual Project Modules (M01 to M13)
and SIPOC Processes with live Excel RPN formulas and Module Risk Roll-Up charts.

Outputs:
  tqm/BBAT104_FMEA_Module_Risk_Matrix_[AU-24-5271].xlsx
"""

from __future__ import annotations

from pathlib import Path
from openpyxl import Workbook
from openpyxl.chart import BarChart, Reference
from openpyxl.styles import Alignment, Font, PatternFill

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
    COLOR_WHITE,
    COLOR_ZEBRA,
    apply_title_banner,
    auto_adjust_row_heights,
    configure_sheet_view,
    style_data_cell,
    style_header_row,
)

OUTPUT_FILE = Path(__file__).resolve().parent / "BBAT104_FMEA_Module_Risk_Matrix_[AU-24-5271].xlsx"

MODULES = [
    ("M01", "Instructor Authentication & Account Management"),
    ("M02", "Quiz & Question Bank Management"),
    ("M03", "Live Session & Participant Access Control"),
    ("M04", "Proctored Assessment & Auto-Grading Engine"),
    ("M05", "Learning Mode, Streaks & Spaced Powerup Engine"),
    ("M06", "Analytics, Leaderboards & Reports (MIS)"),
    ("M07", "Data Integrity, Security & Q06 Defense Architecture"),
    ("M08", "Quality Assurance, TQM Governance & Platform Ops"),
    ("M09", "Multi-Institutional Onboarding, Solo & RBAC"),
    ("M10", "Subscription Plans, Quotas & Super Admin"),
    ("M11", "CBT Roster, Scheduling, Admit Cards & Paper Lock"),
    ("M12", "Real CBT Runner (Timer, 5-State Palette, Autosave)"),
    ("M13", "Proctor Console & Controller Official Publish"),
]

# Tuple format:
# (fm_id, mod_id, mod_name, sipoc_process, code_refs, failure_mode, effect, cause_defect,
#  pre_s, pre_o, pre_d, controls, post_s, post_o, post_d, verification_evidence, owner)
FMEA_ROWS = [
    (
        "FM-01", "M02", "Quiz & Question Bank Management",
        "Lifecycle 1: Quiz Authoring",
        "backend/services/quiz_service.py, backend/models.py, backend/api/quizzes.py",
        "Duplicate quiz title created using spacing or casing variations",
        "Redundant assessments; instructors launch wrong version; student confusion",
        "Absence of canonical whitespace collapse and case-insensitive index (DEF-013)",
        6, 7, 6,
        "Tier 1: func.lower(title) tenant unique index; Tier 2: ' '.join(v.split()) collapse; Tier 3: Search-Before-Add HTTP 409",
        3, 1, 1,
        "test_api_q06_search_before_add_rejects_duplicate_quiz, test_quiz_creation_rejects_multi_space_and_casing_duplicates",
        "Engineering / M02",
    ),
    (
        "FM-02", "M02", "Quiz & Question Bank Management",
        "Lifecycle 1: Question Authoring",
        "backend/services/question_service.py, backend/repositories/question_repo.py",
        "Duplicate question prompt inserted inside the same quiz",
        "Skewed exam point totals; repeated questions waste candidate time",
        "Copy-paste duplicates differing in internal spaces or casing (DEF-013)",
        6, 6, 6,
        "Tier 1: Functional unique index (quiz_id, lower(question_text)); Tier 2: Whitespace collapse; Tier 3: Scoped Search-Before-Add (409)",
        3, 1, 1,
        "test_api_q06_search_before_add_rejects_duplicate_question, test_question_creation_rejects_multi_space_and_casing_duplicates",
        "Engineering / M02",
    ),
    (
        "FM-03", "M03", "Live Session & Participant Access Control",
        "Lifecycle 2: Ephemeral Student Room Join",
        "backend/services/session_service.py, frontend/routes/student_routes.py, frontend/templates/student/join.html",
        "Duplicate student enrollment with same Roll No. or Roll No. typo lock-out",
        "Student occupies multiple seats or enters wrong roll number irreversibly",
        "Impatient retries, multiple tabs, missing form state recovery (DEF-014)",
        8, 8, 5,
        "Tier 1: Composite uq_session_participant(session_id, student_identifier); Tier 3: Pre-join check (409); Tier 4: Poka-Yoke Roll No. modal & sticky form",
        4, 1, 1,
        "test_student_join_duplicate_rejected, test_join_form_duplicate_preserves_student_name_and_clears_id, TC-MAN-28",
        "Engineering / M03",
    ),
    (
        "FM-04", "M04", "Proctored Assessment & Auto-Grading Engine",
        "Lifecycle 2: Batch Assessment Submission",
        "backend/services/session_service.py, frontend/static/js/app.js",
        "Duplicate answer submission rows during network jitter or Back-button replay",
        "Inflated submission counts; integrity error crashes or leaderboard skew",
        "Double-clicking submit under latency without idempotency lock",
        7, 8, 6,
        "Tier 1: Composite uq_participant_question; Tier 3: Pre-submit guard (409); Tier 4: Client double-submit lock + confirmation modal",
        4, 1, 1,
        "test_duplicate_submission_rejected, test_submit_answers_and_auto_grading, TC-MAN-12",
        "Engineering / M04",
    ),
    (
        "FM-05", "M02", "Quiz & Question Bank Management",
        "Lifecycle 1: Question Item Configuration",
        "backend/models.py, frontend/templates/quizzes/questions.html, frontend/static/js/app.js",
        "Inconsistent MCQ options or answer key absent from option list",
        "Auto-grader evaluates items incorrectly or non-MCQ forms freeze",
        "Unvalidated option count/key or hidden HTML5 required inputs (DEF-004)",
        8, 6, 7,
        "Tier 2: Pydantic validator enforces 2-6 options & key membership (422); Dynamic JS field toggling in app.js",
        3, 1, 1,
        "test_api_q06_pre_add_validation_question_options, test_add_question_web_form, TC-MAN-06",
        "Engineering / M02",
    ),
    (
        "FM-06", "M04", "Proctored Assessment & Auto-Grading Engine",
        "Lifecycle 2: Secure Assessment Delivery",
        "backend/services/session_service.py, backend/services/game_service.py",
        "Academic compromise via network payload inspection or adjacent copying",
        "Students inspect browser DevTools for answer keys or copy neighbor option order",
        "API payload leaks correct_answer; static unshuffled option order",
        9, 7, 8,
        "Data Isolation Tier: Student question fetch strips correct_answer; deterministic seeded shuffle per (participant_id, question_id, attempt)",
        2, 1, 1,
        "test_get_session_questions_omits_answers, test_deterministic_option_shuffling, TC-MAN-10",
        "Governance / M04",
    ),
    (
        "FM-07", "M04", "Proctored Assessment & Auto-Grading Engine",
        "Lifecycle 2: Automated Objective Grading",
        "backend/services/grading_service.py, frontend/templates/student/take.html",
        "False negatives on casing/whitespace, valid synonyms (Ishikawa/Fishbone), or blocked skips",
        "Unfair zero scores on casing/whitespace/alias variants or blocked submission (DEF-017)",
        "Single-key binary comparison; static HTML5 required on optional responses",
        7, 8, 7,
        "Poka-Yoke Grading: .strip().casefold() normalization + multi-key accepted_answers_json (up to 10 short_answer aliases); blank items cleanly yield 0 pts",
        2, 1, 1,
        "test_short_answer_case_insensitivity, test_short_answer_multiple_accepted_aliases_and_whitespace, test_cbt_short_answer_alias_scoring_and_migration_twelve",
        "Engineering / M04",
    ),
    (
        "FM-08", "M02", "Quiz & Question Bank Management",
        "Lifecycle 1: Quiz / Question Deletion",
        "frontend/templates/partials/_confirm_modal.html, backend/db_models.py",
        "Accidental permanent deletion of live quiz or question bank",
        "Irreversible loss of active sessions, questions, and historical grades",
        "Unconfirmed single-click delete trigger or orphaned foreign keys",
        9, 6, 5,
        "Tier 4 Poka-Yoke: Secondary confirmation modal (data-confirm) blocks accidental clicks; SQL ON DELETE CASCADE cleans child rows",
        3, 1, 2,
        "test_foreign_key_cascade_deletion, test_api_delete_quiz, TC-MAN-07",
        "Engineering / M02",
    ),
    (
        "FM-09", "M01", "Instructor Authentication & Account Management",
        "Lifecycle 1: Instructor Signup, Auth & Logout",
        "backend/services/auth_service.py, backend/middleware/auth.py, backend/main.py",
        "Duplicate instructor signup, passlib auth crash, or post-logout bfcache leak",
        "Account collision crashes login (DEF-002) or Back-button exposes session (DEF-020)",
        "Deprecated passlib dependency; missing Cache-Control: no-store on HTML routes",
        8, 7, 6,
        "Tier 1/3: ix_users_email + 409 guard; native bcrypt; HTTP-only signed cookie; Cache-Control: no-store anti-bfcache middleware",
        3, 1, 1,
        "test_register_duplicate_email_rejected, test_html_and_static_cache_control_headers, TC-MAN-02",
        "Security / M01",
    ),
    (
        "FM-10", "M05", "Learning Mode, Streaks & Spaced Powerup Engine",
        "Lifecycle 2: Interactive Stepper & Spaced Retries",
        "backend/services/game_service.py, backend/services/session_service.py",
        "Duplicate powerup drops, powerup abuse in Class Test, or retry duplicate rows",
        "Score inflation, duplicate Submission rows, or late closed-room writes (DEF-016, DEF-019)",
        "Drawing with replacement; missing mode==learning gate; missing status==active gate",
        8, 6, 6,
        "USL MAX_POWERUPS=3; draw-without-replacement bag; 403 mode guard; 3-Q spaced cooldown; SQL UPDATE in place; active-status gate",
        3, 1, 1,
        "test_consecutive_streaks_award_distinct_powerups, test_second_chance_single_submission_update_q06, test_api_powerup_forbidden_in_assessment_mode",
        "Engineering / M05",
    ),
    (
        "FM-11", "M09", "Multi-Institutional Onboarding, Solo & RBAC",
        "Lifecycle 3: SaaS Tenant Onboarding & Invites",
        "backend/services/institution_service.py, backend/api/institutions.py",
        "Cross-organization data leaks, duplicate institutions, or stacked invite rows",
        "Staff views peer college exams; duplicate org splits roster; resend creates dup invites",
        "Unscoped quiz queries; unnormalized org names; unbounded invite inserts",
        8, 7, 6,
        "Q06 SaaS Isolation: Canonical org dedupe (409), consumer domain exclusion, token-rotating invites, UNIQUE(institution_id, lower(title)), require_roles RBAC",
        3, 1, 1,
        "test_register_institution_atomic_and_q06_canonical_dedupe, test_scoped_quiz_titles_across_institutions_and_isolation",
        "Platform / M09",
    ),
    (
        "FM-12", "M11", "CBT Roster, Scheduling, Admit Cards & Paper Lock",
        "Lifecycle 3: Real CBT Scheduling & CSV Import",
        "backend/services/cbt_service.py, frontend/routes/controller_routes.py",
        "Mid-exam paper edits or duplicate candidate roll numbers in CSV imports",
        "Examinees see inconsistent questions; duplicate roll numbers corrupt hall tickets",
        "Missing paper_locked guard on QuestionService; direct CSV insert without preview",
        9, 6, 6,
        "Paper Lock & CSV Q06: Auto paper_locked=True blocks edits (409); pre-commit CSV dry-run validator + uq_cbt_session_user/roll + unique Admit Codes",
        3, 1, 1,
        "test_pre_exam_paper_lock_blocks_mutations_across_api_and_ssr, test_bulk_csv_q06_dry_run_preview_and_atomic_commit_multi_org_reuse",
        "Controller / M11",
    ),
    (
        "FM-13", "M12", "Real CBT Runner (Timer, 5-State Palette, Autosave)",
        "Lifecycle 3: High-Stakes CBT Execution & Resume",
        "backend/services/cbt_service.py, frontend/static/js/app.js, frontend/templates/cbt/take.html",
        "Client clock manipulation or lost candidate answers on network/browser reload",
        "Candidates gain extra exam time or lose saved progress on disconnect",
        "Client-only timer; absence of idempotent server draft buffer",
        9, 7, 7,
        "UTC Timer & Draft Buffer: Server min(server_deadline_utc, scheduled_end_utc) + 5s grace cutoff; cbt_responses UPSERT (uq_cbt_participant_question); single-Participant resume",
        3, 1, 1,
        "test_cbt_five_state_autosave_resume_and_deterministic_options, test_timer_expiry_grace_window_and_auto_finalization",
        "Engineering / M12",
    ),
    (
        "FM-14", "M10", "Subscription Plans, Quotas & Super Admin",
        "Lifecycle 3: Billing Webhooks & KYB Eligibility",
        "backend/services/quota_service.py, backend/services/super_admin_service.py",
        "Webhook replay plan escalation, quota bypass, or unverified CBT launch",
        "Replayed webhooks trigger duplicate billing; unverified org runs Real CBT",
        "Missing webhook idempotency key; single-key CBT check; exposed role fields",
        8, 6, 7,
        "Two-Key & Idempotency: UNIQUE(audit_logs.idempotency_key); PlanQuotaService hard caps (402/403); KYB verified + allow_cbt_mode gate; CLI-only super_admin",
        3, 1, 1,
        "test_super_admin_rbac_kyb_suspension_plan_allocation_and_cbt_gate, test_billing_webhook_q06_idempotency_and_signature_validation",
        "Billing Ops / M10",
    ),
    (
        "FM-15", "M06", "Analytics, Leaderboards & Reports (MIS)",
        "Lifecycle 1/2/3: Live Monitoring & Diagnostic Reporting",
        "backend/services/session_service.py, backend/services/diagnostic_service.py, frontend/routes/teacher_routes.py",
        "Dashboard/Profile drift (DEF-012), stale session stats, or noisy unstructured diagnostic walls",
        "Conflicting KPIs across screens, missed submits (DEF-015), or unreadable PDF/web trouble lists",
        "Fragmented KPI queries; static SSR analytics; unaligned text dumps in diagnostic exports",
        6, 7, 6,
        "SSOT & Diagnostics: SessionService.get_instructor_stats(); 4s live polling; DiagnosticService (<50%/50-74%/>=75%) Pareto breakdown + clickable cross-filters + atomic PDF blocks",
        2, 1, 1,
        "test_dashboard_and_profile_stats_consistency_with_activity, test_classroom_diagnostics_api_ssr_exports_and_tenant_isolation",
        "Engineering / M06",
    ),
    (
        "FM-16", "M07", "Data Integrity, Security & Q06 Defense Architecture",
        "Cross-Cutting: Security, CSP & Asset Caching",
        "backend/main.py, backend/config.py, backend/middleware/rate_limit.py",
        "Inline XSS/CSP violations, stale JS cache breaks, rate abuse, or weak prod secret",
        "Stale client script breaks UI controls (DEF-009) or weak default SECRET_KEY in prod",
        "Missing static revalidation, unthrottled auth endpoints, unvalidated startup secret",
        8, 6, 6,
        "Security Hardening: Strict CSP Level 3 (0 inline handlers across 33 templates + scoped /docs CSP); static no-cache; auth/autosave 429 rate limits; prod SECRET_KEY >=32 check",
        3, 1, 1,
        "test_security_hardening_csp_headers_rate_limiting_and_prod_secret_check, test_docs_routes_use_scoped_csp_while_app_keeps_strict_csp, TC-MAN-25",
        "Security / M07",
    ),
    (
        "FM-17", "M08", "Quality Assurance, TQM Governance & Platform Ops",
        "Cross-Cutting: Persistence & Migration Ops",
        "backend/database.py, backend/db_models.py, alembic/versions/",
        "SQLite concurrent write lock or PostgreSQL COLLATE NOCASE migration failure",
        "Exam submissions throw database locked (DEF-001) or PG deploy aborts on NOCASE",
        "Default thread restrictions; SQLite-specific collation syntax in DDL",
        8, 6, 6,
        "Cross-DB Parity: SQLite WAL + check_same_thread=False; dialect-safe func.lower() indexes across 13 Alembic revisions verified via PG --sql DDL",
        3, 1, 1,
        "test_postgresql_dialect_parity_and_alembic_migration_ten, test_alembic_migration_thirteen_topic_and_pg_parity",
        "Platform Ops / M08",
    ),
    (
        "FM-18", "M13", "Proctor Console & Controller Official Publish",
        "Lifecycle 3: Live Proctoring & Result Release",
        "backend/services/cbt_service.py, frontend/routes/controller_routes.py, backend/utils/pdf_export.py",
        "Unaudited proctor time/force-submit interventions or premature CBT result leak",
        "Disputes over unexplained timer changes or answer keys exposed pre-moderation",
        "Unlogged proctor overrides; auto-redirecting CBT candidates straight to graded breakdown",
        9, 5, 7,
        "Delayed Publish & Audit Trail: Concealed /submitted page until results_published=True (403 prior); Poka-Yoke confirm + mandatory AuditLog for warnings/extensions/force-submit/publish + CSV/PDF export",
        3, 1, 1,
        "test_full_e2e_cbt_dress_rehearsal_proctor_publish_and_exports, test_double_submit_idempotency_delayed_result_privacy_and_legacy_route_block",
        "Proctor/Ctrl / M13",
    ),
]


def build_fmea_workbook(out_path: Path = OUTPUT_FILE) -> Path:
    wb = Workbook()

    # Sheet 1: FMEA Master Matrix (Mapped to Modules & Processes)
    ws_fmea = wb.active
    ws_fmea.title = "FMEA_Master_Matrix"
    headers = [
        "FM ID",
        "Module ID",
        "Project Module Name",
        "SIPOC Process / Workflow",
        "Codebase Files & Routes",
        "Potential Failure Mode",
        "Potential Effect of Failure",
        "Potential Cause / Defect ID",
        "Pre S",
        "Pre O",
        "Pre D",
        "Pre RPN",
        "Baseline Risk Tier",
        "Implemented 4-Tier Q06 & Poka-Yoke Controls",
        "Post S",
        "Post O",
        "Post D",
        "Post RPN",
        "RPN Reduction (%)",
        "Verification Evidence",
        "Owner",
    ]
    widths = [8, 10, 26, 22, 28, 30, 28, 28, 7, 7, 7, 10, 14, 42, 7, 7, 7, 10, 14, 32, 16]
    apply_title_banner(
        ws_fmea,
        len(headers),
        "BBAT104 TQM — Module- & Process-Mapped FMEA Matrix with Live RPN Calculations (QuizzUp v3.0)",
        "Candidate: Saksham Singh Saloni (AU-24-5271) | Standard: AIAG & VDA FMEA | Formula: RPN = S x O x D | Coverage: All 13 Modules (M01–M13)",
    )
    style_header_row(ws_fmea, 4, headers, widths)

    for idx, row in enumerate(FMEA_ROWS, start=5):
        (
            fm_id, mod_id, mod_name, proc, code_refs, fmode, eff, cause,
            ps, po, pd, ctrls, as_, ao, ad, verif, owner
        ) = row
        bg = COLOR_WHITE if idx % 2 == 1 else COLOR_ZEBRA
        vals = [
            fm_id, mod_id, mod_name, proc, code_refs, fmode, eff, cause,
            ps, po, pd,
            f"=I{idx}*J{idx}*K{idx}",
            f'=IF(L{idx}>=350,"Critical",IF(L{idx}>=250,"High","Medium"))',
            ctrls,
            as_, ao, ad,
            f"=O{idx}*P{idx}*Q{idx}",
            f"=(L{idx}-R{idx})/L{idx}",
            verif, owner,
        ]
        for c_idx, val in enumerate(vals, start=1):
            cell = ws_fmea.cell(row=idx, column=c_idx, value=val)
            if c_idx in (1, 2):
                style_data_cell(cell, bold=True, center=True, bg_hex=bg)
            elif c_idx in (9, 10, 11, 15, 16, 17):
                style_data_cell(cell, center=True, bg_hex=bg, num_format="0")
            elif c_idx == 12:
                pre_rpn = ps * po * pd
                style_data_cell(
                    cell,
                    bold=True,
                    center=True,
                    bg_hex=COLOR_RED_BG if pre_rpn >= 350 else COLOR_AMBER_BG,
                    fg_hex=COLOR_RED_FG if pre_rpn >= 350 else COLOR_AMBER_FG,
                    num_format="#,##0",
                )
            elif c_idx == 13:
                pre_rpn = ps * po * pd
                style_data_cell(
                    cell,
                    bold=True,
                    center=True,
                    bg_hex=COLOR_RED_BG if pre_rpn >= 350 else COLOR_AMBER_BG,
                    fg_hex=COLOR_RED_FG if pre_rpn >= 350 else COLOR_AMBER_FG,
                )
            elif c_idx == 18:
                style_data_cell(
                    cell, bold=True, center=True, bg_hex=COLOR_GREEN_BG, fg_hex=COLOR_GREEN_FG, num_format="#,##0"
                )
            elif c_idx == 19:
                style_data_cell(
                    cell, bold=True, center=True, bg_hex=COLOR_CYAN_BG, fg_hex=COLOR_CYAN_FG, num_format="0.0%"
                )
            else:
                style_data_cell(cell, bold=(c_idx == 6), bg_hex=bg)

    end_fmea_row = 4 + len(FMEA_ROWS)
    tot_row = end_fmea_row + 1
    ws_fmea.row_dimensions[tot_row].height = 24
    for c_idx in range(1, len(headers) + 1):
        c = ws_fmea.cell(row=tot_row, column=c_idx)
        c.fill = PatternFill("solid", fgColor=COLOR_HEADER)
        c.font = Font(name="Calibri", size=10, bold=True, color=COLOR_WHITE)
        c.border = CELL_BORDER
        c.alignment = Alignment(horizontal="center", vertical="center")
    ws_fmea.cell(row=tot_row, column=1, value="TOTAL")
    ws_fmea.cell(row=tot_row, column=6, value=f'=COUNTA(A5:A{end_fmea_row})&" Failure Modes Across M01–M13"')
    ws_fmea.cell(row=tot_row, column=12, value=f"=SUM(L5:L{end_fmea_row})").number_format = "#,##0"
    ws_fmea.cell(row=tot_row, column=18, value=f"=SUM(R5:R{end_fmea_row})").number_format = "#,##0"
    ws_fmea.cell(row=tot_row, column=19, value=f"=(L{tot_row}-R{tot_row})/L{tot_row}").number_format = "0.00%"

    auto_adjust_row_heights(ws_fmea, 5, end_fmea_row, widths)
    configure_sheet_view(ws_fmea, freeze_cell="D5", landscape=True)

    # Sheet 2: Module-to-Risk Roll-Up (Live SUMIF / COUNTIF / AVERAGEIF)
    ws_mod = wb.create_sheet("Module_Risk_Rollup")
    mod_headers = [
        "Module ID",
        "Project Module Name",
        "Mapped Failure Modes",
        "Baseline Total Pre-RPN",
        "Post-Mitigation Total RPN",
        "Avg Pre-RPN",
        "Avg Post-RPN",
        "Module Risk Reduction (%)",
    ]
    mod_widths = [12, 42, 18, 20, 22, 14, 14, 22]
    apply_title_banner(
        ws_mod,
        len(mod_headers),
        "BBAT104 TQM — Project Module Risk Roll-Up & Mitigation Chart (M01–M13)",
        "Aggregated directly via SUMIF / COUNTIF / AVERAGEIF formulas from FMEA_Master_Matrix",
    )
    style_header_row(ws_mod, 4, mod_headers, mod_widths)

    for idx, (mid, mname) in enumerate(MODULES, start=5):
        bg = COLOR_WHITE if idx % 2 == 1 else COLOR_ZEBRA
        vals = [
            mid,
            mname,
            f"=COUNTIF(FMEA_Master_Matrix!$B$5:$B${end_fmea_row},A{idx})",
            f"=SUMIF(FMEA_Master_Matrix!$B$5:$B${end_fmea_row},A{idx},FMEA_Master_Matrix!$L$5:$L${end_fmea_row})",
            f"=SUMIF(FMEA_Master_Matrix!$B$5:$B${end_fmea_row},A{idx},FMEA_Master_Matrix!$R$5:$R${end_fmea_row})",
            f"=AVERAGEIF(FMEA_Master_Matrix!$B$5:$B${end_fmea_row},A{idx},FMEA_Master_Matrix!$L$5:$L${end_fmea_row})",
            f"=AVERAGEIF(FMEA_Master_Matrix!$B$5:$B${end_fmea_row},A{idx},FMEA_Master_Matrix!$R$5:$R${end_fmea_row})",
            f"=IF(D{idx}>0,(D{idx}-E{idx})/D{idx},0)",
        ]
        for c_idx, val in enumerate(vals, start=1):
            cell = ws_mod.cell(row=idx, column=c_idx, value=val)
            fmt = None
            if c_idx in (3, 4, 5):
                fmt = "#,##0"
            elif c_idx in (6, 7):
                fmt = "0.0"
            elif c_idx == 8:
                fmt = "0.00%"
            style_data_cell(
                cell,
                bold=(c_idx in (1, 4, 5, 8)),
                center=(c_idx != 2),
                bg_hex=COLOR_GREEN_BG if c_idx == 5 else (COLOR_CYAN_BG if c_idx == 8 else bg),
                fg_hex=COLOR_GREEN_FG if c_idx == 5 else (COLOR_CYAN_FG if c_idx == 8 else "0F172A"),
                num_format=fmt,
            )

    end_mod_row = 4 + len(MODULES)
    mod_tot_row = end_mod_row + 1
    ws_mod.row_dimensions[mod_tot_row].height = 24
    tot_vals = [
        "ALL",
        "All 13 Project Modules (M01–M13)",
        f"=SUM(C5:C{end_mod_row})",
        f"=SUM(D5:D{end_mod_row})",
        f"=SUM(E5:E{end_mod_row})",
        f"=AVERAGE(F5:F{end_mod_row})",
        f"=AVERAGE(G5:G{end_mod_row})",
        f"=(D{mod_tot_row}-E{mod_tot_row})/D{mod_tot_row}",
    ]
    for c_idx, val in enumerate(tot_vals, start=1):
        c = ws_mod.cell(row=mod_tot_row, column=c_idx, value=val)
        c.fill = PatternFill("solid", fgColor=COLOR_HEADER)
        c.font = Font(name="Calibri", size=10, bold=True, color=COLOR_WHITE)
        c.border = CELL_BORDER
        c.alignment = Alignment(horizontal="center" if c_idx != 2 else "left", vertical="center")
        if c_idx in (3, 4, 5):
            c.number_format = "#,##0"
        elif c_idx in (6, 7):
            c.number_format = "0.0"
        elif c_idx == 8:
            c.number_format = "0.00%"

    auto_adjust_row_heights(ws_mod, 5, end_mod_row, mod_widths, min_height=22)
    configure_sheet_view(ws_mod, freeze_cell="C5", landscape=True)

    # Embedded Bar Chart: Baseline Pre-RPN vs Post-Mitigation RPN by Module
    chart = BarChart()
    chart.type = "col"
    chart.style = 10
    chart.title = "Pre- vs. Post-Mitigation RPN Risk Exposure Across Modules (M01–M13)"
    chart.y_axis.title = "Total RPN"
    chart.x_axis.title = "Project Module"
    data_ref = Reference(ws_mod, min_col=4, min_row=4, max_col=5, max_row=end_mod_row)
    cats_ref = Reference(ws_mod, min_col=1, min_row=5, max_row=end_mod_row)
    chart.add_data(data_ref, titles_from_data=True)
    chart.set_categories(cats_ref)
    chart.width = 22
    chart.height = 12
    ws_mod.add_chart(chart, f"A{mod_tot_row + 2}")

    # Sheet 3: AIAG / VDA Scoring Scales (S, O, D)
    ws_sod = wb.create_sheet("SOD_Scoring_Criteria")
    sod_headers = ["Score Range", "Severity (S)", "Occurrence (O)", "Detection (D)"]
    sod_widths = [14, 38, 38, 38]
    apply_title_banner(
        ws_sod,
        len(sod_headers),
        "BBAT104 TQM — AIAG & VDA FMEA 1–10 Evaluation Scales",
        "Scoring rubric used to compute Pre-Mitigation and Post-Mitigation Risk Priority Numbers (RPN = S x O x D)",
    )
    style_header_row(ws_sod, 4, sod_headers, sod_widths)
    sod_rows = [
        ("1", "None: Zero impact on assessment integrity or UX.", "Extremely Rare: < 1 in 100,000 operations.", "Almost Certain: Automated pytest CI + DB constraint catches 100%."),
        ("2–3", "Minor: Slight user friction; immediate recovery.", "Low: Rare edge case (1 in 10,000 operations).", "High: Integration tests & Search-Before-Add intercept early."),
        ("4–6", "Moderate: Operation fails; requires retry or manual action.", "Medium: Occasional occurrence (1 in 1,000 operations).", "Moderate: Caught during manual browser QA or code review."),
        ("7–8", "High: Core workflow blocked, duplicate record, or data drift.", "High: Frequent occurrence under normal classroom traffic.", "Low: Subtle bug; requires user report or concurrent load."),
        ("9–10", "Catastrophic: Exam compromise, data loss, or cross-tenant breach.", "Very High: Almost inevitable without automated Q06 guards.", "Undetectable: Silently corrupts production data unlogged."),
    ]
    for idx, row_vals in enumerate(sod_rows, start=5):
        bg = COLOR_WHITE if idx % 2 == 1 else COLOR_ZEBRA
        for c_idx, val in enumerate(row_vals, start=1):
            style_data_cell(ws_sod.cell(row=idx, column=c_idx, value=val), bold=(c_idx == 1), center=(c_idx == 1), bg_hex=bg)
    auto_adjust_row_heights(ws_sod, 5, 4 + len(sod_rows), sod_widths)
    configure_sheet_view(ws_sod, freeze_cell="A5", landscape=True)

    wb.save(out_path)
    print(f"FMEA workbook saved: {out_path}")
    return out_path


if __name__ == "__main__":
    build_fmea_workbook()
