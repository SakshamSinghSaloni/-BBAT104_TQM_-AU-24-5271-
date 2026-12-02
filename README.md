# Online Quiz Assessment System (**QuizzUp**) — Q06: Reduce Duplicate Entries

**Course:** BBAT104 — Fundamentals of Total Quality Management (TQM)  
**Student:** Saksham Singh Saloni (Roll No. `AU-24-5271`)  
**Academic Session:** 2026–27  
**Quality Goal:** **Q06 — Reduce Duplicate Entries**  
**Architecture:** Unified Web Platform (FastAPI + Jinja2 + SQLAlchemy 2.0 ORM + Alembic)  

---

## 1. Problem Statement & Quality Objectives

Online educational assessment platforms are highly vulnerable to relational and operational duplicate entries: duplicate test submissions, repeated student enrollments in a single test room, conflicting quiz titles, and identical question prompts.

This project engineers a production-grade **Online Quiz System** governed by Total Quality Management (TQM) principles. Specifically addressing **Quality Goal Q06 (Reduce Duplicate Entries)**, the platform implements a four-tier defense architecture ensuring zero duplicate entries across the assessment lifecycle.

### Assigned TQM Configuration

| Parameter | Specification |
|-----------|---------------|
| **Baseline Project** | Online Quiz System (Baseline No. 9) |
| **Quality Goal** | **Q06: Reduce Duplicate Entries** |
| **Q06 Core Features** | 1. Unique ID Constraints &bull; 2. Pre-add Validation &bull; 3. Search Before Add &bull; 4. Poka-Yoke Confirmation Dialogs |
| **Target Defect Rate** | **Zero duplicate entries** ($D = 0$) across concurrent operations |

---

## 2. 4-Tier Q06 Anti-Duplicate Defense Architecture

```mermaid
flowchart TD
    T4["Tier 4: Poka-Yoke (Client / UI)\n• Double-click submission lock\n• Modal confirmation on destructive actions"]
    T3["Tier 3: Search Before Add (Service Layer)\n• Duplicate title queries (QuizService)\n• Pre-join identifier verification (SessionService)\n• HTTP 409 Conflict early exits"]
    T2["Tier 2: Pre-Add Validation (Data Contracts)\n• Pydantic model sanitization\n• Whitespace trimming & boundary checks\n• Structural MCQ option validation"]
    T1["Tier 1: Relational Storage Constraints (Database)\n• UNIQUE indices on quiz titles & session codes\n• Composite UNIQUE(session_id, student_identifier)\n• Composite UNIQUE(participant_id, question_id)"]

    T4 --> T3 --> T2 --> T1

    style T4 fill:#ef4444,color:#fff
    style T3 fill:#f59e0b,color:#fff
    style T2 fill:#10b981,color:#fff
    style T1 fill:#3b82f6,color:#fff
```

1. **Tier 1 (Storage):** Relational engine uniqueness (`ix_quizzes_title`, `ix_users_email`, `ix_sessions_session_code`, `uq_quiz_question_text`, `uq_session_participant`, `uq_participant_question`).
2. **Tier 2 (Pre-Add):** Input sanitization, whitespace normalization, and data validation via Pydantic schemas.
3. **Tier 3 (Service Layer):** Search-Before-Add verification queries raising HTTP 409 Conflict prior to any insert operation.
4. **Tier 4 (Presentation):** Client-side Poka-Yoke confirmation modals and double-submission blockers.

---

## 3. Technology Stack

