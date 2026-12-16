"""
Generates the formatted BBAT104 TQM Stakeholder Analysis & Traceability Excel Workbook.

Outputs:
  tqm/BBAT104_Stakeholder_Analysis_[AU-24-5271].xlsx
Sheets:
  1. Module_Traceability_Matrix : 11-column Master Stakeholder-to-Module Matrix (Rows 1-25, M01-M13)
  2. Stakeholder_Register       : SH-01..SH-12 with Power/Interest scores & live Mendelow Quadrant formula
  3. VoS_CTQ_Flowdown           : VoS-01..VoS-33 translated to Drivers, CTQs, and SRS IDs
  4. Summary_Dashboard          : Live COUNTIF rollups + bar chart across Modules and Quadrants
"""

from __future__ import annotations

from pathlib import Path
from openpyxl import Workbook
from openpyxl.chart import BarChart, Reference
from openpyxl.styles import Font, PatternFill

from tqm.excel_styles import (
    COLOR_AMBER_BG,
    COLOR_AMBER_FG,
    COLOR_CYAN_BG,
    COLOR_CYAN_FG,
    COLOR_GREEN_BG,
    COLOR_GREEN_FG,
    COLOR_HEADER,
    COLOR_SECTION,
    COLOR_WHITE,
    COLOR_ZEBRA,
    apply_title_banner,
    auto_adjust_row_heights,
    configure_sheet_view,
    style_data_cell,
    style_header_row,
)

OUTPUT_FILE = Path(__file__).resolve().parent / "BBAT104_Stakeholder_Analysis_[AU-24-5271].xlsx"

STAKEHOLDERS = [
    ("SH-01", "Teacher / Instructor (incl. Solo Tutors)", "Primary User (Internal Customer)", "Auth & profile management, quiz & question authoring, 3-mode setup, live class sessions, analytics & leaderboards", 4, 5, "High", "Keep actively engaged; frictionless authoring, Q06 HTTP 409 guards, and tenant isolation"),
    ("SH-02", "Learner / Class Student (PIN Join)", "Primary User (External Customer)", "Zero-account PIN join with Roll No. confirmation modal, Class Test & Learning Mode runner, streaks, powerups, scorecards", 3, 5, "High", "Zero-install mobile/desktop UI, Poka-Yoke Roll No. modal, double-submit lock, fair normalized grading"),
    ("SH-03", "Quality Manager / QA Lead", "Quality Governance & Release Gatekeeper", "TQM pipeline rigor (HOQ, FMEA, SIPOC, Pre-Release QA Pareto/Fishbone, PDCA), defect register, automated & manual QA gates", 5, 5, "High", "Enforce 100% pass gates (152 automated + 36 manual checks), live module FMEA & CTQ traceability"),
    ("SH-04", "Institution / Assessment Governance", "Organizational Customer & Compliance", "Answer-key isolation, shuffled options, ISO 8601 audit timestamps, zero orphan deletes, institutional exam integrity", 5, 3, "Medium", "Guarantee ACID integrity, ON DELETE CASCADE rules, and audit logs across all evaluations"),
    ("SH-05", "Software Engineering Team", "Internal Maintainer", "Decoupled API -> Service -> Repository layers, Pydantic v2 ingress canonicalization, CSP Level 3 & anti-bfcache security", 4, 4, "High", "Strict boundary validation, zero SQL in services, CSP Level 3 JS consolidation, PG parity"),
    ("SH-06", "System Administrator / Platform Ops", "Support & Operations", "PostgreSQL/SQLite persistence, 13 Alembic migrations, WAL concurrency, rate limiting, production SECRET_KEY & /health probes", 3, 3, "Medium", "Reproducible Alembic DDL parity across SQLite/PostgreSQL and <50ms health monitoring"),
    ("SH-07", "Super Software Admin", "Platform Governance", "Institution KYB verification (unlocking Real CBT), tenant suspension/reactivation, plan overrides, global audit log inspection", 5, 4, "High", "CLI-only out-of-band provisioning, KYB two-key gate, immutable AuditLog trails"),
    ("SH-08", "Institution Admin", "Tenant Organizational Owner", "Institution signup, canonical org uniqueness, staff invites & join-code approval queue, workspace billing & quota monitoring", 4, 5, "High", "Canonical name/domain deduplication (409), token-rotating invites, live quota meters"),
    ("SH-09", "Exam Controller", "Institutional Assessment Authority", "CBT schedule windows, negative marking, Paper Lock, CSV roster Q06 dry-run import, Admit Cards, Official Publish & CSV/PDF exports", 5, 5, "High", "Pre-commit CSV duplicate preview, immutable paper_locked enforcement (409), controlled delayed publish"),
    ("SH-10", "Proctor / Invigilator", "Live Exam Operations", "Live candidate telemetry grid (online/stale/offline), tab/fullscreen/copy flags, warnings, audited time extension & force-submit", 4, 4, "High", "Non-invasive telemetry stream, audited interventions (AuditLog), cross-tenant 403 scoping"),
    ("SH-11", "CBT Candidate", "High-Stakes Verified Student", "Admit Code check-in inside UTC exam window, server countdown timer, NTA 5-state palette, autosave resume, published scorecard", 3, 5, "High", "Server-authoritative clock, zero lost responses across reloads, concealed scores until publish"),
    ("SH-12", "Billing / Finance Operations", "Commercial Platform Operations", "Subscription tiers (free_trial..enterprise), seat/quiz/concurrency limits, idempotent payment webhook reconciliation", 4, 3, "Medium", "Single subscription per tenant + UNIQUE(idempotency_key) preventing replay plan upgrades"),
]

