# Online Quiz Assessment System (**QuizzUp v3.1**) — Q06: Reduce Duplicate Entries

**Course:** BBAT104 — Fundamentals of Total Quality Management (TQM)  
**Student:** Saksham Singh Saloni (Roll No. `AU-24-5271`)  
**Academic Session:** 2026–27  
**Quality Goal:** **Q06 — Reduce Duplicate Entries**  
**Architecture:** Multi-Tenant SaaS & Proctored CBT Web Platform (FastAPI + Jinja2 + SQLAlchemy 2.0 + Alembic)  

---

## 1. Problem Statement & Quality Objectives

Online educational assessment platforms are highly vulnerable to relational and operational duplicate entries: duplicate test submissions, repeated student enrollments in a single test room, conflicting quiz titles across departments, identical question prompts, duplicate bulk CSV candidate rosters, and replayed webhook upgrades.

This project engineers a production-grade **Online Quiz & Proctored CBT Platform (`QuizzUp v3.1`)** governed by Total Quality Management (TQM) principles. Specifically addressing **Quality Goal Q06 (Reduce Duplicate Entries)**, the platform enforces a **four-tier defense architecture** guaranteeing zero duplicate entries across ephemeral Learning/Class Test rooms, multi-institutional SaaS tenants, and high-stakes proctored CBTs.

### Assigned TQM Configuration

| Parameter | Specification |
|-----------|---------------|
| **Baseline Project** | Online Quiz System (Baseline No. 9) |
| **Quality Goal** | **Q06: Reduce Duplicate Entries** |
| **Q06 Core Features** | 1. Unique ID Constraints &bull; 2. Pre-add Validation &bull; 3. Search Before Add &bull; 4. Poka-Yoke Confirmation Dialogs |
| **Target Defect Rate** | **Zero duplicate entries** ($D = 0$) across concurrent classroom & CBT operations |

---

## 2. 4-Tier Q06 Anti-Duplicate Defense Architecture

```mermaid
flowchart TD
    T4["Tier 4: Poka-Yoke (Client / UI)\n• Roll No. confirmation modal on /join & double-submit locks\n• Secondary confirmation modals on delete, end, publish & force-submit"]
    T3["Tier 3: Search Before Add (Service Layer)\n• Tenant-scoped quiz/question collision checks (HTTP 409)\n• Canonical org dedupe, CSV dry-run preview & pre-join checks"]
    T2["Tier 2: Pre-Add Validation (Data Contracts)\n• Pydantic v2 whitespace collapsing (' '.join(v.split()))\n• Bounds checking, consumer email checks & MCQ option validation"]
    T1["Tier 1: Relational Storage Constraints (Database — PG & SQLite Parity)\n• Dialect-safe func.lower() functional unique indexes (0 COLLATE NOCASE)\n• Composite keys: uq_session_participant, uq_participant_question, uq_cbt_session_roll,\n  uq_cbt_session_user, uq_cbt_participant_question, uq_user_institution_membership"]

    T4 --> T3 --> T2 --> T1

    style T4 fill:#ef4444,color:#fff
    style T3 fill:#f59e0b,color:#fff
    style T2 fill:#10b981,color:#fff
    style T1 fill:#3b82f6,color:#fff
```

1. **Tier 1 (Storage):** Dialect-safe relational uniqueness across all `16` ORM tables (`ix_users_email`, `uq_institution_quiz_title_ci`, `uq_unscoped_quiz_title_ci`, `uq_quiz_question_text_ci`, `ix_sessions_session_code`, `uq_session_participant`, `uq_participant_question`, `uq_cbt_session_user`, `uq_cbt_session_roll`, `uq_cbt_participant_question`, `ix_audit_logs_idempotency_key`), verified for PostgreSQL and SQLite parity (`0` `COLLATE NOCASE`).
2. **Tier 2 (Pre-Add):** Input sanitization, canonical internal whitespace normalization, CSV schema checks, and Pydantic v2 validation (`HTTP 422`).
3. **Tier 3 (Service Layer):** Search-Before-Add collision queries raising `HTTP 409 Conflict` plus dry-run CSV collision preview reports before atomic commits.
4. **Tier 4 (Presentation):** Client-side Poka-Yoke confirmation modals (`/join` Roll No. dialog, delete, session end, official CBT publish, proctor force-submit) and double-submission blockers.

