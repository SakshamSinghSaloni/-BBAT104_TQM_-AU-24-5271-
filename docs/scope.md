# Scope Definition

**Project:** Online Quiz System (**QuizzUp**) — Q06: Reduce Duplicate Entries  
**Version:** 3.0 (Multi-Tenant SaaS, INR Billing, Proctored Real CBT, 18-Mode Module FMEA, HOQ & 134-Test Suite)  
**Date:** 2026-12-12  
**Course:** BBAT104 — Fundamentals of Total Quality Management  
**Architecture:** Unified Web Platform (FastAPI + Jinja2 + SQLAlchemy 2.0 ORM + Alembic)  

---

## 1. Review 1 Deliverables (10 marks)

| Deliverable | Description | Status |
|-------------|------------|:------:|
| GitHub repository | Public repository `BBAT104_TQM_[AU-24-5271]` initialized with structured layout | ✅ Complete |
| System Architecture Flowchart | Mermaid diagram showing client-server architecture, 3-tier backend, middleware, and DB persistence | ✅ Complete |
| SRS Document | Functional (`FR-AUTH-01`–`03`, `FR-01`–`17`, `FR-Q1`–`Q4`) and NFR specs (`NFR-01`–`08`) with traceability matrix | ✅ Complete |
| Scope Definition | This document — explicit boundaries across review phases and entity duplicate definitions | ✅ Complete |

---

## 2. Review 2 Deliverables (15 marks)

### 2.1 Base CRUD & Assessment Modules (`M01` – `M08`)

| Module | Core Operations | Entities |
|--------|-----------------|----------|
| Authentication & Profile (`M01`) | Register, Login (`login_count` tracking), Logout (anti-bfcache), Profile Name & Password Update | `User` |
| Quiz & Question Management (`M02`) | Create, Read (tenant-scoped by `creator_id`), Update, Delete, Dual Mode (`assessment` / `learning`), MCQ/T-F/Short Answer | `Quiz`, `Question` |
| Live Sessions & Student Join (`M03`) | 6-char collision-free session creation, termination enforcement, ephemeral PIN join with sticky recovery | `Session`, `Participant` |
| Evaluation & Gamified Runner (`M04`–`M05`) | Deterministic option shuffling, normalized auto-grading, interactive Learning Mode streaks, 3 core powerups (`50:50`, `Double Surge`, `Second Chance` with 3-Q cooldown) | `Question`, `Participant`, `Submission` |
| Live Analytics & Reporting (`M06`) | Real-time 4s background-polling leaderboard, Learning Mode engagement metrics, item-wise SQC accuracy, unified instructor KPIs | `Quiz`, `Session`, `Participant`, `Submission` |

**Implementation scope:**
- Backend REST API endpoints (`/api/auth`, `/api/quizzes`, `/api/questions`, `/api/sessions`, `/health`, `/api/health`).
- Decoupled Domain Service layer (`AuthService`, `QuizService`, `QuestionService`, `SessionService`, `GradingService`, `GameService`).
- SQLAlchemy 2.0 Repository layer with **11 Alembic schema migrations** and full PostgreSQL / SQLite WAL parity.
- Unified Web Application (**QuizzUp** UI via FastAPI + Jinja2 SSR + Deep Purple/Cyan responsive CSS + CSP Level 3 Vanilla JS).

### 2.2 Q06 Quality Goal Features (4 features)

| # | Feature | Scope |
|---|---------|-------|
| 1 | **Unique ID Constraints** | Database-level PKs, dialect-safe `func.lower()` unique titles/questions (PostgreSQL + SQLite parity), unique emails/codes, and composite unique keys (`uq_quiz_question_text`, `uq_session_participant`, `uq_participant_question`, `uq_cbt_session_user`, `uq_cbt_session_roll`, `uq_cbt_participant_question`) |
| 2 | **Pre-add Validation** | Pydantic v2 validation collapsing internal multi-whitespace (`" ".join(v.split())`), trimming blank strings, and checking bounds/MCQ consistency prior to DB persistence |
| 3 | **Search Before Add** | Canonical service-layer duplicate detection queries before inserts/updates, raising `HTTP 409 Conflict` early |
| 4 | **Confirmation Dialogs** | Accessible Poka-Yoke modal prompts (`_confirm_modal.html`) and double-submit button disabling for deletions, session termination, and exam submissions |

### 2.3 Architectural Evolution (Kaizen Cycle 2 Pivot)

Under Kaizen Cycle 2 and `ADR-003`, the architecture transitioned from a standalone PySide6 desktop client to a **Unified Zero-Install Web Platform**:
- **Instructor Portal:** Cookie-authenticated, tenant-isolated workspace for quiz authoring, dual-mode selection, live PIN hosting, real-time telemetry, and profile management.
- **Student Portal:** Ephemeral PIN-based access requiring zero installation or signup, supporting both proctored Assessment Mode and gamified Learning Mode.