# 11-column Master Stakeholder-to-Module & TQM Traceability Matrix (+ Release Baseline col 12)
TRACEABILITY_ROWS = [
    (1, "Teacher / Instructor (SH-01)", "Register an instructor account easily without creating duplicate accounts for the same email.", "Instructor signup, credential capture, email uniqueness verification", "M01 – Instructor Authentication & Account Management", "Registration (/auth/register, /api/auth/register), salted bcrypt hashing, cookie session, login_count flag", "Teacher", "FR-AUTH-01, FR-AUTH-02, FR-Q1, FR-Q2, FR-Q3", "User", "Unique index ix_users_email; trimmed/lowercased email validation; Search-Before-Add HTTP 409; min 6-char password", "Duplicate email registration rate: 0%; Signup validation accuracy: 100%", "v2.0 Verified"),
    (2, "Teacher / Instructor (SH-01)", "Sign in securely, update display identity, change passwords safely, and log out without stale session leaks.", "Login/logout lifecycle, profile viewing, credential & identity management", "M01 – Instructor Authentication & Account Management", "Login (/auth/login), logout (/auth/logout), /profile AJAX display name edit, password update, signed cookie auth", "Teacher", "FR-15, FR-AUTH-03, FR-Q2", "User", "Native bcrypt verification; tamper-proof itsdangerous cookie; blank-name rejection (422); Cache-Control: no-store anti-bfcache (DEF-020)", "Unauthorized access incidents: 0; Post-logout session leakage: 0", "v2.0 Verified"),
    (3, "Teacher / Instructor (SH-01)", "Create and edit quizzes with clear titles, descriptions, and 3 modes without title collisions.", "Quiz authoring, metadata editing, mode selection, workspace isolation", "M02 – Quiz & Question Bank Management", "Quiz library (/quizzes, /api/quizzes), quiz create/update, 3-mode radio (learning/class_test/cbt), creator & tenant scoping", "Teacher", "FR-01, FR-02, FR-03, FR-16, FR-MODE-01, FR-Q1..Q3", "Quiz, User, Institution", "Dialect-safe func.lower(title) unique index; multi-whitespace collapse (DEF-013); Search-Before-Add HTTP 409; tenant/owner 403 guard (DEF-011)", "Duplicate quiz title rate within tenant: 0%; HTTP 409 collision interception: 100%", "v2.0/v3.0 Verified"),
    (4, "Teacher / Instructor (SH-01)", "Add and edit MCQ, True/False, and Short Answer questions without duplicate prompts or invalid answer keys.", "Question bank authoring, option configuration, point weighting, topic tagging", "M02 – Quiz & Question Bank Management", "Question editor (/quizzes/{id}/questions, /api/questions), MCQ (2-6 options JSON), True/False, Short Answer (primary + up to 10 aliases), topic tag, points (1-100)", "Teacher", "FR-05, FR-06, FR-07, FR-12, FR-Q1, FR-Q2, FR-Q3", "Question, Quiz", "Case-insensitive functional uniqueness (quiz_id, lower(question_text)); Pydantic answer/alias/topic guards; dynamic JS toggle (DEF-004)", "Scoped duplicate question rate: 0%; Invalid MCQ answer-key defects: 0%", "v2.0/v3.1 Verified"),
    (5, "Teacher / Instructor (SH-01)", "Prevent accidental permanent loss of quizzes or question banks from a single misclick on delete.", "Destructive confirmation verification & cascading relational cleanup", "M02 – Quiz & Question Bank Management", "Quiz delete (DELETE /api/quizzes/{id}) & question delete (DELETE /api/questions/{id}) with interactive confirmation modal", "Teacher", "FR-04, FR-08, FR-Q4, NFR-01", "Quiz, Question, Session, Participant, Submission", "Client Poka-Yoke modal (_confirm_modal.html, data-confirm) intercepting all deletes; storage-level ON DELETE CASCADE", "Accidental deletion rate: 0%; Post-delete orphan record count: 0", "v2.0 Verified"),
    (6, "Teacher / Instructor (SH-01)", "Launch live sessions with readable, collision-free room codes and close sessions cleanly when testing ends.", "Live room creation, PIN generation, session status lifecycle control", "M03 – Live Session & Participant Access Control", "Launch session (/quizzes/{id}/sessions, /api/sessions), unambiguous 6-char code (no 0/O/1/I), End Session workflow", "Teacher", "FR-09, FR-Q1, FR-Q4", "Session, Quiz", "UNIQUE(session_code) index; 10-attempt collision-retry loop; Poka-Yoke end-session modal; status != active server guard (DEF-016)", "Session code collision rate: 0%; Post-close unauthorized submissions: 0", "v2.0 Verified"),
    (7, "Student / Participant (SH-02)", "Join live quizzes immediately with Name, Roll No., and PIN without registration friction or duplicate joins.", "Ephemeral student enrollment, room validation, Roll No. deduplication", "M03 – Live Session & Participant Access Control", "Student join portal (/join, /api/sessions/{code}/join), Roll No. uppercasing, closed-session eviction, sticky name recovery", "Student (Ephemeral)", "FR-10, FR-Q1, FR-Q2, FR-Q3", "Participant, Session", "Composite uq_session_participant (session_id, student_identifier); Search-Before-Add HTTP 409; sticky form recovery (DEF-014); Roll No. confirm modal", "Duplicate roll-number joins per session: 0%; Join error recovery accuracy: 100%", "v2.0/v3.0 Verified"),
    (8, "Student (SH-02) & Governance (SH-04)", "Take fair evaluations where answer keys cannot be inspected in network traffic and nearby screens show shuffled options.", "Secure assessment delivery, payload stripping, deterministic option shuffling", "M04 – Proctored Assessment & Auto-Grading Engine", "Quiz delivery (/session/{code}/take, /api/sessions/{code}/questions), answer omission, seeded shuffle per (participant, question, attempt)", "Student (Ephemeral)", "FR-16, NFR-03", "Question, Session, Participant", "Explicit server stripping of correct_answer; deterministic random.Random shuffle without extra DB rows; ended-session redirect", "Answer-key payload leaks: 0; FMEA FM-06 RPN reduction: 504 -> 2 (-99.6%)", "v2.0 Verified"),
    (9, "Student / Participant (SH-02)", "Submit answers without double-submit crashes on slow Wi-Fi and receive fair grading despite casing, whitespace, or synonyms.", "Batch quiz submission, duplicate block, automated objective & multi-alias grading", "M04 – Proctored Assessment & Auto-Grading Engine", "Batch submit (/session/{code}/submit), GradingService (MCQ/TF/Multi-Alias Short Answer), unanswered tolerance, submit confirm modal", "Student (Ephemeral)", "FR-11, FR-12, FR-Q1, FR-Q4, NFR-03", "Submission, Participant, Question", "Composite uq_participant_question; pre-submit 409 guard; JS double-submit lock + confirm modal; .strip().casefold() + multi-alias matching", "Duplicate submission rate: 0%; Short-answer false negatives: 0%; Latency <100ms", "v2.0/v3.1 Verified"),
    (10, "Student / Participant (SH-02)", "View total score, percentage accuracy, and itemized correct/incorrect feedback right after finishing.", "Post-quiz scorecard compilation, rank & review presentation", "M04 – Proctored Assessment & Auto-Grading Engine", "Student results page (/session/{code}/results), score & accuracy summary, Learning Mode peak streak, itemized breakdown", "Student (Ephemeral)", "FR-13, FR-16", "Submission, Participant, Question, Session", "Read-only scoped scorecard validated against participant_id & session_code; blocked cleanly if session closed unstarted", "Scorecard render latency: <100ms; Grading arithmetic accuracy: 100%", "v2.0 Verified"),
    (11, "Student / Participant (SH-02)", "Practice interactively in Learning Mode with instant feedback, streaks, and capped powerups without score inflation.", "Step-by-step formative answering, streak progression, powerup drops", "M05 – Learning Mode, Streaks & Spaced Powerup Engine", "Interactive stepper (take.html, app.js), real-time POST /answer, 3-streak distinct powerup drops (50:50, Double Surge, Second Chance), audio toggle", "Student (Ephemeral)", "FR-16, FR-17", "Quiz, Participant (game_state_json), Submission, Question", "HTTP 403 block on powerups in class_test & cbt modes; USL MAX_POWERUPS=3; draw-without-replacement bag (DEF-019)", "Hard-cap violations: 0; Non-learning powerup leaks: 0%", "v2.0/v3.0 Verified"),
    (12, "Student / Participant (SH-02)", "Recover missed questions via spaced retry rather than instant guessing, while preserving single-submission DB integrity.", "Spaced retrieval cooldown tracking, distractor masking, 2x scoring, score update", "M05 – Learning Mode, Streaks & Spaced Powerup Engine", "50:50 distractor elimination, Double Surge 2x, Second Chance modal with 3-Q cooldown, attempt=2 reshuffle, Final Redemption Round", "Student (Ephemeral)", "FR-17, FR-Q1", "Participant (game_state_json), Submission, Question", "Cognitive Poka-Yoke cooldown (gap >= 3 Qs, HTTP 400 earlier); 50:50 preserves key; Second Chance executes SQL UPDATE in place (never INSERT)", "Duplicate Submission rows after retry: 0; Cooldown enforcement: 100%", "v2.0 Verified"),
    (13, "Teacher / Instructor (SH-01)", "Monitor live participants, view leaderboards, track retries, and inspect student/topic/question-type diagnostic Pareto reports.", "Real-time session monitoring, leaderboard ranking, item-wise & Student/Topic diagnostic analytics", "M06 – Analytics, Leaderboards & Reports (MIS)", "Session analytics & Assessment Diagnostic Reports (/sessions/{id}/results, /diagnostics, /controller/sessions/{id}/diagnostics), 4s polling (DEF-015), Pareto breakdowns", "Teacher", "FR-14, FR-16, FR-CTRL-02", "Session, Participant, Submission, Question", "Authenticated access guard; visibility-aware polling; division-by-zero guards; <50%/50-74%/>=75% rubric & CSV/block-paginated PDF exports", "Live telemetry sync: 100%; Item accuracy & diagnostic Pareto + CSV/PDF export: 100%", "v2.0/v3.1 Verified"),
    (14, "Teacher / Instructor (SH-01)", "Review consistent cumulative teaching metrics across dashboard and profile views scoped strictly to own quizzes.", "Instructor impact aggregation, cross-view dashboard & profile synchronization", "M06 – Analytics, Leaderboards & Reports (MIS)", "Dashboard (/dashboard) & Profile (/profile) 2x2 KPIs via SessionService.get_instructor_stats() SSOT", "Teacher", "FR-02, FR-14, FR-15", "User, Quiz, Session, Participant, Submission", "SSOT domain aggregation scoped by creator_id & institution_id (DEF-012), preventing cross-tenant metric leaks (DEF-011)", "Cross-view stat discrepancy: 0; Cross-tenant metric leaks: 0", "v2.0/v3.0 Verified"),
    (15, "Institution / Exam Governance (SH-04)", "Guarantee tamper-resistant grades, complete ISO timestamps, and zero orphaned assessment data across deletes.", "Institutional data governance, chronological auditing, cascade hygiene", "M07 – Data Integrity, Security & Q06 Defense Architecture", "ISO 8601 UTC audit timestamps across all 16 tables, cascading deletes, relational ACID constraints", "Institution / Governance", "NFR-01, NFR-02, FR-Q1", "All 16 ORM Entities", "PRAGMA foreign_keys=ON (SQLite) & PostgreSQL ON DELETE CASCADE; non-nullable timestamps; declarative UniqueConstraints", "Orphaned child records: 0; Timestamp audit completeness: 100%", "v2.0/v3.0 Verified"),
    (16, "Software Engineering Team (SH-05)", "Maintain a decoupled 3-tier codebase with strict boundary validation, CSP Level 3 compliance, rate limiting, and zero cache leaks.", "3-tier governance, boundary validation, security & static asset hardening", "M07 – Data Integrity, Security & Q06 Defense Architecture", "API -> Service -> Repository layering, Pydantic v2 models, CSP Level 3 app.js, rate_limit.py, STRICT_CSP_HEADER & prod SECRET_KEY guard", "Engineering / Maintainer", "NFR-04, NFR-12, FR-Q2..Q4", "All 16 ORM Entities", "Zero SQL in services; zero inline JS (33 templates, 0 violations); HTTP no-store anti-bfcache; 429 rate limiting; prod SECRET_KEY check", "CSP console violations: 0; Production secret leaks: 0; Cross-tier leaks: 0", "v2.0/v3.0 Verified"),
    (17, "Quality Manager / QA Lead (SH-03)", "Govern TQM risk controls and defect reduction using House of Quality, module-mapped FMEA, pre-release QA defect analytics, and PDCA.", "Quality governance, HOQ prioritization, FMEA mitigation, Pre-Release QA RCA & Kaizen", "M08 – Quality Assurance, TQM Governance & Platform Operations", "HOQ/QFD Excel+Diagram, Module FMEA Excel (18 modes), Pre-Release QA Pareto (26 defects) & 6M Fishbone, 5-Cycle PDCA, Stakeholder Excel", "Quality Manager", "SRS §1.3, SRS §7, NFR-08", "TQM Workbooks & Defect Log", "End-to-end traceability SH -> VoS -> HOQ -> SRS -> M01..M13 -> FMEA -> Test -> Defect; 5-Why RCA", "FMEA aggregate RPN drop: 99.04% (5,830 -> 56); Open critical defects: 0", "v3.1 Verified"),
    (18, "Quality Manager / QA Lead (SH-03)", "Confirm objectively through repeatable regression suites and browser QA checks that all Q06, SaaS, and CBT workflows pass 100%.", "Automated regression execution, JUnit XML reporting, browser QA sign-off", "M08 – Quality Assurance, TQM Governance & Platform Operations", "16 pytest suites (152 tests), JUnit XML artifact, 36-case manual/live browser plan (docs/manual-test-plan.md, docs/testing.md)", "QA Lead / Release Engineer", "NFR-08, FR-Q1..Q7, FR-MODE-01..CTRL-02", "Automated Suite & Manual Plan", "Isolated SQLite per-test engines, live Edge/Chromium walkthroughs across 188 total checks", "Automated pass rate: 100% (152/152); Manual pass rate: 100% (36/36)", "v3.1 Verified"),
    (19, "System Administrator / Platform Ops (SH-06)", "Run the platform reliably under concurrent load with cross-DB SQLite/PostgreSQL migrations, seeding, and health checks.", "DB provisioning, concurrent write handling, versioned DDL upgrades, monitoring", "M08 – Quality Assurance, TQM Governance & Platform Operations", "SQLAlchemy PostgreSQL/SQLite engine, 13 Alembic revisions (func.lower() indexes, INR currency, aliases & question topics), backend/seed.py, /health probes", "System Administrator", "NFR-05, NFR-06, NFR-07, NFR-10", "Alembic_Version & 16 ORM Tables", "check_same_thread=False + PG pooling; automated alembic upgrade head --sql parity (0 NOCASE); /health probes", "Migration failure rate: 0%; PG NOCASE errors: 0; Health latency: <50ms", "v3.1 Verified"),
    (20, "Learner / Class Student (SH-02)", "Confirm Roll No. in a pop-up before joining /join so typos don't waste a slot, while keeping class_test clean of powerups.", "Roll number confirmation Poka-Yoke, 3-mode separation, account-free PIN entry", "M03 / M04 – Live Session & Assessment Guardrails", "Roll No. Confirm Modal (#confirmModal on /join), QuizMode enum (learning|class_test|cbt), legacy 'assessment' alias", "Student (Ephemeral)", "FR-MODE-01, FR-Q4", "Quiz, Participant", "Intercepting Roll No. confirmation modal prior to POST /join; HTTP 403 rejecting powerups on class_test & cbt", "Join confirmation interception: 100%; Class-test powerup block: 100%", "v3.0 Verified"),
    (21, "Institution Admin (SH-08) & Solo Educator (SH-01)", "Register an institution or 1-seat Solo workspace, or join via invite/code without duplicate organizations or duplicate titles.", "Multi-org onboarding, Solo provisioning, invite token rotation, RBAC switching", "M09 – Multi-Institutional Onboarding, Solo Workspaces & RBAC", "/auth/register 3-tab flow, /auth/accept-invite, /auth/join-institution, /institution/members, HMAC workspace switcher", "Institution Admin / Instructor", "FR-INST-01..04, FR-Q5, NFR-09", "Institution, InstitutionMembership, InstitutionInvite, Quiz", "Canonical org name deduplication (409), consumer domain exclusion, token rotation on resend, UNIQUE(institution_id, lower(title)), require_roles RBAC", "Duplicate institution creation: 0%; Cross-tenant isolation: 100% (403/404)", "v3.0 Verified"),
    (22, "Super Admin (SH-07) & Billing Ops (SH-12)", "Enforce subscription seat/quiz/concurrency quotas, verify genuine institutions before Real CBT, and prevent webhook replay upgrades.", "KYB verification, quota enforcement, plan overrides, webhook reconciliation", "M10 – Subscription Plans, Quota Guard & Super Admin Console", "/super-admin console, /institution/billing quota meters, PlanQuotaService, SuperAdminService, manage_admin CLI", "Super Admin / Institution Admin", "FR-SUB-01..03, FR-Q6", "SubscriptionPlan, Subscription, AuditLog", "Two-key CBT gate (KYB verified + allow_cbt_mode); hard quota HTTP 402/403 caps; UNIQUE(audit_logs.idempotency_key); CLI-only super_admin", "Unauthorized CBT launches: 0; Duplicate webhook plan activations: 0", "v3.0 Verified"),
    (23, "Exam Controller (SH-09)", "Schedule CBT exam windows, lock papers against mid-exam edits, import CSV candidate rosters without duplicates, and issue Admit Cards.", "CBT exam scheduling, paper locking, Q06 CSV dry-run import, Admit Card generation", "M11 – CBT Candidate Roster, Scheduling, Admit Cards & Paper Lock", "/controller/cbt, /controller/sessions/{id}, /cbt/checkin, /cbt/admit-card/{code}, CSV preview & atomic commit", "Exam Controller / Institution Admin", "FR-CBT-01..03, FR-Q7", "CBTExamConfig, CBTRegistration, Session, Quiz", "Pre-commit CSV dry-run collision detector; paper_locked=True blocking edits (409); composite uq_cbt_session_user & uq_cbt_session_roll", "Duplicate CSV roster enrollments: 0%; Locked paper mutations: 0", "v3.0 Verified"),
    (24, "CBT Candidate (SH-11)", "Take timed CBT exams with NTA 5-state palette, survive browser reloads without losing answers, and view scores only after official release.", "Verified Admit Code exam check-in, server countdown, autosave/resume, delayed reveal", "M12 – Real CBT Exam Runner (Timer, 5-State Palette & Autosave)", "/cbt/{code}/take, PUT /api/cbt/.../response, /heartbeat, /submit, /cbt/{code}/submitted, /cbt/{code}/result", "CBT Candidate", "FR-CBT-04..06, FR-Q7, NFR-11", "CBTResponse, Participant, Submission, CBTExamConfig", "Authoritative server UTC timer + 5s grace cutoff; UNIQUE(participant_id, question_id) UPSERT; single-Participant resume; 403 pre-publish", "Lost responses on disconnect: 0; Pre-publish score leaks: 0", "v3.0 Verified"),
    (25, "Proctor (SH-10) & Exam Controller (SH-09)", "Monitor candidate tab/fullscreen/copy flags live, apply audited time extensions/force-submits, and publish official gradebooks/exports.", "Live browser-telemetry proctoring, audited moderation, official publish & exports", "M13 – Browser-Telemetry Proctor Console & Controller Publish", "/proctor, /proctor/sessions/{id}, warn/extend-time/force-submit, Controller publish modal & RFC-4180 CSV / PDF export", "Proctor / Exam Controller", "FR-PROCTOR-01..02, FR-CTRL-01..02", "ProctorEvent, AuditLog, CBTExamConfig", "Monotonic telemetry stream; Poka-Yoke confirmation & mandatory AuditLog reason for extensions/force-submit/publish; cross-tenant 403 scoping", "Unaudited intervention actions: 0; Pre-publish scorecard access: 0", "v3.0 Verified"),
]