---

## 3. Technology Stack

| Layer | Technology | Purpose |
|-------|------------|---------|
| **Web Framework** | **FastAPI** + **Uvicorn** | Asynchronous SSR web & REST backend (`v3.1.0`) |
| **Frontend & SSR** | **Jinja2 (`33` templates)** + Vanilla JS/CSS | Zero-install responsive EdTech UI, NTA 5-state CBT runner, Diagnostic Matrix & strict CSP Level 3 (`0` inline handlers) |
| **Persistence / ORM** | **SQLAlchemy 2.0** (`16` models) | Typed declarative ORM with SQLite WAL / PostgreSQL connection pooling |
| **Database Migrations** | **Alembic** (`13` revisions) | Automated, cross-DB schema migrations (head: `f4a9c2e81b15`) |
| **Security & Auth** | **bcrypt** + **itsdangerous** + **slowapi** | Salted password hashes, HMAC workspace cookies, anti-bfcache `no-store` & `429` rate limits |
| **Reports & Exports** | **Courier PDF-1.4** + RFC-4180 CSV | Official Controller CBT gradebooks + Student/Topic/Question-Type Assessment Diagnostic Reports |
| **Testing** | **pytest** + **pytest-asyncio** + **httpx** + **Playwright** | `152` automated tests (`16` suites) + Microsoft Edge E2E & PG-parity checks |
| **TQM & SQC Tooling** | **OpenPyXL** + **Matplotlib** + **NumPy** | Interactive Excel sheets (Stakeholder, FMEA, HOQ) & 300 DPI SQC visualizations |

---

## 4. User Journeys, Modes & Multi-Tenant Roles

### Assessment Taxonomy (3 Enforced Quiz Modes)
1. **`learning` (Formative Practice):** Zero-login 6-char PIN join, deterministic option shuffling, streak combos, capped powerups (`MAX_POWERUPS = 3`), and 3-question Spaced Second Chance recovery (`UPDATE` in place — zero duplicate rows).
2. **`class_test` (Live Classroom Test):** Zero-login PIN join protected by the `/join` Roll No. Poka-Yoke confirmation modal, answer-omitted payloads, powerups blocked (`HTTP 403`), and normalized objective auto-grading. *(Legacy `"assessment"` inputs normalize automatically to `"class_test"`.)*
3. **`cbt` (Proctored Institutional Real CBT):** Unlocked after Super Admin KYB verification (`verified` + `allow_cbt_mode`). Features Controller UTC scheduling, `paper_locked` edit protection, Q06 CSV roster dry-run import, generated Admit Cards (`ADM-...`), authoritative server countdown timer, NTA 5-state question palette (`cbt_responses` UPSERT), disconnect resume, live Proctor telemetry (`/proctor`), and delayed Official Publish + CSV/PDF export (`/controller/cbt`).

### Multi-Tenant SaaS Onboarding Paths (`/auth/register` & Console Planes)
- **Register Institution / Solo Educator (`/auth/register`):** Atomically provisions a trial `Institution` (or 1-seat `inst_type="solo"` workspace) with canonical org name deduplication (`409`).
- **Staff Invite & Join Code (`/auth/accept-invite`, `/auth/join-institution`):** Token-rotating email invites and admin-approved join requests backed by `InstitutionMembership` (`institution_admin`, `instructor`, `exam_controller`, `proctor`) + HMAC workspace switching.
- **Super Admin Governance (`/super-admin`):** Out-of-band `python -m backend.manage_admin` CLI provisions platform `super_admin` operators for KYB approvals, plan quota overrides, suspension, and immutable `AuditLog` review.

---

## 5. Quickstart & Setup Guide

### Prerequisites
- Python 3.10+ (verified on Python 3.13)
- `pip` package manager

### Installation