| Layer | Technology | Purpose |
|-------|------------|---------|
| **Web Framework** | **FastAPI** + **Uvicorn** | High-performance asynchronous web & REST backend |
| **Frontend & SSR** | **Jinja2 Templates** + Vanilla JS/CSS | Zero-install unified web interface for instructors and students |
| **Persistence / ORM** | **SQLAlchemy 2.0** | Modern typed declarative ORM with connection pooling |
| **Database Migrations** | **Alembic** | Automated, version-controlled schema evolution |
| **Database Engines** | **PostgreSQL** (Prod) / **SQLite** (Dev/Test) | Engine portability with strict relational cascades |
| **Security & Auth** | **bcrypt** + **itsdangerous** | Salted password hashing & signed HTTP-only session cookies |
| **Testing** | **pytest** + **pytest-asyncio** + **httpx** | Comprehensive automated testing suite (Unit, Integration, API) |
| **SQC & Analytics** | **Pandas** + **Matplotlib** + **Seaborn** | Statistical process control and defect analytics (Reviews 3–4) |

---

## 4. User Journeys & Hybrid Authentication

### 👨‍🏫 Instructor Flow (Authenticated)
1. Navigate to `/auth/login` (or `/auth/register` to create an instructor account).
2. Log in with email and password to receive a tamper-proof session cookie.
3. Access `/dashboard` to manage quizzes, create questions, launch assessment sessions, and monitor live student performance.
4. Inspect real-time leaderboard rankings and item-wise accuracy analytics at `/sessions/{id}/results`.

### 🎓 Student Flow (Zero-Friction Ephemeral)
1. Navigate to `/join` on any web browser (no account creation required).
2. Enter Name, Roll Number / Student ID, and the 6-character Session Code.
3. Protected by Q06: The system validates that the session is active and that the roll number has not previously joined.
4. Take the quiz at `/session/{code}/take`, confirm answers with Poka-Yoke modal, and view instant scorecards and detailed feedback at `/session/{code}/results`.

---

## 5. Quickstart & Setup Guide

### Prerequisites
- Python 3.10+ (tested on Python 3.13)
- `pip` package manager

### Installation

```bash
# 1. Clone repository
git clone https://github.com/<your-username>/BBAT104_TQM_[AU-24-5271].git
cd BBAT104_TQM_[AU-24-5271]

# 2. Create and activate virtual environment
python -m venv venv
# On Windows:
venv\Scripts\activate
# On macOS/Linux:
source venv/bin/activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Copy environment configuration
cp .env.example .env

# 5. Apply database migrations
alembic upgrade head
```

### Running the Web Platform

```bash
uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000
```

