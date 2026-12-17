# Scope Definition

**Project:** Online Quiz System (**QuizzUp**) — Q06: Reduce Duplicate Entries  
**Version:** 3.1 (Multi-Tenant SaaS, INR Billing, Proctored Real CBT, Assessment Diagnostic Reports, 18-Mode Module FMEA, HOQ & 152-Test Suite)  
**Date:** 2026-12-16  
**Course:** BBAT104 — Fundamentals of Total Quality Management  
**Architecture:** Unified Web Platform (FastAPI + Jinja2 + SQLAlchemy 2.0 ORM + Alembic)  

---

## 1. Review 1–2 Baseline Deliverables

| Review Stage | Deliverable | Description | Status |
| :---: | :--- | :--- | :---: |
| Review 1 | GitHub Repository | Version-controlled repository `BBAT104_TQM_[AU-24-5271]` initialized with structured layout | ✅ Complete |
| Review 1 | System Architecture Flowchart | Mermaid diagrams showing client-server architecture, 3-tier backend, middleware, and 16-table DB persistence | ✅ Complete |
| Review 1 | SRS & Scope Documents | Unified SRS ([`docs/SRS.md`](SRS.md)) & Scope definitions across all 12 stakeholders (`SH-01`–`12`) and 13 modules (`M01`–`13`) | ✅ Complete |
| Review 2 | Architectural Pivot (Kaizen Cycle 2) | Transitioned from standalone PySide6 desktop app to zero-install FastAPI + Jinja2 web app ([`ADR-003`](decisions/ADR-003-web-pivot.md)) | ✅ Complete |

---

## 2. Implemented Functional & Engineering Scope (`M01` – `M13`)

### 2.1 Classroom, Learning Mode & Q06 Core Scope (`M01` – `M08`)

| Module | Core Operations | Entities |
|--------|-----------------|----------|
| Authentication & Profile (`M01`) | Register, Login (`login_count` tracking), Logout (`no-store` anti-bfcache), Profile Name & Password Update | `User` |
| Question & Quiz Management (`M02`) | Tenant-scoped Quiz CRUD, 3 Modes (`class_test` / `learning` / `cbt`), MCQ/T-F/Short Answer (up to 10 `accepted_answers`), optional `topic` tags | `Quiz`, `Question` |
| Live Sessions & Student Join (`M03`) | 6-char collision-free session PINs, Roll No. Poka-Yoke modal (`/join`), termination guard (`DEF-016`), sticky error recovery (`DEF-014`) | `Session`, `Participant` |
| Evaluation & Gamified Runner (`M04`–`M05`) | Deterministic option shuffling, normalized multi-key auto-grading, Learning Mode streaks, 3 distinct powerups (`50:50`, `Double Surge`, `Second Chance` with 3-Q cooldown) | `Question`, `Participant`, `Submission` |
| Live Analytics & Diagnostic Reporting (`M06`) | Real-time `4s` polling leaderboard, item accuracy bars, SSOT instructor stats, and Topic/Type Diagnostic Reports + CSV/PDF export | `Quiz`, `Session`, `Participant`, `Submission` |
| Data Integrity & Operations (`M07`–`M08`) | 4-tier Q06 defense, CSP Level 3 (`33` HTML templates), `slowapi` rate limiting (`429`), **13 Alembic migrations** (`f4a9c2e81b15`) with PG/SQLite parity | All 16 ORM Entities |

### 2.2 Delivered Multi-Tenant SaaS, Real CBT & `v3.1` Scope (`M09` – `M13`)