```bash
# 1. Clone repository
git clone https://github.com/SakshamSinghSaloni/-BBAT104_TQM_-AU-24-5271-.git
cd BBAT104_TQM_[AU-24-5271]

# 2. Create and activate virtual environment
python -m venv venv
# On Windows:
venv\Scripts\activate
# On macOS/Linux:
source venv/bin/activate

# 3. Install application dependencies
pip install -r requirements.txt

# 4. Copy environment configuration
cp .env.example .env

# 5. Apply all 13 database migrations
alembic upgrade head

# 6. Seed local database (choose baseline or full v3.0 demo dataset)
python -m backend.seed              # Baseline: teacher@university.edu + active TQM101
python -m backend.seed --demo-v3    # Full v3.0: adds Apex Univ, LRN101, CBT101 & super_admin
```

### Seeded Local Demo Credentials (`--demo-v3`)
- **Instructor / Baseline:** `teacher@university.edu` / `password123` (Active PIN: `TQM101`)
- **Learning Mode PIN:** `LRN101` (Active)
- **Scheduled Real CBT:** PIN `CBT101` | Controller: `controller@apex.edu` / `password123` | Proctor: `proctor@apex.edu` / `password123` | Admit Codes: `ADM-CBT101-5271`, `ADM-CBT101-5272`, `ADM-CBT101-5273` (`AU-24-5271..5273`, logins `saksham@apex.edu`, `riya@apex.edu`, `arjun@apex.edu` / `password123`)
- **Institution Admin:** `admin@apex.edu` / `password123` (`Apex Engineering University`, Join Code `APEX2026`, `institutional_pro`)
- **Platform Super Admin:** `superadmin@quizzup.io` / `supersecret123` (`/super-admin`)

### Running the Web Platform & Automated Tests

```bash
# Start Uvicorn server
uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000

# Run full automated regression suite (152 tests across 16 modules)
pytest tests/ -v

# Generate JUnit XML report
pytest tests/ --junitxml=test-results/automated-results.xml -v
```

