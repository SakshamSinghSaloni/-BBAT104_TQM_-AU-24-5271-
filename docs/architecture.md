# System Architecture

**Project:** Online Quiz System (**QuizzUp**) — Q06: Reduce Duplicate Entries  
**Version:** 3.1 (Multi-Tenant SaaS, Real CBT, Multi-Answer Short Answer & Assessment Diagnostics)  
**Date:** 2026-12-16  
**Stack:** FastAPI + Jinja2 SSR + Vanilla JS (CSP Level 3) | SQLAlchemy 2.0 ORM | PostgreSQL / SQLite  

---

## 1. Architecture Overview

The Online Quiz System (**QuizzUp**) is engineered as a **unified server-rendered web application** paired with a REST JSON API. It delivers zero-install classroom accessibility for instructors and students while enforcing strict 3-tier separation of concerns, tenant ownership scoping, and the **4-Tier Q06 Anti-Duplicate Defense Architecture**.

```mermaid
flowchart TD
    subgraph Clients["Web Clients (Browser — QuizzUp UI)"]
        TC["🧑‍🏫 Instructor\n(/dashboard, /quizzes, /sessions, /profile)"]
        SC["🧑‍🎓 Student\n(/join, /session/{code}/take, /results)"]
    end

    subgraph AppServer["Unified Application Server (FastAPI + Uvicorn)"]
        direction TB
        MW["HTTP Cache-Control & Auth Middleware\n(no-store HTML anti-bfcache, signed cookie, bcrypt)"]
        ROUTER["Web SSR & REST API Layers\n(frontend/routes/* & backend/api/*)"]
        SVC["Domain Service Layer\n(11 Services: Auth, Quiz, Question, Session,\nGrading, Game, Diagnostic, Institution, Quota, SuperAdmin, CBT)"]
        REPO["Repository Layer\n(7 SQLAlchemy 2.0 Repositories)"]
    end

    subgraph Persistence["Persistence & Relational Integrity"]
        DB[("Database Engine\nPostgreSQL (Production)\nSQLite WAL (Dev/Test)")]
        ALEMBIC["Alembic Migration Engine\n(13 Versioned DDL Revisions)"]
    end

    TC -->|"HTTP / HTTPS\n(Signed Session Cookie)"| MW
    SC -->|"HTTP / HTTPS\n(Ephemeral PIN / AJAX Fetch)"| MW

    MW --> ROUTER
    ROUTER --> SVC
    SVC --> REPO
    REPO --> DB
    ALEMBIC -.->|"alembic upgrade head"| DB

    style TC fill:#6d28d9,color:#fff
    style SC fill:#06b6d4,color:#fff
    style ROUTER fill:#0284c7,color:#fff
    style MW fill:#d97706,color:#fff
    style SVC fill:#7c3aed,color:#fff
    style REPO fill:#dc2626,color:#fff
    style DB fill:#334155,color:#fff
```

---

## 2. Layered Component Architecture

### 2.1 Web Presentation & Routing Layer (`frontend/`)
- **Jinja2 Server-Side Templates (`frontend/templates/`):**
  - Base layout (`base.html`) featuring the **QuizzUp** vector logo (`logo.svg`, `favicon.svg`), responsive navbar, flash alerts (`partials/_flash.html`), and Poka-Yoke confirmation modal (`partials/_confirm_modal.html`).
  - **Instructor & SaaS Consoles:** Login/Registration (`auth/`), Onboarding & KPI Dashboard (`dashboard.html`), Quiz Library with 3-Mode selector (`quizzes/list.html`), Multi-type Question Editor with optional Topic tag & Short-Answer alternate answer chips (`quizzes/questions.html`), Live Session Analytics & Auto-Polling Leaderboard with Pareto Diagnostic Snapshot (`sessions/results.html`), Full Interactive Assessment Diagnostic Report (`/sessions/{id}/diagnostics`, `sessions/diagnostics.html` shared with Real CBT), Profile with 2×2 impact subgrid (`profile.html`), Institution Members & INR Billing (`institution/`), Exam Controller (`controller/`), Live Proctor Console (`proctor/`), and Super Admin Governance (`super_admin/`).
  - **Student & CBT Candidate Views:** Zero-login Sticky Join Form with Poka-Yoke Roll No. confirmation (`student/join.html`), Dual-Mode Quiz Runner (`student/take.html` supporting Class Test batch submit and Learning Mode stepper/powerup dock), Itemized Scorecard (`student/results.html`), and Real CBT Check-In, Admit Card, NTA 5-State Runner, Concealed Submitted Receipt & Published Scorecard (`cbt/`).