- **Web Application:** Open [http://127.0.0.1:8000](http://127.0.0.1:8000) in your browser.
- **Interactive Swagger API Docs:** [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)
- **ReDoc API Reference:** [http://127.0.0.1:8000/redoc](http://127.0.0.1:8000/redoc)

### Running Automated Tests

```bash
pytest tests/ -v
```

---

## 6. Repository Structure

```
├── .env.example                     # Environment template (DATABASE_URL, SECRET_KEY)
├── alembic.ini                      # Alembic migration configuration
├── alembic/                         # Database schema migration scripts (4 revisions)
│   └── versions/
│       ├── 5280994aae39_initial_schema_with_users.py
│       ├── 2cb33e28f368_add_quiz_mode_and_game_state.py
│       ├── fdc637787403_add_login_count_and_creator_id.py
│       └── c4fb143acc99_add_nocase_collation_to_titles.py
├── backend/
│   ├── config.py                    # Centralized twelve-factor app configuration
│   ├── database.py                  # SQLAlchemy 2.0 engine & session factory
│   ├── db_models.py                 # Declarative ORM entities (User, Quiz, Question, Session, Participant, Submission)
│   ├── main.py                      # FastAPI app entry point, Cache-Control middleware & /health probes
│   ├── models.py                    # Pydantic data schemas & canonical validators (Q06 Tier 2)
│   ├── seed.py                      # Demo database seeding script (`teacher@university.edu` / `TQM101`)
│   ├── api/                         # REST API endpoints
│   │   ├── auth.py                  # Instructor register, login, logout, me, profile, change-password
│   │   ├── quizzes.py               # Quiz CRUD & dual-mode endpoints
│   │   ├── questions.py             # Question CRUD endpoints
│   │   └── sessions.py              # Live session administration, join, submit & Learning Mode game routes
│   ├── middleware/
│   │   └── auth.py                  # Signed cookie session middleware & dependencies
│   ├── repositories/                # Persistence & ORM queries
│   │   ├── quiz_repo.py
│   │   ├── question_repo.py
│   │   ├── user_repo.py
│   │   └── session_repo.py
│   └── services/                    # Business logic & Q06 defenses
│       ├── auth_service.py
│       ├── quiz_service.py
│       ├── question_service.py
│       ├── session_service.py
│       ├── grading_service.py
│       └── game_service.py          # Option shuffling, streaks, distinct powerups & Spaced Second Chance
├── frontend/
│   ├── routes/                      # Server-rendered web route handlers
│   │   ├── auth_routes.py           # Web login, register, logout pages
│   │   ├── teacher_routes.py        # Web dashboard, quiz library, question editor, analytics & profile
│   │   └── student_routes.py        # Web join, Assessment/Learning quiz runner, scorecard & AJAX bridge
│   ├── static/
│   │   ├── css/style.css            # Deep Purple/Cyan responsive EdTech stylesheet
│   │   ├── img/                     # QuizzUp vector logo & favicon SVGs
│   │   └── js/app.js                # CSP Level 3 event-delegated JS, modals, telemetry & audio synthesizer
│   └── templates/                   # Jinja2 HTML templates
│       ├── base.html                # Base layout & QuizzUp navbar
│       ├── index.html               # Dual-portal landing page
│       ├── dashboard.html           # Tenant-scoped instructor dashboard
│       ├── profile.html             # Instructor account profile, 2×2 stats & AJAX settings
│       ├── auth/                    # Login & registration templates
│       ├── quizzes/                 # Quiz library & question editor templates
│       ├── sessions/                # Live polling results & analytics templates
│       ├── student/                 # Student join, dual-mode quiz runner & scorecard templates
│       └── partials/                # Reusable flash alerts & Poka-Yoke modal
├── docs/
│   ├── SRS.md                       # Software Requirements Specification (v3.0)
│   ├── user-manual.md               # End-User Manual & Operating Guide (v2.0)
│   ├── stakeholders.md              # 11-Column Stakeholder-to-Module & TQM Traceability Matrix (v2.0)
│   ├── voice-of-stakeholder.md      # VoS Analysis & CTQ Flowdown (v2.0 — 21 voices)
│   ├── architecture.md              # System Architecture Specification (v3.0)
│   ├── database-design.md           # Entity-Relationship & Schema Spec (v3.0)
│   ├── api-design.md                # REST API Specification (v3.0)
│   ├── manual-test-plan.md          # 26 Structured Manual Test Cases (v2.3)
│   ├── testing.md                   # Final Verification & QA Report (99 Automated + 26 Manual)
│   ├── defect-log.md                # Empirical Defect Register (20 closed defects: DEF-001–DEF-020)
│   ├── scope.md                     # Review Phase Scope Boundaries (v3.0)
│   └── decisions/                   # Architecture Decision Records (ADRs)
│       ├── ADR-001-technology-stack.md
│       ├── ADR-002-database-upgrade.md
│       ├── ADR-003-web-pivot.md
│       └── ADR-004-hybrid-auth.md
├── screenshots/                     # 12 high-resolution UI evidence screenshots (1280×800)
│   └── README.md                    # Visual evidence catalog & user journey mapping
├── scripts/                         # Automation & testing utilities
│   └── capture_screenshots.py       # Playwright UI screenshot automation
├── tqm/                             # Stage 8+ TQM Quality Artefacts
│   ├── README.md                    # Executive index & chart regeneration guide
│   ├── fmea.md                      # AIAG/VDA FMEA Matrix (10 failure modes, 98.98% RPN reduction)
│   ├── sipoc.md                     # ISO 9001 SIPOC Process Flowcharts
│   ├── pareto.md                    # Juran Pareto Analysis (20 empirical defects)
│   ├── pareto_chart.png             # 300 DPI Publication-Grade Pareto Chart
│   ├── fishbone.md                  # 6M Ishikawa Cause-and-Effect Analysis
│   ├── ishikawa_fishbone.png        # 300 DPI Publication-Grade Fishbone Diagram
│   ├── pdca.md                      # Deming PDCA Continuous Improvement Cycle (4 Kaizen Cycles)
│   ├── generate_pareto.py           # SQC Pareto Chart Generator Script
│   └── generate_fishbone.py         # SQC Fishbone Generator Script
├── requirements.txt                 # Python project dependencies
├── test-results/
│   └── automated-results.xml        # JUnit XML Test Execution Artifact
└── tests/                           # Automated test suites (99 tests, 100% passing)
    ├── conftest.py                  # Shared isolated SQLite test client fixtures
    ├── test_api.py                  # REST API contract & CRUD endpoints (14 tests)
    ├── test_auth.py                 # Registration, login, profile & password auth (14 tests)
    ├── test_database.py             # Schema & cascading integrity (5 tests)
    ├── test_game_modes.py           # Dual modes, powerup drops & spaced retrieval (9 tests)
    ├── test_game_service.py         # Option shuffling, streak rewards, distinct drops & cooldown engine (10 tests)
    ├── test_grading.py              # Evaluation & grading logic (4 tests)
    ├── test_pages.py                # Web SSR page workflows, cache headers, isolation & student flow (24 tests)
    ├── test_services.py             # Pre-add validation & search-before-add (7 tests)
    └── test_sessions.py             # Live session lifecycle & auto-grading (12 tests)
```

---

## 7. Application Screenshots & Visual Evidence

The system's user workflows, mistake-proofing mechanisms (Poka-Yoke), and Q06 anti-duplicate controls are captured below from the live application running in production configuration. Detailed technical walkthroughs are available in [docs/user-manual.md](docs/user-manual.md).

### 7.1 Dual-Portal Landing & Authentication

| Landing Portal (`/`) | Instructor Authentication (`/auth/login`) |
|:---:|:---:|
| ![Landing Page](screenshots/01-landing-page.png) | ![Instructor Login](screenshots/02-instructor-login.png) |
| *Zero-friction public portal with clear path separation for instructors and students* | *Secure salted credential authentication issuing tamper-proof signed session cookies* |

### 7.2 Instructor Authoring & Management Hub

| Instructor Dashboard (`/dashboard`) | Quiz Library Management (`/quizzes`) |
|:---:|:---:|
| ![Dashboard](screenshots/03-dashboard.png) | ![Quiz Library](screenshots/04-quiz-library.png) |
| *Real-time KPI metrics (Quizzes, Questions, Sessions, Participants) and session launchers* | *Assessment catalog protected by Search-Before-Add duplicate title detection* |

| Question Authoring Suite (`/quizzes/{id}/questions`) |
|:---:|
| ![Question Editor](screenshots/05-question-editor.png) |
| *Multi-format authoring (MCQ, True/False, Short Answer) with live option validation* |

### 7.3 Session Operations & Student Participation Flow

| Active Assessment Launch (`/sessions/{id}/results`) | Student Session Join (`/join`) |
|:---:|:---:|
| ![Session Launch](screenshots/06-session-launch.png) | ![Student Join](screenshots/07-student-join.png) |
| *Session room monitor displaying 6-character PIN and participant tracking* | *Zero-login join portal enforcing composite unique participant enrollment* |

| Live Assessment Interface (`/session/{code}/take`) |
|:---:|
| ![Take Quiz](screenshots/08-take-quiz.png) |
| *Responsive test execution with clear option inputs and progress tracking* |

### 7.4 Poka-Yoke Mistake-Proofing & Analytics

| Poka-Yoke Submission Confirmation Modal | Q06 Duplicate Rejection (HTTP 409) |
|:---:|:---:|
| ![Poka-Yoke Modal](screenshots/09-poka-yoke-modal.png) | ![Duplicate Rejection Alert](screenshots/12-duplicate-rejection.png) |
| *Tier 4 Poka-Yoke modal preventing accidental or premature submission* | *Tier 3 Search-Before-Add alert blocking duplicate submissions or duplicate joins* |

| Student Performance Scorecard (`/session/{code}/results`) | Instructor Session Analytics (`/sessions/{id}/results`) |
|:---:|:---:|
| ![Scorecard](screenshots/10-scorecard.png) | ![Leaderboard Analytics](screenshots/11-leaderboard.png) |
| *Instant student score breakdown, percentage, and question-level review* | *Ranked student leaderboard, completion timestamps, and item-wise accuracy* |

---

## 8. Quality Assurance & Testing Summary

All **99 automated unit and integration tests** execute successfully with a **100% pass rate** (~37s quiet / ~86s verbose JUnit):
- **`tests/test_auth.py` (14 tests):** Validates teacher registration, duplicate email rejection (409), password hashing, login, authentication cookies, logout, profile name update, Tier 2 blank name rejection, password changes, unauthenticated profile update rejection (401), and short password rejection (422).
- **`tests/test_sessions.py` (12 tests):** Validates session code generation, participant enrollment, duplicate join rejection, student answer isolation, submission auto-grading, duplicate submission blocking, session termination enforcement (DEF-016), optional question submission (DEF-017), and analytics.
- **`tests/test_pages.py` (24 tests):** Validates server-rendered HTML pages, `no-store` anti-bfcache HTML & `/static/` cache headers (DEF-009, DEF-020), unauthenticated redirect protection, teacher dashboard, quiz creation & duplicate detection, question authoring across MCQ/True-False/Short-Answer, student assessment flow, sticky join recovery (DEF-014), live session analytics telemetry (DEF-015), profile page & stats SSOT parity (DEF-012), multi-tenancy isolation (DEF-011), and whitespace canonicalization (DEF-013).
- **`tests/test_api.py` (14 tests):** Validates REST API endpoints for quizzes and questions, duplicate rejection responses (`409 Conflict`), and update constraints.
- **`tests/test_game_modes.py` (9 tests):** Validates Dual Assessment Modes (Learning Mode vs Assessment Mode), real-time streak scoring, powerup drops (threshold = 3), Assessment Mode 403 blocks, 50:50 distractor elimination, Double Surge multiplier, Spaced Retrieval Second Chance 3-question cooldown gap, and student AJAX bridge routes.
- **`tests/test_game_service.py` (10 tests):** Validates deterministic option shuffling across participants and attempts, streak increments, hard cap of 3 powerups (Upper Specification Limit), streak resets, distinct powerup distribution without replacement across consecutive streaks (DEF-019), cooldown mathematics, and strict single-submission database updates (Q06 compliance).
- **`tests/test_services.py` (7 tests):** Validates whitespace stripping, pre-add validation, MCQ structural consistency, and Search-Before-Add duplicate detection.
- **`tests/test_database.py` (5 tests):** Validates table creation, foreign key cascading deletion, unique session code constraints, composite unique participant constraints (`uq_session_participant`), and user profile/password persistence.
- **`tests/test_grading.py` (4 tests):** Validates case-insensitive short answer evaluation, whitespace trimming, and true/false verification.

In addition, **26 structured manual test cases (`TC-MAN-01` to `TC-MAN-26`)** in `docs/manual-test-plan.md` have been verified passing in live browser sessions, yielding **125 total verified checks**.

---

## 9. Academic Integrity & TQM Compliance
Developed by **Saksham Singh Saloni (Roll No. AU-24-5271)** for **BBAT104 Fundamentals of Total Quality Management**. All architectural decisions, Voice of Stakeholder traceability, and empirical defect tracking are mapped directly to course rubrics.