| Delivered Capability | Module / Phase | Key Highlights |
|---|---|---|
| Multi-Institutional Onboarding, **Solo Educator** Workspaces & RBAC | `M09` / Phase 2 | Register Institute, Join via Invite/Code, 1-seat Solo workspace, tenant-scoped `UNIQUE(institution_id, lower(title))` |
| Commercial INR Plans, Quotas & Super Admin Control Plane | `M10` / Phase 3 + `v3.1` | INR tiers (`₹0`–`₹19,999`), hard quota gates (`402`/`403`), Super Admin KYB verification gating Real CBT, webhook `idempotency_key` |
| Real CBT Roster, Exam Scheduling & Paper Locking | `M11` / Phase 4 | Q06 CSV dry-run duplicate check, Admit Cards (`/cbt/admit-card/{code}`), UTC windows, `paper_locked=True` edit block (`409`) |
| 5-State NTA Exam Runner, Autosave & Disconnect Resume | `M12` / Phase 5 | Authoritative UTC timer, continuous `cbt_responses` UPSERT, reconnect resume, negative marking (`FLOAT`) |
| Live Proctor Console, Controller Official Publish & CBT Diagnostics | `M13` / Phase 6 + `v3.1` | Tab/fullscreen telemetry, audited warn/extend-time/force-submit, delayed official publish (`403` prior), official CSV/PDF & Diagnostics |

### 2.3 Q06 Quality Goal Defense Architecture (4 Tiers)

| # | Quality Feature | Enforced Controls |
|---|-----------------|-------------------|
| 1 | **Unique ID Constraints** | Database PKs, dialect-safe `func.lower()` unique titles/questions (PG + SQLite parity), unique emails/codes, composite unique keys (`uq_quiz_question_text_ci`, `uq_session_participant`, `uq_participant_question`, `uq_cbt_session_user`, `uq_cbt_session_roll`, `uq_cbt_participant_question`), and webhook `ix_audit_logs_idempotency_key` |
| 2 | **Pre-add Validation** | Pydantic v2 validation collapsing multi-whitespace (`" ".join(v.split())`), trimming blank strings, enforcing bounds (`1–100` pts, `2–6` options, `<=10` aliases), and excluding free email domains from org domain matching |
| 3 | **Search Before Add** | Canonical service-layer duplicate checks prior to inserts/updates returning `HTTP 409 Conflict` early (plus dry-run CSV collision preview) |
| 4 | **Confirmation Dialogs** | Accessible Poka-Yoke modals (`_confirm_modal.html`) and double-submit button locks for deletes, session ends, `/join` roll confirmation, CBT force-submits, and official publishing |

---

## 3. Advanced TQM Deliverables (Reviews 3–4 & Viva)

| Review Stage | Deliverable | Description | Status |
| :---: | :--- | :--- | :---: |
| Review 3 | Stakeholder Traceability & HOQ | 12 stakeholders (`SH-01`–`12`), 33 voices (`VoS-01`–`33`), 25-row matrix, **10×10 HOQ** (`tqm/hoq.md`), and Excel workbooks | ✅ Complete |
| Review 3 | AIAG/VDA Module FMEA | **18 module-mapped failure modes** (`FM-01`–`18`, `M01`–`13`); **99.04% RPN reduction** (`5,830` $\rightarrow$ `56`) | ✅ Complete |
| Review 3 | SIPOC & Empirical Defect Register | 3-Lifecycle SIPOC (`tqm/sipoc.md`) and **26 closed QA defects** (`DEF-001`–`DEF-026`) with 5-Why RCA | ✅ Complete |
| Review 4 | Pre-Release SQC Charts (Pareto & 6M Fishbone) | Internal QA defect Pareto (`80.8%` Vital Few, `tqm/pareto_chart.png`) & 6M Fishbone (`tqm/ishikawa_fishbone.png`) | ✅ Complete |
| Review 4 | Deming PDCA & QA Verification | 5 Kaizen cycles (`tqm/pdca.md`) + **152 pytest** (`16` modules) + **36 manual scenarios** (**188/188 passing**) | ✅ Complete |
| Final / Viva | Docs, Gallery & Repo Health | Unified docs, **19** `1280px` `v3.1` PNG screenshots (`+12` `legacy-web/`), **15-slide** PPTX deck, `> 80` git commits | ✅ Ready |

---

## 4. Explicitly Out of Scope (Deferred Beyond `v3.1`)

The following capabilities remain intentionally **out of scope** for `QuizzUp v3.1`:

| Item | Reason |
|------|--------|
| Native Mobile Applications | Responsive Deep Purple web interface operates cleanly across mobile/tablet/desktop viewports (`TC-MAN-26`); separate binaries add friction |
| Hardware Webcam / Microphone / WebRTC Video Proctoring | Explicitly deferred; `v3.0–v3.1` relies on non-invasive **browser-telemetry proctoring** (fullscreen/tab-blur/copy/heartbeat console) |
| Third-Party LMS Enterprise SSO (LTI / SAML) | Hybrid authentication (`bcrypt` signed cookies, institution invites, Admit Codes & ephemeral PINs) meets deployment scope |
| Distributed Message Brokers / Distributed Cache | Single-node FastAPI + PostgreSQL / SQLite WAL satisfies concurrency targets cleanly without broker sprawl |

---

## 5. Unified Duplicate Definition Matrix (All 16 Implemented Entities)

| Entity | Duplicate Condition | Enforcement Mechanism (`QuizzUp v3.1`) |
|--------|-------------------|----------------------------------------|
| **User** | Identical email address (case-insensitive, trimmed). | DB `ix_users_email` UNIQUE index + Service Search-Before-Add (`HTTP 409 Conflict`) |
| **Institution** | Same canonical org name (`canonical_name`), `slug`, or non-consumer `official_domain`. | DB `UNIQUE` indexes + Search-Before-Add (`409` prompting "Join Existing Institute") |
| **InstitutionMembership** | Same `user_id` + `institution_id`. One user holds roles across multiple orgs without duplicate accounts. | DB `uq_user_institution_membership` UNIQUE (`user_id`, `institution_id`) |
| **InstitutionInvite** | Same `institution_id` + pending normalized `email`. Resend rotates token rather than stacking rows. | DB `uq_institution_invite_email` UNIQUE + token rotation |
| **SubscriptionPlan** | Duplicate commercial plan `code` slug across catalog tiers (`free_trial`..`enterprise`). | DB `ix_subscription_plans_code` UNIQUE |
| **Subscription** | Duplicate active subscription record for the same `institution_id`. | Single active subscription `UNIQUE(institution_id)` |
| **AuditLog** | Replayed payment webhook delivery (`idempotency_key`) causing duplicate plan upgrades. | DB `ix_audit_logs_idempotency_key` UNIQUE (`nullable=True`) |
| **Quiz** | Same `institution_id` + identical canonicalized title (case-insensitive, multi-space collapsed per `DEF-013`). | Tenant-scoped `uq_institution_quiz_title_ci` / `uq_unscoped_quiz_title_ci` (`func.lower()`) + `409` |
| **Question** | Same `quiz_id` + identical canonicalized `question_text` (`func.lower()`, whitespace-collapsed). | Composite `uq_quiz_question_text_ci` UNIQUE + Service pre-add check |
| **Session** | Same 6-char room `session_code`. Distinct sessions for one quiz are allowed. | DB `ix_sessions_session_code` UNIQUE + 10-attempt collision-retry generator |
| **Participant** | Same `session_id` + uppercased `student_identifier` (or duplicate resume attempt). | Composite `uq_session_participant` UNIQUE + pre-join `409` + sticky SSR form (`DEF-014`) |
| **Submission** | Same `participant_id` + `question_id` (Learning retries execute SQL `UPDATE` in place). | Composite `uq_participant_question` UNIQUE + pre-submit guard + double-submit JS lock |
| **CBTExamConfig** | Duplicate exam config row for the same `session_id`. | `ix_cbt_exam_configs_session_id` UNIQUE (1:1 with `Session`) |
| **CBTRegistration** | Same `session_id` + `user_id`, `session_id` + `roll_number`, or duplicate `admit_code`. | CSV dry-run Q06 validator + `uq_cbt_session_user`, `uq_cbt_session_roll`, `admit_code` UNIQUE |
| **CBTResponse** | Duplicate autosave draft for `(participant_id, question_id)`. | `uq_cbt_participant_question` UNIQUE + idempotent `UPSERT` |
| **ProctorEvent** | Duplicate telemetry storm on reconnect/bursts. | Monotonic telemetry sequence stream + rate limiting (`429`) + audited moderation |