VOS_ROWS = [
    ("VoS-01", "SH-01", "I don't want to accidentally create the same quiz twice when clicking save.", "Prevent duplicate quiz entries within tenant.", "Search-Before-Add + Canonical lower(title) Unique index.", "Title collision check (case-insensitive, multi-space collapsed); HTTP 409; 0 duplicate titles/tenant.", "FR-Q1, FR-Q3, FR-01, FR-03", "M02", "Verified (v3.0)"),
    ("VoS-02", "SH-01", "I shouldn't accidentally put the same question into a quiz multiple times.", "Prevent duplicate questions within a quiz.", "Scoped composite functional uniqueness on (quiz_id, lower(question_text)).", "Search before adding question; duplicate prompt inside same quiz rejected with HTTP 409.", "FR-Q1, FR-Q3, FR-05, FR-07", "M02", "Verified (v3.0)"),
    ("VoS-03", "SH-01", "If I misclick delete, my entire quiz shouldn't vanish without warning.", "Error-proofing against accidental deletion or session close.", "Poka-Yoke confirmation dialogs + cascade rules.", "100% of delete & session-end UI clicks intercepted by confirmation modal.", "FR-Q4, FR-04, FR-08, FR-09", "M02 / M03", "Verified (v2.0)"),
    ("VoS-04", "SH-01", "I need to see question counts and monitor live sessions without manual refreshing.", "Live session telemetry and tenant-isolated dashboards.", "Creator/tenant scoping + 4-second auto-polling sync.", "Scoped quiz counts; active sessions sync every 4s (visibility-aware).", "FR-02, FR-14", "M06", "Verified (v2.0)"),
    ("VoS-05", "SH-02", "My answer should count right even if I typed different casing, accidental spaces, or a valid synonym.", "Case-insensitive, whitespace-tolerant & alias-aware grading.", "Canonical normalization + multi-alias matching in GradingService.", "' '.join(...split()).casefold() across primary + up to 10 accepted_answers = 0% false negatives; blank answers score 0 pts.", "NFR-03, FR-12", "M04", "Verified (v3.1)"),
    ("VoS-06", "SH-02", "If my Wi-Fi jitters and I double-click submit, I shouldn't submit twice.", "Submission idempotency & sticky duplicate-join recovery.", "Composite UNIQUE constraints + JS submit lock + sticky SSR.", "1 participant per (session, id); 1 submission per (participant, question); name preserved on join collision.", "FR-Q1, FR-10, FR-11", "M03 / M04", "Verified (v2.0)"),
    ("VoS-07", "SH-02", "I want to see my score and which questions I got right as soon as I finish.", "Immediate, transparent performance breakdown.", "Automated result compilation & scorecard view.", "Scorecard with points, %, peak streak (if learning), and item review in <100ms.", "FR-13", "M04", "Verified (v2.0)"),
    ("VoS-08", "SH-03", "Maintain full end-to-end traceability from stakeholder voices through modules and tests.", "Process rigor and release auditability.", "11-column Stakeholder-to-Module Matrix + HOQ + FMEA module map.", "100% bidirectional traceability across SH -> VoS -> HOQ -> M01..M13 -> FMEA -> Tests.", "SRS §1.3, SRS §7", "M08", "Verified (v3.0)"),
    ("VoS-09", "SH-03", "Every discovered QA defect must be logged with reproducible steps and 5-Why root cause data.", "Internal QA defect analytics driving FMEA & pre-release Pareto.", "IEEE 829 QA Defect Register + Pre-Release Pareto & 6M Fishbone.", "26/26 logged internal dev/browser QA defects closed with 5-Whys RCA matching Pareto chart.", "NFR-08, defect-log.md", "M08", "Verified (v3.1)"),
    ("VoS-10", "SH-03", "Verify objectively before release that every Q06 defense and mode workflow passes 100%.", "Repeatable automated and browser release gating.", "Pytest regression suite + structured live browser checks.", "100% pass rate across 152 automated tests & 36 live browser checks (188 checks).", "FR-Q1..Q7, NFR-08", "M08", "Verified (v3.1)"),
    ("VoS-11", "SH-04", "Assessment data must stay consistent; deleting a quiz must leave zero orphans or leaked keys.", "Relational integrity and answer-key isolation.", "ON DELETE CASCADE FKs + server answer stripping + seeded shuffle.", "0 orphan rows after delete; 0 correct_answer leaks in student payloads; per-desk shuffled choices.", "NFR-01, FR-Q1, FR-16", "M04 / M07", "Verified (v2.0)"),
    ("VoS-12", "SH-04", "System timestamps must record exactly when quizzes, sessions, and submissions occur.", "Chronological institutional audit trail.", "ISO 8601 UTC timestamps across all ORM entities.", "100% of entities record non-nullable UTC created/started/joined/submitted timestamps.", "NFR-02", "M07", "Verified (v3.0)"),
    ("VoS-13", "SH-05", "Keep the codebase cleanly decoupled across layers and strictly compliant with CSP Level 3.", "Maintainable architecture & script security.", "API -> Service -> Repository + consolidated app.js + CSP headers.", "0 SQL in services; 33/33 templates pass strict CSP Level 3 (+ scoped /docs CSP) with 0 inline handlers.", "NFR-04, NFR-12", "M07", "Verified (v3.0)"),
    ("VoS-14", "SH-05", "Input validation should catch bad data at the boundary before hitting the database.", "Pre-add validation before DB queries.", "Pydantic v2 schema validators & multi-space collapsing.", "Whitespace-only payloads, bad MCQ bounds/keys rejected with 422 before DB call.", "FR-Q2", "M07", "Verified (v2.0)"),
    ("VoS-15", "SH-06", "Handle concurrent exam traffic cleanly without SQLite lock errors.", "Multi-user write concurrency & pooling.", "SQLite check_same_thread=False/WAL & PostgreSQL pooling.", "0 database lock timeouts across concurrent automated integration tests.", "NFR-05, ADR-002", "M08", "Verified (v2.0)"),
    ("VoS-16", "SH-06", "Database schema changes must be automated and reproducible across environments.", "Version-controlled DDL evolution.", "Alembic migration chain.", "13 sequential Alembic revisions applied cleanly via alembic upgrade head (0 manual prod SQL).", "NFR-06", "M08", "Verified (v3.0)"),
    ("VoS-17", "SH-06", "I need health endpoints and cache headers so uptime checks and static files stay fresh.", "Observability & cache control.", "/health probes + HTTP Cache-Control middleware.", "GET /health & /api/health return 200 JSON in <50ms; static assets revalidate cleanly.", "NFR-07", "M07 / M08", "Verified (v2.0)"),
    ("VoS-18", "SH-01", "Let instructors view consistent teaching stats and update profile/password safely.", "Profile management & unified SSOT KPIs.", "SessionService.get_instructor_stats() + AJAX profile/password APIs.", "Dashboard & Profile stats match 100%; blank name rejected (422); bcrypt password check.", "FR-15", "M01 / M06", "Verified (v2.0)"),
    ("VoS-19", "SH-01, SH-02", "Support both strict summative exams and interactive formative practice sessions.", "Mode governance separating summative from gamified practice.", "Quiz.mode taxonomy + mode guards.", "Learning vs. Class Test vs. Real CBT strictly enforced; non-learning modes block powerups (403).", "FR-16, FR-MODE-01", "M02 / M05", "Verified (v3.0)"),
    ("VoS-20", "SH-02", "Give me streaks and second-chance recovery in learning mode without duplicate submissions.", "Gamified recovery with Q06 submission lock.", "GameService (MAX_POWERUPS=3, distinct drops, 3-Q cooldown, SQL UPDATE).", "Distinct powerup drops without replacement; 3-Q gap cooldown; 0 duplicate Submission rows.", "FR-17, FR-Q1", "M05", "Verified (v2.0)"),
    ("VoS-21", "SH-01", "Keep accounts private across logouts on shared PCs and prevent duplicate signups.", "Secure auth & anti-bfcache logout protection.", "ix_users_email + bcrypt + Cache-Control: no-store middleware.", "Duplicate email blocked (409); Back button after logout revalidates via no-store.", "FR-AUTH-01..03", "M01", "Verified (v2.0)"),
    ("VoS-22", "SH-02", "Separate fun Learning quizzes from strict Class Tests, and confirm my Roll No. before joining.", "3-mode taxonomy + pre-submit Roll No. confirmation.", "/join #confirmModal + QuizMode enum.", "100% of /join submits paused for Roll No. confirmation; account-free entry preserved.", "FR-MODE-01, FR-Q4", "M03 / M04", "Verified (v3.0)"),
    ("VoS-23", "SH-08, SH-01", "Let colleges register an org, freelance tutors use Solo workspaces, and staff join via invite.", "Multi-tenant & Solo onboarding with org deduplication.", "Institution, InstitutionMembership, InstitutionInvite + Search-Before-Add.", "Canonical org duplicates blocked (409); invites rotate tokens; Solo 1-seat workspace auto-created.", "FR-INST-01..02, FR-Q5", "M09", "Verified (v3.0)"),
    ("VoS-24", "SH-01, SH-08", "Allow different colleges to use the same quiz title while isolating teachers across orgs.", "Tenant-scoped quiz uniqueness & multi-org switcher.", "UNIQUE(institution_id, lower(title)) + HMAC workspace cookie.", "0 cross-college title conflicts; 1 User login switches orgs cleanly with 403/404 isolation.", "FR-INST-03..04, NFR-09", "M09", "Verified (v3.0)"),
    ("VoS-25", "SH-07", "Verify genuine institutions (KYB) before allowing Real CBTs and suspend abusive tenants cleanly.", "Platform KYB gate & Super Admin control plane.", "/super-admin + verification_status + CLI super_admin.", "Unverified tenants allowed learning/class_test but blocked from CBT (403); zero self-promotion.", "FR-SUB-01, FR-Q6", "M10", "Verified (v3.0)"),
    ("VoS-26", "SH-12", "Enforce plan seat/quiz/concurrency limits and prevent duplicate billing charges on webhook retries.", "Quota enforcement & idempotent webhook processing.", "PlanQuotaService + AuditLog.idempotency_key UNIQUE.", "Plan quota breaches blocked (402/403); duplicate webhook keys execute 0 extra activations.", "FR-SUB-02..03, FR-Q6", "M10", "Verified (v3.0)"),
    ("VoS-27", "SH-09", "Upload candidate rosters via CSV, catch duplicate roll numbers before import, and issue Admit Cards.", "CSV dry-run Q06 deduplication + verified hall tickets.", "CBTService CSV preview/commit + CBTRegistration constraints.", "100% of CSV duplicate rolls/emails caught in dry-run; unique ADM-* Admit Codes issued.", "FR-CBT-01, FR-Q7", "M11", "Verified (v3.0)"),
    ("VoS-28", "SH-09", "Schedule strict UTC start/cutoff windows, negative marking, and lock papers mid-exam.", "Exam scheduling & immutable paper locking.", "CBTExamConfig + QuestionService paper_locked guard.", "Locked CBT papers reject edits/deletes with HTTP 409; out-of-window check-ins rejected (403).", "FR-CBT-02..03", "M11", "Verified (v3.0)"),
    ("VoS-29", "SH-11", "Enforce an authoritative server timer that auto-submits when time runs out.", "Tamper-proof UTC countdown & auto-finalization.", "min(server_deadline_utc, scheduled_end_utc) + 5s grace window.", "Server rejects late writes past grace period and auto-finalizes expired attempts cleanly.", "FR-CBT-04, NFR-11", "M12", "Verified (v3.0)"),
    ("VoS-30", "SH-11", "Provide an NTA 5-state palette with Save & Next / Review and restore all work on reconnect.", "Authentic CBT runner & continuous autosave resilience.", "cbt_responses UPSERT + idempotent Participant resume.", "100% of saved answers, palette badges, and remaining seconds restored on reload (0 dup rows).", "FR-CBT-05..06, FR-Q7", "M12", "Verified (v3.0)"),
    ("VoS-31", "SH-10", "Show live connection/tab/copy flags and keep an audit trail for extra time or force-submits.", "Non-invasive proctoring console & audited moderation.", "ProctorEvent telemetry + /proctor console + AuditLog.", "Live online/stale/offline states + flags displayed; 100% of warnings/extensions/force-ends logged.", "FR-PROCTOR-01..02", "M13", "Verified (v3.0)"),
    ("VoS-32", "SH-09, SH-11", "Hold Real CBT marks privately until Exam Controller publishes official scorecards and exports.", "Controlled delayed reveal & official CSV/PDF grade sheets.", "results_published gate + Controller publish & export routes.", "403 pre-publish scorecard block; post-publish unlocks negative-marked scores & CSV/PDF.", "FR-CTRL-01..02", "M13", "Verified (v3.0)"),
    ("VoS-33", "SH-06", "Case-insensitive uniqueness constraints must run identically on PostgreSQL and SQLite.", "Cross-database DDL portability.", "Dialect-safe func.lower() indexes replacing SQLite NOCASE.", "alembic upgrade head --sql emits valid PostgreSQL DDL with 0 NOCASE errors.", "NFR-10, NFR-12", "M07 / M08", "Verified (v3.0)"),
]