- **Static Assets & CSP Level 3 Compliance (`frontend/static/`):**
  - Deep Purple & Cyan EdTech stylesheet (`css/style.css?v=3.0.11`) with CSS custom properties, mobile/tablet responsive breakpoints, and accessible contrast ratios.
  - Unified Vanilla JS controller (`js/app.js?v=3.0.11`) containing 100% of DOM behavior (zero inline `onclick`/scripts): Poka-Yoke modals, double-submit button lock, dynamic question-type validator switcher, Short-Answer alias chips, AJAX profile/password forms, interactive Learning Mode state machine + Web Audio API tone synthesizer, NTA 5-state CBT runner, Diagnostic cross-filters, and 4s visibility-aware live polling monitors (`initSessionResultsMonitor`, `initControllerCbtMonitor`, `initProctorConsoleMonitor`, `initCbtSubmittedMonitor`, `initInstitutionMembersMonitor`).

### 2.2 Middleware, Cache-Control & Hybrid Security (`backend/main.py` & `backend/middleware/auth.py`)
- **Hybrid Security Model (`ADR-004`):**
  - Instructors register and log in via email and salted native `bcrypt` password hashing; authenticated identity is stored in tamper-proof HTTP-only cookies signed via `itsdangerous.URLSafeTimedSerializer`.
  - Multi-instructor tenant ownership is enforced (`Quiz.creator_id`), blocking unauthorized access (`HTTP 403`) across dashboard, quizzes, questions, and sessions (`DEF-011`).
  - Students enter sessions ephemerally via Name, uppercased Roll Number (`student_identifier`), and 6-character PIN without account creation friction.
- **Automated Cache-Control Middleware (`DEF-009` & `DEF-020`):**
  - `/static/*` responses return `Cache-Control: no-cache, must-revalidate` so frontend asset updates take effect immediately.
  - All dynamic HTML SSR responses return `Cache-Control: no-store, no-cache, must-revalidate, max-age=0` and `Pragma: no-cache`, preventing browser Back-Forward Cache (bfcache) from leaking prior authenticated views after `/auth/logout`.

### 2.3 Domain Service Layer (`backend/services/`)
- **`AuthService`:** Manages registration, bcrypt credential authentication, onboarding `login_count` tracking, display name updates, and password changes without leaking cross-domain queries (`DEF-012`).
- **`QuizService`:** Enforces canonical multi-whitespace sanitization, Search-Before-Add uniqueness, 3-mode persistence (`learning`, `class_test`, `cbt`, aliasing legacy `assessment`), `allow_cbt_mode` entitlement gating (`HTTP 402`), and `institution_id`/`creator_id` scoping.
- **`QuestionService`:** Manages MCQ (2–6 options JSON), True/False, and Short Answer items (up to 10 normalized `accepted_answers` aliases + optional `topic` metadata tag), verifying answer-in-options integrity, `paper_locked` CBT guards, and per-quiz unique question text.
- **`SessionService`:** Generates collision-free 6-character codes (omitting ambiguous `0, O, 1, I`), enforces `status == 'active'` lifecycle locks (`DEF-016`), strips `correct_answer` from student payloads, executes batch grading, aggregates session leaderboards/question stats, delegates diagnostic aggregation to `DiagnosticService`, and computes unified instructor KPIs (`get_instructor_stats()` SSOT).
- **`DiagnosticService` (`backend/services/diagnostic_service.py`):** Unified pure-Python aggregator (`build_assessment_diagnostics()`) shared by `SessionService` and `CBTService` computing `< 50%` Struggling / `50–74%` Developing / `>= 75%` Proficient trouble breakdowns per Student, Topic (`"General"` fallback), and Question Type (Pareto worst-first), plus RFC-4180 CSV and block-paginated Courier PDF exports.
- **`GradingService`:** Performs whitespace-trimmed, case-insensitive (`strip().casefold()`) auto-grading across question types (matching any canonical alias in `accepted_answers` for `short_answer`), cleanly grading unattempted items as `0` pts (`DEF-017`).
- **`GameService`:** Powers **Dual Assessment Modes** — deterministic per-participant option shuffling (`get_shuffled_options`), Learning Mode 3-streak powerup rewards (`MAX_POWERUPS = 3`, draw-without-replacement across `fifty_fifty`, `double_surge`, `second_chance` per `DEF-019`), Spaced Retrieval 3-question cooldown + Final Redemption Round, HTTP `403` enforcement against powerups in Assessment Mode, and in-place SQL `UPDATE` on existing `Submission` rows (`uq_participant_question`).