---

## 3. Advanced Review Deliverables

### Review 3: FMEA & Risk Audit (15 marks)

| Deliverable | Description | Status |
|-------------|------------|:------:|
| AIAG/VDA Module FMEA & HOQ | **18 module-mapped failure modes** (`FM-01`–`FM-18`, `M01`–`M13`); **99.04% aggregate RPN reduction** (`5,830` $\rightarrow$ `56`) + **10×10 HOQ** + 3 Excel workbooks | ✅ Complete |
| SIPOC Process Flowcharts | High-level and detailed SIPOC workflows covering Authoring, Assessment, and Learning Mode lifecycles | ✅ Complete |
| Voice of Stakeholder & CTQ Flowdown | Systematic translation of **21 stakeholder voices** (`VoS-01`–`VoS-21`) across 11-column module traceability matrix | ✅ Complete |
| Empirical Defect Register | IEEE 829 / ISO 9001 tracking across **26 closed defects** (`DEF-001`–`DEF-026`) with 5-Why root cause analysis | ✅ Complete |

### Review 4: SQC & Continuous Improvement (15 marks)

| Deliverable | Description | Status |
|-------------|------------|:------:|
| Pre-Release QA Pareto (`DEF-001`–`026`) | Internal dev & browser QA Pareto (`tqm/pareto.md` / `pareto_chart.png` — pre-release QA only) | ✅ Complete |
| Pre-Release 6M Ishikawa Diagram | Proactive design & internal QA cause-and-effect map (`tqm/fishbone.md` / `ishikawa_fishbone.png`) | ✅ Complete |
| Deming PDCA Improvement Cycle | **5 evolutionary Kaizen cycles** tracing progression from Cycle 1 schema to Cycle 5 Multi-Tenant SaaS & walkthrough hardening | ✅ Complete |
| Automated & Manual QA Suite | **143 automated pytest tests** (`15` modules) + **34 manual test cases** = **177 verified checks (100% passing)** | ✅ Complete |

### Final Demonstration & Viva (10 marks)

| Deliverable | Description | Status |
|-------------|------------|:------:|
| Live Software Demonstration | Zero-install execution covering instructor workflows, Assessment Mode, and Learning Mode streaks/powerups | ✅ Ready |
| Bug-Handling & Poka-Yoke Defense | Live demonstration of HTTP 409 duplicate blocking, sticky form recovery, submission locks, and Spaced Retrieval in-place updates | ✅ Ready |
| Oral Viva on TQM Tool Selections | Empirical defense of Stakeholder Excel, Module FMEA, HOQ, SIPOC, PDCA & pre-release QA defect analytics | ✅ Ready |

### Documentation & Repository Health (5 marks)

| Deliverable | Description | Status |
|-------------|------------|:------:|
| Comprehensive README | System architecture, 12-screenshot visual gallery, quickstart, and test summary | ✅ Complete |
| High-Resolution Screenshots | 12 standardized 1280×800 UI captures in `screenshots/` | ✅ Complete |
| End-User Manual | Complete operating guide for instructors, students, Q06 safeguards, and admins (`docs/user-manual.md`) | ✅ Complete |
| Commit History & Traceability | $\ge 60$ semantic conventional commits with full cross-document alignment | ✅ Complete |

---

## 4. Out of Scope

### 4.1 Out of Scope for `v2.0` & Deferred Beyond `v3.0`

The following items remain explicitly **out of scope** for both the `v2.0` release and the upcoming `v3.0` SaaS/CBT roadmap:

| Item | Reason |
|------|--------|
| Native Mobile Applications | Responsive Deep Purple web interface functions cleanly across mobile/tablet/desktop viewports (`TC-MAN-26`); separate native binaries are unnecessary |
| Hardware Webcam / Microphone / WebRTC Video Proctoring | Explicitly deferred beyond `v3.0`; `v3.0` Phase 6 relies strictly on non-invasive **browser-telemetry proctoring** (fullscreen/tab-blur/heartbeat/console) |
| Third-Party LMS Enterprise SSO (LTI / SAML) | Hybrid authentication (salted `bcrypt` signed cookies, institution invites, and Admit Codes / ephemeral PINs) satisfies requirements |
| Distributed Message Brokers / Distributed Cache | Single-node FastAPI + SQLite WAL / PostgreSQL meets latency targets cleanly without broker sprawl |

### 4.2 Delivered in `QuizzUp v3.0` (Promoted from Roadmap Phases 1–6 to Production Scope)

All capabilities from **Phases 1–6** in [QuizzUp v3.0 Roadmap](roadmap-v3.md) are **implemented and verified in `v3.0`** across Alembic revisions `#5`–`#11`:

| Delivered Capability | Phase | Notes |
|--------------------|:-----:|-------|
| Three-Mode Split (`learning`, `class_test`, `cbt`) & `/join` Roll No. Confirm Modal | Phase 1 | Keeps learning & class/unit tests frictionless with Roll No. typo prevention |
| Multi-Institutional Onboarding, **Solo Educator** 1-Seat Workspaces & Membership RBAC | Phase 2 | Register Institute, Join via Invite/Code, or Solo Educator tenant |
| Commercial Subscription Plans, Quotas & Super Admin Control Plane | Phase 3 | Trial vs paid quotas, KYB verification gating Real CBT, webhook idempotency |
| Real CBT Candidate Roster, Exam Scheduling, Paper Locking & 5-State NTA Runner | Phases 4–5 | Verified CSV/OTP roster, server timer, continuous autosave & reconnect resume |
| Live Browser-Telemetry Proctor Console, Controller Official Publish & PG Parity | Phase 6 | Tab/fullscreen alerts, audited extra time/force-submit, delayed official publish, `func.lower()` DDL |

---

## 5. Duplicate Definition per Entity

### 5.1 Implemented Core Entities (`v3.0` Live Codebase)

This table defines duplicate enforcement active today across the **16 implemented ORM entities** (`6` core + `10` SaaS/CBT):

| Entity | Duplicate Condition | Enforcement Mechanism |
|--------|-------------------|----------------------|
| **User** | Identical email address (case-insensitive, trimmed). | DB UNIQUE index (`ix_users_email`) + Service Search-Before-Add (`HTTP 409 Conflict`) |
| **Quiz** | Identical canonicalized title within an organization (`institution_id`), case-insensitive & multi-whitespace collapsed (`DEF-013`). | DB `func.lower(title)` unique indexes (`uq_institution_quiz_title_ci` / `uq_unscoped_quiz_title_ci`) + Tier 2/3 Search-Before-Add (`HTTP 409`) |
| **Question** | Same `quiz_id` + identical canonicalized `question_text` (case-insensitive, whitespace-collapsed). Identical prompts across different quizzes are permitted. | DB Composite `func.lower(question_text)` unique index (`uq_quiz_question_text_ci`) + Service pre-add check |
| **Session** | Same `session_code` (globally unique 6-char room PIN). Same quiz can have multiple live/ended sessions. | DB UNIQUE index (`ix_sessions_session_code`) + collision-retry generator |
| **Participant** | Same `session_id` + uppercased `student_identifier`. Same student roll number may join other distinct sessions. | DB Composite UNIQUE constraint (`uq_session_participant`) + pre-join `HTTP 409` check + sticky SSR recovery (`DEF-014`) |
| **Submission** | Same `participant_id` + `question_id`. Strictly one submission row per question per student; Learning Mode *Second Chance* retries update this existing row in place via SQL `UPDATE`. | DB Composite UNIQUE constraint (`uq_participant_question`) + pre-submit guard + client double-submit lock |

### 5.2 Delivered SaaS & Real CBT Entities (`QuizzUp v3.0` — Migrated & Verified)

| Entity | Enforced Duplicate Condition | Implemented Enforcement Mechanism |
|--------|-----------------------------|-------------------------------|
| **Quiz (Updated in Phase 2)** | Same `institution_id` + canonicalized title (replacing global uniqueness so distinct colleges can share quiz titles). | Tenant-scoped `UNIQUE(institution_id, title)` (`func.lower()` / dialect-safe parity) + Search-Before-Add (`409`) |
| **Institution** | Same canonicalized institution name (`canonical_name`), `slug`, or verified non-public `official_domain`. | DB `UNIQUE` indices + Search-Before-Add (`409` prompting "Join Existing Institute"); consumer domains excluded |
| **InstitutionMembership** | Same `user_id` + `institution_id`. One human keeps one `User` login across multiple organizations. | DB `UNIQUE(user_id, institution_id)` |
| **InstitutionInvite** | Same `institution_id` + pending normalized `email`. Resending rotates the existing invite token instead of stacking rows. | DB active invite uniqueness + token rotation |
| **Subscription / AuditLog** | Duplicate active subscription per `institution_id` or duplicate billing webhook delivery (`idempotency_key`). | Single active subscription constraint + `UNIQUE(idempotency_key)` |
| **CBTRegistration** | Same `session_id` + `user_id`, same `session_id` + `roll_number`, or duplicate `admit_code`. | CSV dry-run Q06 validator + Composite `UNIQUE` keys |
| **CBTResponse** | Same `participant_id` + `question_id` in the live autosave buffer. | `UNIQUE(participant_id, question_id)` + idempotent `UPSERT` |
| **ProctorEvent** | Identical event deduplicated by monotonic timestamp/sequence window per participant. | Monotonic telemetry stream + audit action logging |