def build_stakeholder_workbook(out_path: Path = OUTPUT_FILE) -> Path:
    wb = Workbook()
    # Sheet 1: Primary 11-Column Master Stakeholder-to-Module Matrix (+ Release Baseline)
    ws_mat = wb.active
    ws_mat.title = "Module_Traceability_Matrix"
    mat_headers = [
        "No.",
        "Stakeholder / Actor",
        "Voice of Customer (VOC) – Requirements",
        "Business Processes / Activities",
        "Final Module Allocation",
        "Submodules / Functionalities",
        "Software User Role",
        "SRS / Functional Requirements",
        "Key Database Entities",
        "Controls / Poka-Yoke",
        "TQM KPI",
        "Release Baseline",
    ]
    mat_widths = [6, 24, 38, 28, 30, 38, 18, 22, 24, 42, 34, 15]
    apply_title_banner(
        ws_mat,
        len(mat_headers),
        "BBAT104 TQM — Master Stakeholder-to-Module & TQM Traceability Matrix (QuizzUp v3.1)",
        "Candidate: Saksham Singh Saloni (Roll No: AU-24-5271) | Quality Goal: Q06 (Reduce Duplicate Entries) | Scope: 25 Requirements across M01–M13",
    )
    style_header_row(ws_mat, 4, mat_headers, mat_widths)

    for idx, row in enumerate(TRACEABILITY_ROWS, start=5):
        bg = COLOR_WHITE if idx % 2 == 1 else COLOR_ZEBRA
        for c_idx, val in enumerate(row, start=1):
            cell = ws_mat.cell(row=idx, column=c_idx, value=val)
            if c_idx == 1:
                style_data_cell(cell, bold=True, center=True, bg_hex=bg)
            elif c_idx == 12:
                is_v3 = "v3.0" in str(val)
                style_data_cell(
                    cell,
                    bold=True,
                    center=True,
                    bg_hex=COLOR_CYAN_BG if is_v3 else COLOR_GREEN_BG,
                    fg_hex=COLOR_CYAN_FG if is_v3 else COLOR_GREEN_FG,
                )
            else:
                style_data_cell(cell, bold=(c_idx in (2, 5)), bg_hex=bg)

    end_mat_row = 4 + len(TRACEABILITY_ROWS)
    auto_adjust_row_heights(ws_mat, 5, end_mat_row, mat_widths)
    configure_sheet_view(ws_mat, freeze_cell="C5", landscape=True)

    # Sheet 2: Stakeholder Register & Mendelow Classification
    ws_reg = wb.create_sheet("Stakeholder_Register")
    reg_headers = [
        "Stakeholder ID",
        "Stakeholder / Role",
        "Category",
        "Primary System Scope",
        "Power (1-5)",
        "Interest (1-5)",
        "Mendelow Quadrant",
        "Q06 Relevance",
        "Engagement & Quality Strategy",
    ]
    reg_widths = [14, 28, 26, 44, 12, 12, 20, 14, 42]
    apply_title_banner(
        ws_reg,
        len(reg_headers),
        "BBAT104 TQM — Stakeholder Classification Register & Mendelow Grid (SH-01 to SH-12)",
        "Covers Core Stakeholders (SH-01–SH-06) and v3.0 SaaS & Real CBT Stakeholders (SH-07–SH-12)",
    )
    style_header_row(ws_reg, 4, reg_headers, reg_widths)

    for idx, st in enumerate(STAKEHOLDERS, start=5):
        bg = COLOR_WHITE if idx % 2 == 1 else COLOR_ZEBRA
        sh_id, role, cat, scope, pwr, intr, q06_rel, strat = st
        vals = [
            sh_id,
            role,
            cat,
            scope,
            pwr,
            intr,
            f'=IF(AND(E{idx}>=3,F{idx}>=3),"Manage Closely",IF(AND(E{idx}>=3,F{idx}<3),"Keep Satisfied",IF(AND(E{idx}<3,F{idx}>=3),"Keep Informed","Monitor")))',
            q06_rel,
            strat,
        ]
        for c_idx, v in enumerate(vals, start=1):
            cell = ws_reg.cell(row=idx, column=c_idx, value=v)
            if c_idx in (1, 5, 6):
                style_data_cell(cell, bold=(c_idx == 1), center=True, bg_hex=bg)
            elif c_idx == 7:
                style_data_cell(cell, bold=True, center=True, bg_hex=COLOR_SECTION)
            elif c_idx == 8:
                is_hi = q06_rel == "High"
                style_data_cell(
                    cell,
                    bold=True,
                    center=True,
                    bg_hex=COLOR_GREEN_BG if is_hi else COLOR_AMBER_BG,
                    fg_hex=COLOR_GREEN_FG if is_hi else COLOR_AMBER_FG,
                )
            else:
                style_data_cell(cell, bold=(c_idx == 2), bg_hex=bg)

    end_reg_row = 4 + len(STAKEHOLDERS)
    auto_adjust_row_heights(ws_reg, 5, end_reg_row, reg_widths)
    configure_sheet_view(ws_reg, freeze_cell="C5", landscape=True)

    # Sheet 3: VoS to CTQ Flowdown (VoS-01 to VoS-33)
    ws_vos = wb.create_sheet("VoS_CTQ_Flowdown")
    vos_headers = [
        "VoS ID",
        "Stakeholder",
        "Raw Voice Statement",
        "Interpreted Need",
        "Quality Driver",
        "CTQ Metric / Specification",
        "Target SRS ID",
        "Target Module",
        "Verification Status",
    ]
    vos_widths = [10, 14, 38, 28, 30, 40, 18, 13, 16]
    apply_title_banner(
        ws_vos,
        len(vos_headers),
        "BBAT104 TQM — Voice of the Stakeholder (VoS) & CTQ Flowdown (VoS-01 to VoS-33)",
        "Direct translation of stakeholder voices into measurable Critical-to-Quality specifications and SRS requirements",
    )
    style_header_row(ws_vos, 4, vos_headers, vos_widths)

    for idx, vr in enumerate(VOS_ROWS, start=5):
        bg = COLOR_WHITE if idx % 2 == 1 else COLOR_ZEBRA
        for c_idx, v in enumerate(vr, start=1):
            cell = ws_vos.cell(row=idx, column=c_idx, value=v)
            if c_idx in (1, 2, 8):
                style_data_cell(cell, bold=(c_idx == 1), center=True, bg_hex=bg)
            elif c_idx == 9:
                is_v3 = "v3.0" in str(v)
                style_data_cell(
                    cell,
                    bold=True,
                    center=True,
                    bg_hex=COLOR_CYAN_BG if is_v3 else COLOR_GREEN_BG,
                    fg_hex=COLOR_CYAN_FG if is_v3 else COLOR_GREEN_FG,
                )
            else:
                style_data_cell(cell, bg_hex=bg)

    end_vos_row = 4 + len(VOS_ROWS)
    auto_adjust_row_heights(ws_vos, 5, end_vos_row, vos_widths)
    configure_sheet_view(ws_vos, freeze_cell="C5", landscape=True)

    # Sheet 4: Summary Dashboard (Live COUNTIF formulas + Chart)
    ws_sum = wb.create_sheet("Summary_Dashboard")
    sum_widths = [14, 34, 20, 20, 24]
    apply_title_banner(
        ws_sum,
        5,
        "BBAT104 TQM — Stakeholder & Module Coverage Summary Dashboard",
        "Dynamic formula rollups driven from Stakeholder_Register, Module_Traceability_Matrix, and VoS_CTQ_Flowdown",
    )

    # Block A: KPI Summary
    style_header_row(ws_sum, 4, ["Metric", "Description", "Formula Count", "Source Sheet", "Compliance"], sum_widths)
    kpi_rows = [
        ("Stakeholders", "Total Distinct Stakeholder Roles (SH-01..SH-12)", f"=COUNTA(Stakeholder_Register!A5:A{end_reg_row})", "Stakeholder_Register", "100% Mapped"),
        ("Trace Rows", "Master Stakeholder-to-Module Traceability Rows", f"=COUNTA(Module_Traceability_Matrix!A5:A{end_mat_row})", "Module_Traceability_Matrix", "11-Col Complete"),
        ("VoS Voices", "Total Voice of Stakeholder CTQ Translations", f"=COUNTA(VoS_CTQ_Flowdown!A5:A{end_vos_row})", "VoS_CTQ_Flowdown", "VoS-01..VoS-33"),
        ("Verified", "Traceability Rows Verified in v2.0/v3.1 QA", f'=COUNTIF(Module_Traceability_Matrix!L5:L{end_mat_row},"*Verified*")', "Module_Traceability_Matrix", "100% Verified"),
    ]
    for offset, row_vals in enumerate(kpi_rows, start=5):
        for c_idx, v in enumerate(row_vals, start=1):
            cell = ws_sum.cell(row=offset, column=c_idx, value=v)
            style_data_cell(cell, bold=(c_idx in (1, 3)), center=(c_idx in (1, 3, 5)), bg_hex=COLOR_WHITE if offset % 2 else COLOR_ZEBRA)

    # Block B: Mendelow Quadrant Breakdown
    quad_hdr_row = 10
    style_header_row(ws_sum, quad_hdr_row, ["Quadrant", "Classification Meaning", "Stakeholder Count", "Share (%)", "Strategy"], sum_widths)
    quads = [
        ("Manage Closely", "High Power (>=3) & High Interest (>=3)", "Engage continuously; primary review & sprint focus"),
        ("Keep Satisfied", "High Power (>=3) & Lower Interest (<3)", "Maintain strict institutional audit & compliance guarantees"),
        ("Keep Informed", "Lower Power (<3) & High Interest (>=3)", "Provide clear documentation & predictable UX"),
        ("Monitor", "Lower Power (<3) & Lower Interest (<3)", "Periodic health & telemetry checks"),
    ]
    for idx, (qname, desc, strat) in enumerate(quads, start=quad_hdr_row + 1):
        vals = [
            qname,
            desc,
            f'=COUNTIF(Stakeholder_Register!$G$5:$G${end_reg_row},"{qname}")',
            f"=C{idx}/$C$15",
            strat,
        ]
        for c_idx, v in enumerate(vals, start=1):
            cell = ws_sum.cell(row=idx, column=c_idx, value=v)
            style_data_cell(
                cell,
                bold=(c_idx in (1, 3)),
                center=(c_idx in (3, 4)),
                bg_hex=COLOR_WHITE if idx % 2 else COLOR_ZEBRA,
                num_format="0.0%" if c_idx == 4 else None,
            )
    ws_sum.cell(row=15, column=1, value="TOTAL").font = Font(name="Calibri", size=10, bold=True, color=COLOR_WHITE)
    ws_sum.cell(row=15, column=2, value="All Registered Stakeholders").font = Font(name="Calibri", size=10, bold=True, color=COLOR_WHITE)
    ws_sum.cell(row=15, column=3, value="=SUM(C11:C14)")
    ws_sum.cell(row=15, column=4, value="=SUM(D11:D14)")
    ws_sum.cell(row=15, column=5, value="All quadrants accounted")
    for c_idx in range(1, 6):
        c = ws_sum.cell(row=15, column=c_idx)
        c.fill = PatternFill("solid", fgColor=COLOR_HEADER)
        c.font = Font(name="Calibri", size=9.5, bold=True, color=COLOR_WHITE)
        if c_idx == 4:
            c.number_format = "0.0%"

    # Block C: Module Allocation Coverage Rollup (M01..M13)
    mod_hdr_row = 17
    style_header_row(ws_sum, mod_hdr_row, ["Module ID", "Module Name", "Traceability Rows", "VoS Entries", "Scope"], sum_widths)
    modules_info = [
        ("M01", "Instructor Authentication & Account Management", "v2.0 Core"),
        ("M02", "Quiz & Question Bank Management", "v2.0 / v3.0"),
        ("M03", "Live Session & Participant Access Control", "v2.0 / v3.0"),
        ("M04", "Proctored Assessment & Auto-Grading Engine", "v2.0 / v3.0"),
        ("M05", "Learning Mode, Streaks & Spaced Powerup Engine", "v2.0 / v3.0"),
        ("M06", "Analytics, Leaderboards & Reports (MIS)", "v2.0 / v3.1"),
        ("M07", "Data Integrity, Security & Q06 Defense Architecture", "v2.0 / v3.0"),
        ("M08", "Quality Assurance, TQM Governance & Platform Ops", "v2.0 / v3.1"),
        ("M09", "Multi-Institutional Onboarding, Solo & RBAC", "v3.0 SaaS"),
        ("M10", "Subscription Plans, Quotas & Super Admin", "v3.0 SaaS"),
        ("M11", "CBT Roster, Scheduling, Admit Cards & Paper Lock", "v3.0 CBT"),
        ("M12", "Real CBT Runner (Timer, 5-State Palette, Autosave)", "v3.0 CBT"),
        ("M13", "Proctor Console & Controller Official Publish", "v3.0 CBT"),
    ]
    for idx, (mid, mname, mscope) in enumerate(modules_info, start=mod_hdr_row + 1):
        vals = [
            mid,
            mname,
            f'=COUNTIF(Module_Traceability_Matrix!$E$5:$E${end_mat_row},"*"&A{idx}&"*")',
            f'=COUNTIF(VoS_CTQ_Flowdown!$H$5:$H${end_vos_row},"*"&A{idx}&"*")',
            mscope,
        ]
        for c_idx, v in enumerate(vals, start=1):
            cell = ws_sum.cell(row=idx, column=c_idx, value=v)
            style_data_cell(
                cell,
                bold=(c_idx in (1, 3)),
                center=(c_idx in (1, 3, 4, 5)),
                bg_hex=COLOR_WHITE if idx % 2 else COLOR_ZEBRA,
            )

    auto_adjust_row_heights(ws_sum, 5, 30, sum_widths, min_height=20)
    configure_sheet_view(ws_sum, freeze_cell="A5", landscape=True)

    # Bar Chart: Traceability & VoS counts per Module (M01-M13)
    chart = BarChart()
    chart.type = "col"
    chart.style = 10
    chart.title = "Stakeholder & VoS Coverage per Module (M01–M13)"
    chart.y_axis.title = "Mapped Items"
    chart.x_axis.title = "Module"
    data_ref = Reference(ws_sum, min_col=3, min_row=17, max_col=4, max_row=30)
    cats_ref = Reference(ws_sum, min_col=1, min_row=18, max_row=30)
    chart.add_data(data_ref, titles_from_data=True)
    chart.set_categories(cats_ref)
    chart.width = 18
    chart.height = 11
    ws_sum.add_chart(chart, "G4")

    wb.save(out_path)
    print(f"Stakeholder workbook saved: {out_path}")
    return out_path


if __name__ == "__main__":
    build_stakeholder_workbook()