### 2.4 Data Access & Persistence Layer (`backend/repositories/` & `backend/database.py`)
- **SQLAlchemy 2.0 ORM:** **16 declarative entities** in `backend/db_models.py` (`User`, `Quiz`, `Question`, `Session`, `Participant`, `Submission`, `Institution`, `InstitutionMembership`, `InstitutionInvite`, `SubscriptionPlan`, `Subscription`, `AuditLog`, `CBTExamConfig`, `CBTRegistration`, `CBTResponse`, `ProctorEvent`) with dialect-safe `func.lower()` functional unique indexes (PostgreSQL + SQLite parity, `0` `COLLATE NOCASE`) and strict foreign key cascading (`ON DELETE CASCADE` / `SET NULL`).
- **7 Repositories + 11 Domain Services + CSP3 / Rate-Limit Middleware:** Cleanly separated API routers (`7` REST modules), SSR web routes (`6` route modules across `33` templates), rate-limiting (`429`), anti-bfcache headers, and SSOT statistics (`SessionService.get_instructor_stats()`).
- **Engine Interoperability:** Configured for PostgreSQL in production (`DATABASE_URL`) or SQLite in local dev/test with `PRAGMA foreign_keys = ON`, WAL journaling, and thread-check compatibility (`DEF-001`).
- **Alembic Migrations:** Thirteen versioned DDL scripts tracked under `alembic/versions/` (head `f4a9c2e81b15`, `0` `COLLATE NOCASE`).
- **Health Observability:** `GET /health` and `GET /api/health` return JSON readiness status.

---

## 3. Data Flow Diagrams

### 3.1 Quiz Creation Flow (Q06 & Canonical Ingress Protected)

```mermaid
sequenceDiagram
    participant T as Instructor (Web)
    participant R as Router (/quizzes)
    participant S as QuizService
    participant Rep as QuizRepository
    participant D as Database

    T->>R: POST /quizzes {title, description, mode}
    R->>S: create_quiz(QuizCreate, creator_id)
    S->>S: Tier 2 Validation (Collapse whitespace, check non-empty)
    S->>Rep: find_by_title(canonical_title)
    Rep->>D: SELECT WHERE lower(title) = lower(:clean)
    alt Title Exists (Search Before Add)
        D-->>Rep: Found record
        Rep-->>S: Record
        S-->>R: HTTP 409 Conflict
        R-->>T: Re-render with Error Banner
    else Title Unique
        D-->>Rep: None
        S->>Rep: create(title, description, mode, creator_id)
        Rep->>D: INSERT INTO quizzes (func.lower(title) tenant UNIQUE)
        D-->>Rep: Success
        Rep-->>S: Quiz entity
        S-->>R: 201 Created / 303 Redirect
        R-->>T: Redirect to /quizzes
    end
```

### 3.2 Student Session Entry & Lifecycle Flow (Q06 Protected)

```mermaid
sequenceDiagram
    participant St as Student (Web)
    participant R as Router (/join)
    participant S as SessionService
    participant Rep as SessionRepository
    participant D as Database

    St->>R: POST /join {session_code, name, student_id}
    R->>S: join_session(code, name, student_id)
    S->>Rep: get_session_by_code(code)
    alt Session Ended or Missing
        S-->>R: HTTP 400 / 404
        R-->>St: Flash Warning / Danger Alert
    else Session Active
        S->>Rep: get_participant(session_id, clean_upper_id)
        alt Roll Number Already Joined (Search Before Add)
            Rep-->>S: Found participant
            S-->>R: HTTP 409 Conflict
            R-->>St: Re-render /join preserving name, clearing & autofocusing Roll No.
        else New Participant
            S->>Rep: create_participant(session_id, name, student_id)
            Rep->>D: INSERT INTO participants (uq_session_participant checked)
            D-->>Rep: Success
            Rep-->>S: Participant record
            S-->>R: 303 Redirect
            R-->>St: Redirect to /session/{code}/take?participant_id={id}
        end
    end
```

---

## 4. Q06 Anti-Duplicate Defense Traceability

| Tier | Quality Defense Layer | Architectural Implementation |
|------|-----------------------|------------------------------|
| **Tier 1 (Storage)** | Relational Integrity | Dialect-safe functional & composite constraints: `ix_users_email`, `uq_institution_quiz_title_ci`, `uq_unscoped_quiz_title_ci`, `ix_sessions_session_code`, `uq_quiz_question_text_ci`, `uq_session_participant`, `uq_participant_question`, `uq_user_institution_membership`, `uq_cbt_session_user`, `uq_cbt_session_roll`, `uq_cbt_participant_question`, `ix_audit_logs_idempotency_key`. Learning Spaced Retries and CBT Autosave execute `UPDATE`/upsert in place (`0` duplicate rows). |
| **Tier 2 (Pre-Add)** | Input Sanitization | Pydantic validators (`backend/models.py`) collapse internal multi-whitespace (`" ".join(v.split())`), trim bounds, and enforce MCQ answer consistency. |
| **Tier 3 (Service)** | Search-Before-Add | Canonical pre-insert checks in `AuthService`, `QuizService`, `QuestionService`, and `SessionService` returning HTTP `409` early, plus `Session.status == 'active'` guards (`DEF-016`). |
| **Tier 4 (Poka-Yoke)** | User Interface Guard | Confirmation modals (`_confirm_modal.html`), double-submit button lock, sticky join error recovery (`DEF-014`), and 3-question cognitive cooldown on Learning Mode retries. |