- **Web Application:** [http://127.0.0.1:8000](http://127.0.0.1:8000)
- **Interactive Swagger API Docs:** [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)
- **ReDoc API Reference:** [http://127.0.0.1:8000/redoc](http://127.0.0.1:8000/redoc)

---

## 6. Repository Structure

```
├── .env.example                     # Environment template (DATABASE_URL, SECRET_KEY)
├── alembic.ini                      # Alembic migration configuration
├── alembic/                         # Database schema migration scripts (13 revisions -> f4a9c2e81b15)
│   └── versions/                    # #1 initial -> #5 3-modes -> #7 billing -> #10 PG -> #11 INR -> #12 aliases -> #13 topics
├── backend/
│   ├── config.py                    # Twelve-factor settings & prod SECRET_KEY (>=32 chars) enforcement
│   ├── database.py                  # SQLAlchemy 2.0 engine & session factory (SQLite WAL / PostgreSQL)
│   ├── db_models.py                 # 16 Declarative ORM entities (0 COLLATE NOCASE; func.lower() indexes)
│   ├── main.py                      # FastAPI v3.0.0 entry, CSP3 (+ scoped /docs), 429 rate limits & /health
│   ├── manage_admin.py              # CLI utility for out-of-band super_admin provisioning
│   ├── models.py                    # Pydantic v2 schemas & Q06 Tier 2 canonical validators
│   ├── seed.py                      # Idempotent seeder (--demo-v3 for full SaaS & CBT dataset)
│   ├── api/                         # 7 REST API router modules (auth, institutions, super_admin, cbt, quizzes, questions, sessions)
│   ├── middleware/                  # Signed session/workspace auth cookies & slowapi/sliding-window rate limiter
│   ├── repositories/                # 7 Persistence repository modules
│   ├── services/                    # 11 Service modules (Q06 checks, RBAC, quota, CBT, proctoring, stats SSOT, diagnostics)
│   └── utils/                       # pdf_export.py (block-paginated PDF-1.4) & money.py (INR en-IN formatter)
├── frontend/
│   ├── routes/                      # 6 SSR route handlers (auth, teacher, student, institution, super_admin, controller)
│   ├── static/
│   │   ├── css/style.css            # Deep Purple/Cyan responsive EdTech & NTA 5-state palette CSS
│   │   ├── img/                     # QuizzUp vector logo & favicon SVGs
│   │   └── js/app.js                # CSP3 event-delegated JS, live sync monitors, diagnostic cross-filters & 5-state CBT runner
│   └── templates/                   # 33 Jinja2 HTML templates (0 inline event handlers)
├── docs/
│   ├── SRS.md                       # Software Requirements Specification (v3.1 — FR/NFR, SaaS/CBT/Diagnostics & Traceability)
│   ├── user-manual.md               # End-User Manual & Operating Guide (v3.1)
│   ├── stakeholders.md              # 11-Column Stakeholder-to-Module Matrix (25 rows across M01–M13)
│   ├── voice-of-stakeholder.md      # VoS Analysis & CTQ Flowdown (VoS-01–VoS-33)
│   ├── roadmap-v3.md                # Phased SaaS & Real CBT Delivery Architecture (Phases 0–6)
│   ├── architecture.md              # System Architecture Specification (v3.1)
│   ├── database-design.md           # 16-Table ERD & Schema Spec (13 Alembic migrations)
│   ├── api-design.md                # REST API Specification (v3.1 incl. Diagnostics CSV/PDF)
│   ├── manual-test-plan.md          # 36 Structured Manual Browser Checks (TC-MAN-01–TC-MAN-36)
│   ├── testing.md                   # Verification & QA Report (152 Automated + 36 Manual = 188 Checks)
│   ├── defect-log.md                # Empirical Defect Register (DEF-001–DEF-026, 0 open)
│   ├── scope.md                     # Review Scope & Q06 Boundaries (v3.1)
│   └── decisions/                   # 4 Architecture Decision Records (ADR-001–ADR-004)
├── screenshots/                     # 19 QuizzUp v3.1 UI captures (01-18: 1280x800; 19: 1280x1811 full-page) + legacy-web/ archive
│   ├── legacy-web/                  # Archived v2.0 Nov 27 baseline captures preserved for Kaizen comparison
│   └── README.md                    # Visual evidence catalog & gallery mapping
├── scripts/
│   └── capture_screenshots.py       # Playwright Edge automated 19-screen capture script
├── tqm/                             # Review 3 & 4 TQM / SQC Deliverables & Generators
│   ├── README.md                    # TQM artefact index & regeneration guide
│   ├── BBAT104_Stakeholder_Analysis_[AU-24-5271].xlsx     # 4-Sheet Stakeholder Traceability Excel
│   ├── BBAT104_FMEA_Module_Risk_Matrix_[AU-24-5271].xlsx  # Module- & Process-Mapped FMEA Excel
│   ├── BBAT104_House_of_Quality_HOQ_[AU-24-5271].xlsx     # Live SUMPRODUCT/RANK HOQ Excel
│   ├── hoq.md & hoq_diagram.png     # House of Quality (QFD) report & 300 DPI diagram
│   ├── fmea.md                      # 18-Mode Module FMEA (5,830 -> 56 RPN, 99.04% reduction)
│   ├── sipoc.md                     # 3-Lifecycle SIPOC Flowcharts
│   ├── pareto.md & pareto_chart.png # Pre-Release QA Defect Pareto (DEF-001–DEF-026; dev/QA only)
│   ├── fishbone.md & ishikawa_fishbone.png # Pre-Release QA & Design 6M Ishikawa Analysis
│   ├── pdca.md                      # 5-Cycle Deming PDCA Continuous Improvement Log
│   └── generate_*.py / excel_styles.py # Reproducible Excel & SQC visual generators
├── requirements.txt                 # Core FastAPI/SQLAlchemy/Alembic/pytest/Playwright dependencies
├── test-results/
│   └── automated-results.xml        # JUnit XML Test Execution Artifact (152/152 passing)
└── tests/                           # 16 Automated test suites (152 tests, 100% passing)
```

---

## 7. Application Screenshots & Visual Evidence (`19` Live `v3.1` Screens)

All live workflows are captured at `1280px` desktop width (`1280×800` standard; `1280×1811` full-page diagnostic report) via Playwright in [`scripts/capture_screenshots.py`](scripts/capture_screenshots.py). Earlier pre-`v3.0` baseline screenshots remain archived under [`screenshots/legacy-web/`](screenshots/legacy-web/) for Kaizen comparison.

### 7.1 Dual-Portal Landing & Authentication
| Landing Portal (`/`) | Instructor Authentication (`/auth/login`) |
|:---:|:---:|
| ![Landing Page](screenshots/01-landing-page.png) | ![Instructor Login](screenshots/02-instructor-login.png) |

### 7.2 Instructor Authoring & Management Hub
| Instructor Dashboard (`/dashboard`) | Quiz Library (`/quizzes`) |
|:---:|:---:|
| ![Dashboard](screenshots/03-dashboard.png) | ![Quiz Library](screenshots/04-quiz-library.png) |

| Question Authoring Suite (`/quizzes/{id}/questions`) |
|:---:|
| ![Question Editor](screenshots/05-question-editor.png) |

### 7.3 Classroom Operations & Student Participation Flow
| Active Assessment Launch (`/sessions/{id}/results`) | Student Session Join (`/join`) |
|:---:|:---:|
| ![Session Launch](screenshots/06-session-launch.png) | ![Student Join](screenshots/07-student-join.png) |

| Live Assessment Interface (`/session/{code}/take`) |
|:---:|
| ![Take Quiz](screenshots/08-take-quiz.png) |

### 7.4 Poka-Yoke Mistake-Proofing & Classroom Analytics
| Poka-Yoke Submission Modal | Q06 Duplicate Rejection (`HTTP 409`) |
|:---:|:---:|
| ![Poka-Yoke Modal](screenshots/09-poka-yoke-modal.png) | ![Duplicate Rejection Alert](screenshots/12-duplicate-rejection.png) |

| Student Performance Scorecard (`/session/{code}/results`) | Instructor Session Analytics (`/sessions/{id}/results`) |
|:---:|:---:|
| ![Scorecard](screenshots/10-scorecard.png) | ![Leaderboard Analytics](screenshots/11-leaderboard.png) |

### 7.5 Multi-Tenant SaaS & Proctored Real CBT (`v3.0` Additions)
| Multi-Tenant Registration & Solo Flow (`/auth/register`) | Super Admin KYB & Plan Governance (`/super-admin`) |
|:---:|:---:|
| ![Onboarding Tabs](screenshots/13-onboarding-tabs.png) | ![Super Admin Console](screenshots/14-super-admin-console.png) |

| Controller CBT Schedule, CSV Dry-Run & Publish (`/controller/sessions/{id}`) | Live Browser-Telemetry Proctor Console (`/proctor/sessions/{id}`) |
|:---:|:---:|
| ![Controller CBT Portal](screenshots/15-cbt-controller-roster.png) | ![Proctor Console](screenshots/17-proctor-telemetry.png) |

| NTA 5-State CBT Exam Runner (`/cbt/{code}/take`) | Official Published CBT Scorecard (`/cbt/{code}/result`) |
|:---:|:---:|
| ![NTA 5-State CBT Runner](screenshots/16-cbt-5state-runner.png) | ![CBT Official Result](screenshots/18-cbt-published-scorecard.png) |

| Assessment Diagnostic Report (`/sessions/{id}/diagnostics`) |
|:---:|
| ![Assessment Diagnostic Report](screenshots/19-diagnostic-report.png) |

---

## 8. Quality Assurance & Testing Summary

All **152 automated tests** across **`16` test modules** execute with a **100% pass rate**, paired with **36 live manual browser checks (`TC-MAN-01`–`TC-MAN-36`)** for **`188` total verified quality checks**:

- `tests/test_api.py` (`15`): REST API quiz/question CRUD, multi-answer `short_answer` aliases, Q06 Search-Before-Add `409`, and updates.
- `tests/test_auth.py` (`14`): Instructor registration, duplicate email `409`, bcrypt hashing, login, logout, profile updates (`422` blank guard), and password change (`401`/`422`).
- `tests/test_database.py` (`6`): ORM schema initialization, `ON DELETE CASCADE`, unique session code, `uq_session_participant`, and `func.lower()` case-insensitive index verification.
- `tests/test_diagnostics.py` (`5`): `Question.topic` normalization/clearing, `<50%`/`50–74%`/`>=75%` diagnostic aggregation & `"General"` fallback, Classroom/Learning & CBT diagnostics (unattempted/negative marks/RBAC `403`/entitlement `402`/CSV & PDF exports), and Alembic Migration `#13` + PG `--sql` parity.
- `tests/test_entitlements_and_inr_pricing.py` (`5`): Indian (`en-IN`) INR formatting (`₹0`–`₹19,999`), `/institution/billing` INR rendering, non-CBT tier (`free_trial`/`solo`/`starter`) UI hiding + `402` route blocking, clean `SOLO` badge rendering, and Alembic Migration `#11` upgrade/downgrade parity.
- `tests/test_game_modes.py` (`10`): `learning` vs. `class_test` vs. `cbt` mode rules, streak points, powerup `403` blocks in non-learning modes, 50:50, Double Surge, Spaced Second Chance cooldown, and controller `/controller/cbt` gating.
- `tests/test_game_service.py` (`12`): Deterministic option shuffling, streak combos, `MAX_POWERUPS = 3` USL, distinct draws without replacement, 3-Q cooldown math, and single-submission SQL `UPDATE`.
- `tests/test_grading.py` (`5`): Case-insensitive short answer grading, multi-alias `accepted_answers` matching, whitespace trimming, and True/False normalization.
- `tests/test_pages.py` (`30`): SSR workflows, strict CSP Level 3 headers (`0` inline handlers across `33` templates), `no-store` anti-bfcache headers, sticky `/join` recovery, 4s live polling telemetry, 1s `#sessionCodeBadge` copied flash, state-aware Quiz Library buttons, Learning 1.5s auto-advance, SSR multi-alias chips, dashboard/profile SSOT parity, and whitespace canonicalization.
- `tests/test_phase2_tenancy.py` (`8`): Institution registration, Solo Educator 1-seat tenants, canonical org dedupe (`409`), domain invites, workspace switching, pending member notifications/ordering, suspend/`[Remove]` + `/auth/register` onboarding recovery, and cross-tenant isolation.
- `tests/test_phase3_billing_superadmin.py` (`5`): Plan quotas (`402`/`403`), Super Admin KYB verification, tenant suspension, and billing webhook `idempotency_key` deduplication.
- `tests/test_phase4_cbt_roster.py` (`6`): Controller CBT scheduling, `paper_locked` mutation guard (`409`), CSV dry-run Q06 collision preview & atomic commit, Admit Cards, and controller role checks.
- `tests/test_phase5_cbt_runner.py` (`8`): Authoritative server UTC timer + `5s` grace cutoff auto-finalization, NTA 5-state palette autosave (`cbt_responses` UPSERT), Q4-to-Q1 `Save & Next` wrap, 3-screen live CBT monitors, single-`Participant` reconnect resume, multi-alias `short_answer` CBT grading, and Migration `#12` parity.
- `tests/test_phase6_proctor_publish_hardening.py` (`4`): Live proctor warnings/time extensions/force-submit + `AuditLog`, delayed CBT scorecard concealment (`403` pre-publish), CSV/PDF exports, rate limiting (`429`), prod `SECRET_KEY`, scoped `/docs` & `/redoc` CSP, and PostgreSQL `alembic upgrade head --sql` parity (`0 NOCASE`).
- `tests/test_services.py` (`7`): Pydantic whitespace normalization, MCQ option/answer checks (`422`), and Search-Before-Add.
- `tests/test_sessions.py` (`12`): PIN generation, join duplicate rejection, answer key omission, grading, double-submit block, closed-room write block (`DEF-016`), skipped questions (`DEF-017`), and analytics.

---

## 9. Academic Integrity & TQM Compliance
Developed by **Saksham Singh Saloni (Roll No. `AU-24-5271`)** for **BBAT104 — Fundamentals of Total Quality Management**. Every requirement (`SH-01`–`SH-12`, `VoS-01`–`VoS-33`), House of Quality ranking (`EC-01`–`EC-10`), Module-Mapped FMEA (`FM-01`–`FM-18`), empirical defect (`DEF-001`–`DEF-026`), and verification check traces directly to the live codebase.
