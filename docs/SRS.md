# Software Requirements Specification (SRS)

**Project:** Online Quiz System (**QuizzUp**) — Q06: Reduce Duplicate Entries  
**Course:** BBAT104 — Fundamentals of Total Quality Management (TQM)  
**Student:** Saksham Singh Saloni (Roll No: AU-24-5271)  
**Academic Session:** 2026–27  
**Version:** 3.1 (Multi-Tenant SaaS, 3 Modes, INR Billing, Proctored Real CBT, Multi-Alias Short Answer, Topic Diagnostics, PG/SQLite Parity & 152-Test QA Suite)  
**Date:** 2026-12-16  

---

## 1. Introduction

### 1.1 Purpose
This document specifies the functional and non-functional requirements for the **Online Quiz System (QuizzUp)**, a unified academic web application enabling instructors to author and administer assessments and students to participate with automated, objective grading.

In strict compliance with the TQM engineering pipeline, this specification is **empirically derived from formal stakeholder analysis** and **Voice of the Stakeholder (VoS)** translation. The system centers on **Quality Goal Q06 (Reduce Duplicate Entries)** through a multi-tiered defensive architecture (**Poka-Yoke**, canonical input sanitization, Search-Before-Add collision checks, and database-level uniqueness/collation constraints).

### 1.2 Scope
The Online Quiz System encompasses:
- A **backend server** (FastAPI + Uvicorn) owning application routing, relational persistence, tenant ownership checks, multi-tier Q06 validation, auto-grading, and gamified Learning Mode mechanics.
- A **relational persistence layer** (SQLAlchemy 2.0 ORM + `13` Alembic migrations over PostgreSQL/SQLite WAL) enforcing primary keys, dialect-safe `func.lower()` unique indexes (`0 NOCASE`), and foreign key cascading rules.
- A **web-based SSR & interactive interface** (**QuizzUp** via `33` Jinja2 templates, Deep Purple/Cyan CSS3, and CSP Level 3 compliant Vanilla JS) supporting zero-install desktop and mobile participation.
- An **automated and manual QA verification harness** (**152 automated pytest tests across `16` modules + `36` manual browser scenarios = `188` verified checks**).

### 1.3 Stakeholder Foundation & Voice Traceability
In alignment with Stages 1 and 2 of the TQM pipeline, all requirements trace from **12 registered stakeholder groups (`SH-01`–`SH-12`)** and **33 verified stakeholder voices (`VoS-01`–`VoS-33`)** across **13 implemented modules (`M01`–`M13`)** (`§8` specifies Phases 1–6 multi-tenant SaaS & Real CBT extensions delivered in `v3.0`):
- **Reference Document 1:** [Stakeholder Register & Module Matrix (docs/stakeholders.md)](stakeholders.md) (`SH-01`–`SH-12`, `M01`–`M13` Verified `v3.0`)
- **Reference Document 2:** [Voice of the Stakeholder & CTQ Translation (docs/voice-of-stakeholder.md)](voice-of-stakeholder.md) (`VoS-01`–`VoS-33` Verified `v3.0`)
- **Reference Document 3:** [QuizzUp v3.0 Phased Implementation Roadmap (docs/roadmap-v3.md)](roadmap-v3.md) (Phases 0–6)

| Stakeholder ID | Role | Key TQM Interest | Originating Voices |
| :--- | :--- | :--- | :--- |
| **SH-01** | Teacher / Instructor | Auth & profile security; duplicate quiz/question prevention; deletion safety nets; live analytics | `VoS-01`, `VoS-02`, `VoS-03`, `VoS-04`, `VoS-18`, `VoS-19`, `VoS-21` |
| **SH-02** | Student / Participant | Fair normalized grading; idempotent joins & submissions; Dual Mode learning & spaced recovery | `VoS-05`, `VoS-06`, `VoS-07`, `VoS-19`, `VoS-20` |
| **SH-03** | Quality Manager / QA Lead | Quality governance; QA defect logging (`DEF-001`–`DEF-026`); HOQ, FMEA, pre-release QA defect analysis & QA release gates | `VoS-08`, `VoS-09`, `VoS-10` |
| **SH-04** | Institution / Assessment Governance | Relational integrity; ISO 8601 audit timestamps; answer-key omission & option shuffling | `VoS-11`, `VoS-12` |
| **SH-05** | Software Engineering Team | Three-tier decoupling; canonical pre-add validation; CSP Level 3 & bfcache safety | `VoS-13`, `VoS-14` |
| **SH-06** | System Administrator / Platform Ops | Concurrency support; 13 reproducible Alembic migrations; `/health` probes | `VoS-15`, `VoS-16`, `VoS-17` |

### 1.4 Definitions and Abbreviations
| Term | Definition |
| :--- | :--- |
| **CRUD** | Create, Read, Update, Delete operations |
| **Q06** | Quality Goal 06 — Reduce Duplicate Entries |
| **VoS / VoC**| Voice of the Stakeholder / Voice of the Customer |
| **CTQ** | Critical to Quality metric |
| **Poka-Yoke**| Mistake-proofing mechanisms designed to prevent human or operational error |
| **SRS** | Software Requirements Specification |
| **API / SSR** | Application Programming Interface (REST JSON) / Server-Side Rendered HTML |
| **FMEA / SQC** | Failure Mode and Effects Analysis / Statistical Quality Control |
| **PDCA** | Plan-Do-Check-Act continuous improvement (Kaizen) cycle |

---

## 2. Overall System Description

### 2.1 System Architecture Overview

```mermaid
flowchart TD
    subgraph Clients["Web Clients (Browser — QuizzUp)"]
        TC["🧑‍🏫 Instructor Portal\n(/dashboard, /quizzes, /sessions, /profile)"]
        SC["🧑‍🎓 Student Portal\n(/join, /session/{code}/take, /results)"]
    end

    subgraph Backend["Backend Application (FastAPI + Uvicorn)"]
        MW["Middleware Layer\n(Auth Cookies + no-store Anti-bfcache)"]
        WEB["SSR Web Router\n(auth_routes, teacher_routes, student_routes)"]
        API["REST API Layer\n(/api/auth, /api/quizzes, /api/questions, /api/sessions, /health)"]
        SVC["Service Layer\n(AuthService, QuizService, QuestionService, SessionService,\nGradingService, GameService, DiagnosticService, CBTService)"]
        REPO["Repository Layer\n(SQLAlchemy 2.0 ORM)"]
    end

    DB[("Relational Database\n(PostgreSQL Prod / SQLite WAL Dev\nPK, FK CASCADE, func.lower() UNIQUE)")]

    TC -->|HTTP Cookie| MW
    SC -->|Ephemeral PIN / AJAX| MW
    MW --> WEB
    MW --> API
    WEB --> SVC
    API --> SVC
    SVC --> REPO
    REPO --> DB
```

### 2.2 Key Design Principles
1. **Separation of Concerns:** UI presentation (`templates/`, CSP Level 3 `app.js`) is isolated from domain services (`services/`) and ORM repositories (`repositories/`).
2. **Server-Side Authority:** Client inputs are untrusted. Duplicate detection, `creator_id` authorization, session lifecycle enforcement, option shuffling, and grading execute server-side.
3. **Defense-in-Depth (Q06):** Duplicate reduction is enforced across four tiers:
   - *Tier 1 (Database):* `PRIMARY KEY`, composite `UNIQUE` keys, and dialect-safe `func.lower()` functional unique indices.
   - *Tier 2 (Boundary):* Pydantic schemas collapsing internal whitespace (`" ".join(v.split())`), enforcing bounds, and checking MCQ options.
   - *Tier 3 (Service):* Canonical Search-Before-Add checks returning `HTTP 409 Conflict` early.
   - *Tier 4 (Client Poka-Yoke):* Modal confirmations (`data-confirm`), double-submit button lock, sticky join error recovery, and 3-question cooldowns.
4. **Referential Integrity & Tenant Isolation:** Quizzes belong to an instructor (`creator_id`, `ON DELETE SET NULL`), while quiz children cascade (`ON DELETE CASCADE`) to leave zero orphaned rows.

---

## 3. Functional Requirements

### 3.0 Authentication & Session Security

| ID | Requirement Specification | Source Voice | Priority | Target Release |
| :--- | :--- | :--- | :--- | :--- |
| **FR-AUTH-01** | **Instructor Account Registration:** Instructors register with name, email, and password ($\ge 6$ chars). Emails are validated, trimmed, lowercased, and checked against existing records to reject duplicate signups with HTTP 409. Passwords are stored using salted native `bcrypt`, with initial `login_count = 0` driving a first-time welcome greeting (`DEF-010`). | `VoS-21` (SH-01) | Must | Review 2 |
| **FR-AUTH-02** | **Instructor Authentication & Cookie Issuance:** Instructors log in using email and password, receiving a tamper-proof `itsdangerous` HTTP-only signed session cookie (`quiz_session`) and incrementing `login_count`. | `VoS-21` (SH-01) | Must | Review 2 |
| **FR-AUTH-03** | **Session Invalidation & Anti-bfcache Protection:** Logging out clears the `quiz_session` cookie across `path="/"`, and FastAPI HTTP middleware attaches `Cache-Control: no-store, no-cache, must-revalidate, max-age=0` and `Pragma: no-cache` on dynamic HTML routes so browser Back-button navigation never leaks stale authenticated state (`DEF-020`). | `VoS-21` (SH-01) | Must | Review 4 |

### 3.1 Quiz Management

| ID | Requirement Specification | Source Voice | Priority | Target Release |
| :--- | :--- | :--- | :--- | :--- |
| **FR-01** | **Create Quiz:** Authenticated instructors create quizzes with a canonicalized title (multi-whitespace collapsed), optional description, delivery mode (`class_test`, `learning`, or `cbt` — with legacy `"assessment"` normalized to `"class_test"`), owning `institution_id`, and `creator_id` (`DEF-011`). Duplicate titles within the same tenant are intercepted case-insensitively (`DEF-013`). | `VoS-01` (SH-01) | Must | Review 2+ |
| **FR-02** | **List Quizzes (Tenant-Scoped):** Instructors view only their own quizzes with ID, title, description, mode badge, real-time question count, and creation timestamp (`DEF-011`). | `VoS-04` (SH-01) | Must | Review 2 |
| **FR-03** | **Update Quiz:** Instructors update quiz title, description, and mode. Title modifications run canonical duplicate detection against other quizzes. | `VoS-01` (SH-01) | Must | Review 2 |
| **FR-04** | **Delete Quiz:** Owners can delete a quiz after confirming an interactive Poka-Yoke modal (`403 Forbidden` for non-owners per `DEF-011`). Deletion cascades to all child questions, sessions, participants, and submissions. | `VoS-03` (SH-01), `VoS-11` (SH-04) | Must | Review 2 |

### 3.2 Question Management

| ID | Requirement Specification | Source Voice | Priority | Target Release |
| :--- | :--- | :--- | :--- | :--- |
| **FR-05** | **Add Question to Quiz:** Owners add questions (`mcq`, `true_false`, `short_answer`) with points ($1\text{–}100$), order index, optional `topic` concept tag (defaulting to `"General"` in diagnostics), options list ($2\text{–}6$ for MCQ), primary `correct_answer`, and up to `10` canonical `accepted_answers` aliases for `short_answer`. Search-Before-Add blocks duplicate prompts within the same `quiz_id`. | `VoS-02` (SH-01), `VoS-14` (SH-05) | Must | Review 2+ |
| **FR-06** | **List Questions by Quiz:** System retrieves ordered questions for a quiz (enforcing instructor ownership on teacher web views). | `VoS-02` (SH-01) | Must | Review 2 |
| **FR-07** | **Update Question:** Instructors modify prompt text, optional `topic`, options, answer key/`accepted_answers`, and points; validates that MCQ answer key remains in options and blocks intra-quiz duplicate prompts. | `VoS-02` (SH-01), `VoS-14` (SH-05) | Must | Review 2+ |
| **FR-08** | **Delete Question:** Owners remove individual questions after explicit Poka-Yoke modal confirmation, cascading to child submissions. | `VoS-03` (SH-01), `VoS-11` (SH-04) | Must | Review 2 |

### 3.3 Live Session, Evaluation & Learning Engine

| ID | Requirement Specification | Source Voice | Priority | Target Release |
| :--- | :--- | :--- | :--- | :--- |
| **FR-09** | **Start & End Quiz Session:** Owners initiate live sessions generating collision-free 6-character alphanumeric codes (omitting ambiguous `0, O, 1, I`) and can terminate active sessions (after confirmation modal) to block subsequent joins or submissions (`DEF-016`). | `VoS-03`, `VoS-06` | Must | Reviews 2–4 |
| **FR-10** | **Ephemeral Student Join:** Students join active sessions with Name and Roll Number (`student_identifier` uppercased) without accounts. Closed sessions reject joins (`400`); duplicate Roll Numbers in the same session are rejected (`409` API / sticky SSR form preserving Name while clearing & autofocusing Roll No. per `DEF-014`). | `VoS-06` (SH-02) | Must | Reviews 2–4 |
| **FR-11** | **Submit Answer & Integrity Lock:** In Assessment Mode, participants submit batch answers (including skipped/unanswered items per `DEF-017`). Closed sessions reject submissions (`DEF-016`); repeat submissions by the same participant are blocked (`HTTP 409`). Student question fetch payloads strip `correct_answer` and deterministically shuffle choices (`get_shuffled_options`). | `VoS-06`, `VoS-11` | Must | Reviews 2–4 |
| **FR-12** | **Automated Objective Grading:** `GradingService` evaluates MCQ, True/False, and multi-answer `short_answer` responses (up to `10` normalized canonical aliases via `accepted_answers_json`) using whitespace-trimmed, case-insensitive comparison (`strip().casefold()`), cleanly scoring blank items as $0$ points (`"No answer provided."`). | `VoS-05` (SH-02) | Must | Reviews 2–4 |
| **FR-13** | **Student Scorecard & Breakdown:** Students immediately view Total Score, Max Score, Accuracy Percentage, itemized response breakdown, and (in Learning Mode) Peak Streak and Powerups Used. | `VoS-07` (SH-02) | Must | Reviews 2–4 |
| **FR-14** | **Instructor Analytics, Live Sync & Diagnostic Report:** Instructors inspect session counts, completion totals, average/highest score, ranked leaderboard, item-wise accuracy bars (`4 s` live polling per `DEF-015`), and the **Assessment Diagnostic Report** (`/sessions/{id}/diagnostics`) pinpointing `< 50%` Struggling students, Topics (`"General"` fallback), and Question Types (Pareto worst-first) with clickable cross-filters and RFC-4180 CSV / block-paginated PDF exports. | `VoS-04` (SH-01) | Should | Reviews 3–4 |
| **FR-15** | **Instructor Profile & Account Management:** Instructors view unified Teaching Activity & Impact metrics (`SessionService.get_instructor_stats` SSOT shared with `/dashboard` per `DEF-012`), update display name via AJAX (`1–100` chars), and securely change password via current `bcrypt` verification. | `VoS-18` (SH-01) | Should | Review 4 |
| **FR-16** | **Dual Assessment Modes:** Instructors configure quizzes as **Assessment Mode** (summative proctored exam, deterministic shuffling, batch submit, zero powerups/retries) or **Learning Mode** (interactive single-question stepper, instant feedback per `DEF-018`, streak counter, powerups, and Web Audio toggle). | `VoS-19` (SH-01, SH-02) | Must | Review 4 |
| **FR-17** | **Gamified Powerup & Spaced Retrieval Engine:** In Learning Mode, 3 consecutive correct answers award a distinct unearned powerup (drawing without replacement per `DEF-019`) up to `MAX_POWERUPS = 3`: `fifty_fifty` (masks 2 distractors), `double_surge` (2× question points), and `second_chance` (requires $\ge 3$ question cooldown gap or Final Redemption Round, reshuffles options with `attempt=2`, and executes in-place SQL `UPDATE` on the existing `Submission` row preserving `uq_participant_question`). | `VoS-20` (SH-02) | Must | Review 4 |

### 3.4 Q06 Quality Goal Requirements (Reduce Duplicate Entries)

| ID | Quality Feature | Requirement Specification | Source Voice | Priority |
| :--- | :--- | :--- | :--- | :--- |
| **FR-Q1** | **Unique ID Constraints** | Database enforces uniqueness: `users.email` UNIQUE, tenant-scoped `UNIQUE(institution_id, lower(title))`, `sessions.session_code` UNIQUE, `UNIQUE(quiz_id, lower(question_text))`, `UNIQUE(session_id, student_identifier)`, `UNIQUE(participant_id, question_id)`. | `VoS-01`, `VoS-06`, `VoS-11`, `VoS-21` | Must |
| **FR-Q2** | **Pre-add Validation** | Pydantic v2 schemas intercept mutations at the boundary, collapsing multi-whitespace on titles/questions, rejecting empty strings, enforcing bounds ($1 \le \text{points} \le 100$, $2 \le \text{options} \le 6$), and verifying MCQ answer presence. | `VoS-14` (SH-05) | Must |
| **FR-Q3** | **Search Before Add** | Service/repository queries audit emails, canonicalized quiz titles, scoped question prompts, and active session roll numbers prior to inserts/updates, returning `HTTP 409 Conflict` early. | `VoS-01`, `VoS-02`, `VoS-21` | Must |
| **FR-Q4** | **Confirmation Dialogs** | Destructive operations (deleting quizzes/questions, ending sessions) and batch exam submissions present client-side Poka-Yoke modals (`_confirm_modal.html`) plus double-submit button locks. | `VoS-03`, `VoS-06` | Must |

---

## 4. Non-Functional Requirements (NFRs)

| ID | Category | Specification & CTQ Target | Source Voice | Priority |
| :--- | :--- | :--- | :--- | :--- |
| **NFR-01** | **Data Integrity** | Foreign keys enforce `ON DELETE CASCADE` (quizzes $\rightarrow$ questions/sessions $\rightarrow$ participants $\rightarrow$ submissions) and `ON DELETE SET NULL` (`users` $\rightarrow$ `quizzes`). Zero orphaned child rows remain. | `VoS-11` (SH-04) | Must |
| **NFR-02** | **Auditability** | All tables record standardized ISO 8601 UTC timestamps (`created_at`, `updated_at`, `started_at`, `ended_at`, `joined_at`, `submitted_at`). | `VoS-12` (SH-04) | Must |
| **NFR-03** | **Evaluation Fairness** | Automated grading normalizes whitespace and Unicode casing via `strip().casefold()`. False negative rate $= 0\%$; omitted answers cleanly yield $0$ pts. | `VoS-05` (SH-02) | Must |
| **NFR-04** | **Architectural Decoupling & CSP** | Strict API $\rightarrow$ Service $\rightarrow$ Repository separation (`services/` has zero SQL; `repositories/` has zero HTTP/UI); frontend complies with CSP Level 3 (zero inline handlers or embedded scripts). | `VoS-13` (SH-05) | Must |
| **NFR-05** | **Concurrency & Scalability** | Supports concurrent multi-user sessions via PostgreSQL connection pooling or SQLite WAL mode + `check_same_thread=False`. Write lock failures $= 0$. | `VoS-15` (SH-06) | Must |
| **NFR-06** | **Schema Versioning** | Database DDL changes are strictly tracked via Alembic migrations (**13 versioned revisions** under `alembic/versions/`, head `f4a9c2e81b15`). | `VoS-16` (SH-06) | Must |
| **NFR-07** | **Observability & Cache Control** | `GET /health` and `GET /api/health` return `200 OK` JSON readiness payloads in $< 50\text{ ms}$; static assets serve `no-cache, must-revalidate` while dynamic HTML serves `no-store`. | `VoS-17` (SH-06) | Must |
| **NFR-08** | **Testability & QA Coverage** | Comprehensive test harness maintains **$100\%$ pass rate** across **152 automated pytest tests** (`16` modules) and **36 manual test cases** (**188 total verified checks**). | `VoS-10` (SH-03) | Must |

---

## 5. External Interface Requirements

### 5.1 User Interfaces (**QuizzUp** Web Application)
- **Instructor & Tenant Consoles:** Responsive Deep Purple/Cyan interface (`style.css?v=3.0.11`, `app.js?v=3.0.11`) for registration (`/auth/register`), login, isolated dashboard KPIs, quiz authoring with 3-mode toggles, question editor (with optional topic tag & multi-alias short-answer chips), live auto-polling session analytics & Diagnostic Reports, profile management, Org Members/Billing, CBT Controller, Live Proctor Console, and Super Admin governance.
- **Student & Candidate Portals:** Mobile-first sticky PIN join screen (`/join`) with Roll No. Poka-Yoke confirmation modal, mode-aware quiz workspace (`/session/{code}/take`) for Class Test and Learning Mode (powerups + Second Chance modal), NTA 5-state Real CBT runner (`/cbt/checkin`, `/cbt/{code}/take`), and itemized/official scorecards.

### 5.2 Software Interfaces
- **FastAPI Framework:** REST endpoints (`/api/auth`, `/api/quizzes`, `/api/questions`, `/api/sessions`, `/health`, `/api/health`) and SSR HTML routes (`frontend/routes/`).
- **Relational Persistence Engine:** SQLAlchemy 2.0 ORM supporting PostgreSQL (`psycopg2-binary`) or SQLite (`PRAGMA foreign_keys = ON`).
- **Alembic Engine:** Automated schema upgrades via `alembic upgrade head`.

---

## 6. Data Model & Integrity Constraints (`backend/db_models.py`)

| Table Name | Primary Key | Foreign Keys & Cascade Rules | Uniqueness Constraints (Q06 Tier 1) | Key Columns & Modifiers |
| :--- | :--- | :--- | :--- | :--- |
| `users` | `id` (INTEGER PK) | None | `ix_users_email` (`email` UNIQUE) | `password_hash`, `name`, `role` (`'teacher'`), `platform_role` (`'user'`\|`'super_admin'`), `login_count` (`INTEGER DEFAULT 0`), `created_at` |
| `quizzes` | `id` (INTEGER PK) | `creator_id` $\rightarrow$ `users(id)` `ON DELETE SET NULL`, `institution_id` $\rightarrow$ `institutions(id)` `ON DELETE CASCADE` | `uq_institution_quiz_title_ci` / `uq_unscoped_quiz_title_ci` | `description`, `mode` (`learning`\|`class_test`\|`cbt`, default `'class_test'`), `created_at`, `updated_at` |
| `questions` | `id` (INTEGER PK) | `quiz_id` $\rightarrow$ `quizzes(id)` `ON DELETE CASCADE` | `uq_quiz_question_text_ci` (`quiz_id`, `func.lower(question_text)`) | `question_type`, `topic`, `options_json`, `correct_answer`, `accepted_answers_json`, `points`, `order_index` |
| `sessions` | `id` (INTEGER PK) | `quiz_id` $\rightarrow$ `quizzes(id)` `ON DELETE CASCADE` | `ix_sessions_session_code` (`session_code` UNIQUE) | `status` (`'active'`\|`'scheduled'`\|`'ended'`), `started_at`, `ended_at` |
| `participants`| `id` (INTEGER PK) | `session_id` $\rightarrow$ `sessions(id)` `ON DELETE CASCADE`, `user_id` $\rightarrow$ `users(id)` `SET NULL` | `uq_session_participant` (`session_id`, `student_identifier` UNIQUE) | `student_name`, `joined_at`, `game_state_json`, `server_deadline_utc`, `last_heartbeat_at`, `attempt_status`, `time_extension_minutes` |
| `submissions` | `id` (INTEGER PK) | `participant_id` $\rightarrow$ `participants(id)` `ON DELETE CASCADE`<br>`question_id` $\rightarrow$ `questions(id)` `ON DELETE CASCADE` | `uq_participant_question` (`participant_id`, `question_id` UNIQUE) | `answer_text`, `is_correct`, `points_awarded` (`FLOAT`, default `0.0`), `submitted_at` |

---

## 7. End-to-End Requirements Traceability Matrix

| Voice ID | Stakeholder | Requirement ID | System Component / Module | Verification Evidence | Status |
| :--- | :--- | :--- | :--- | :--- | :---: |
| **VoS-01** | SH-01 (Teacher) | `FR-01`, `FR-03`, `FR-Q3` | `backend/services/quiz_service.py`, `backend/models.py` | `test_api_q06_search_before_add_rejects_duplicate_quiz`, `test_quiz_creation_rejects_multi_space_and_casing_duplicates` | ✅ Verified |
| **VoS-02** | SH-01 (Teacher) | `FR-05`, `FR-07`, `FR-Q3` | `backend/services/question_service.py` | `test_api_q06_search_before_add_rejects_duplicate_question`, `test_question_creation_rejects_multi_space_and_casing_duplicates` | ✅ Verified |
| **VoS-03** | SH-01 (Teacher) | `FR-04`, `FR-08`, `FR-09`, `FR-Q4` | `frontend/static/js/app.js`, `_confirm_modal.html` | `TC-MAN-07` (Confirmation Modals), end-session eviction checks | ✅ Verified |
| **VoS-04** | SH-01 (Teacher) | `FR-02`, `FR-14` | `backend/api/quizzes.py`, `frontend/routes/teacher_routes.py` | `test_api_list_quizzes`, `test_multi_instructor_quiz_authorization_guard`, `test_session_results_page_renders_live_sync_monitor` | ✅ Verified |
| **VoS-05** | SH-02 (Student) | `FR-12`, `NFR-03` | `backend/services/grading_service.py` | `test_short_answer_case_insensitivity`, `test_short_answer_whitespace_trimming`, `test_submit_answers_with_unanswered_questions_succeeds` | ✅ Verified |
| **VoS-06** | SH-02 (Student) | `FR-10`, `FR-11`, `FR-Q1` | `backend/services/session_service.py`, `student_routes.py` | `test_q06_unique_participant_per_session_constraint`, `test_duplicate_submission_rejected`, `test_join_form_duplicate_preserves_student_name_and_clears_id` | ✅ Verified |
| **VoS-07** | SH-02 (Student) | `FR-13` | `frontend/templates/student/results.html` | `test_student_web_flow`, `test_session_results_analytics`, `TC-MAN-24` | ✅ Verified |
| **VoS-08** | SH-03 (QA Lead) | `SRS §1.3`, `SRS §7` | `docs/` (`stakeholders.md` $\rightarrow$ `SRS.md`) | Bidirectional document consistency & traceability audit | ✅ Verified |
| **VoS-09** | SH-03 (QA Lead) | Empirical TQM Data | `docs/testing.md`, `docs/defect-log.md`, `tqm/` | JUnit XML (`automated-results.xml`), 26 closed QA defects (`DEF-001`–`DEF-026`), HOQ, FMEA, pre-release QA Pareto/Fishbone, PDCA | ✅ Verified |
| **VoS-10** | SH-03 (QA Lead) | `NFR-08` | `tests/` (152 automated tests across 16 modules) | `pytest tests/ --junitxml=test-results/automated-results.xml -v` (**152/152 passed**, **36/36 manual**) | ✅ Verified |
| **VoS-11** | SH-04 (Institution) | `NFR-01`, `FR-16` | `backend/db_models.py`, `backend/services/session_service.py` | `test_foreign_key_cascade_deletion`, `test_get_session_questions_omits_answers`, `test_deterministic_option_shuffling` | ✅ Verified |
| **VoS-12** | SH-04 (Institution) | `NFR-02` | `backend/db_models.py`, `backend/repositories/` | `test_tables_created_successfully` (schema inspection across all `16` ORM tables) | ✅ Verified |
| **VoS-13** | SH-05 (Engineering) | `NFR-04` | `backend/` & `frontend/static/js/app.js` | Architectural audit + `TC-MAN-25` (CSP Level 3 zero violations) | ✅ Verified |
| **VoS-14** | SH-05 (Engineering) | `FR-Q2` | `backend/models.py` | `test_services.py` (all 7 tests), `test_api_q06_pre_add_validation_rejects_empty_title` | ✅ Verified |
| **VoS-15** | SH-06 (Platform Ops) | `NFR-05` | `backend/database.py` | SQLite WAL + `check_same_thread=False` + PostgreSQL pooling (`ADR-002`) | ✅ Verified |
| **VoS-16** | SH-06 (Platform Ops) | `NFR-06` | `alembic/versions/` | `alembic upgrade head` across all 13 sequential revisions (`f4a9c2e81b15`) | ✅ Verified |
| **VoS-17** | SH-06 (Platform Ops) | `NFR-07` | `backend/main.py` | `GET /health` & `GET /api/health` readiness probes; `test_html_and_static_cache_control_headers` | ✅ Verified |
| **VoS-18** | SH-01 (Teacher) | `FR-15` | `backend/api/auth.py`, `backend/services/session_service.py`, `profile.html` | `test_profile_page_renders_for_authenticated_teacher`, `test_dashboard_and_profile_stats_consistency_with_activity` | ✅ Verified |
| **VoS-19** | SH-01, SH-02 | `FR-16` | `backend/api/quizzes.py`, `frontend/templates/student/take.html` | `test_quiz_creation_with_modes`, `test_assessment_mode_strictly_forbids_powerups_and_retries` | ✅ Verified |
| **VoS-20** | SH-02 (Student) | `FR-17`, `FR-Q1` | `backend/services/game_service.py`, `frontend/static/js/app.js` | `test_consecutive_streaks_award_distinct_powerups`, `test_api_second_chance_cooldown_and_single_submission` | ✅ Verified |
| **VoS-21** | SH-01 (Teacher) | `FR-AUTH-01`–`03` | `backend/api/auth.py`, `frontend/routes/auth_routes.py`, `backend/main.py` | `test_register_teacher_success`, `test_registration_greeting_and_empty_dashboard_isolation`, `test_html_and_static_cache_control_headers` | ✅ Verified |

---

## 8. `v3.0` Specifications: Multi-Institutional SaaS and Real CBT

> [!NOTE]
> **Status — Implemented (`QuizzUp v3.1`):** Sections 8.1–8.5 specify the commercial SaaS, Solo Tutor, 3-Mode, Real CBT runner, live Proctoring, Controller Result Publishing, Multi-Answer Short Answer, and Assessment Diagnostic Report features now implemented across Alembic Migrations `#5`–`#13` and verified by the automated suite.

### 8.1 Implemented Three-Mode Architecture & Onboarding Paths

| Dimension | `learning` (Learning Mode) | `class_test` (Class / Unit Test) | `cbt` (Real CBT Assessment) |
| :--- | :--- | :--- | :--- |
| **Student Entry** | Account-free 6-char PIN + Roll No. | Account-free 6-char PIN + Roll No. | Verified Roster / Admit Card auth |
| **Typo / Q06 Guard** | Roll No. Confirmation Modal + `uq_session_participant` | Roll No. Confirmation Modal + `uq_session_participant` | Q06 CSV dry-run + `UNIQUE(session_id, user_id)` / `roll_number` |
| **Powerups & Retries** | Enabled (Max 3, 3-Q Cooldown) | Disabled (`HTTP 403`) | Disabled (`HTTP 403`) |
| **Timing & Persistence** | Live session bounded | Live session bounded | Server-authoritative timer + `cbt_responses` autosave/resume |
| **Result Visibility** | Immediate feedback + scorecard | Post-submit scorecard | Delayed until Exam Controller sets `results_published=True` |

### 8.2 Implemented `v3.0` Functional Requirements (Phases 1–6)

| ID | Requirement Specification | Source Voice | Delivery Phase |
| :--- | :--- | :--- | :---: |
| **FR-MODE-01** | **Three-Mode Taxonomy & `/join` Confirmation:** Expand `QuizMode` to `learning`, `class_test` (with `"assessment"` normalized as legacy API alias), and `cbt`. `/join` presents a Poka-Yoke Roll No. confirmation modal prior to submission while remaining account-free for `learning` and `class_test`. | `VoS-22` (SH-02) | Phase 1 |
| **FR-INST-01** | **Institution & Solo Educator Onboarding:** `/auth/register` offers atomic **Register an Institution** (`Institution` + Trial `Subscription` + `Institution Admin`) and **Solo Educator** (1-seat `inst_type="solo"` tenant) flows. | `VoS-23` (SH-08, SH-01) | Phase 2 |
| **FR-INST-02** | **Member Invite & Join Code Approval:** Staff (`instructor`, `exam_controller`, `proctor`) join existing tenants via tokenized invite links (`/auth/accept-invite`) or Join Code + Admin approval queue without self-assigning elevated roles. | `VoS-23` (SH-08, SH-01) | Phase 2 |
| **FR-INST-03** | **Tenant-Scoped Quiz Uniqueness:** Scope `quizzes` to `institution_id`, replacing global `quizzes.title` `UNIQUE` with `UNIQUE(institution_id, title)`. | `VoS-24` (SH-01, SH-08) | Phase 2 |
| **FR-INST-04** | **Decoupled Identity & Multi-Org Switcher:** Move roles from `User.role` into `InstitutionMembership(user_id, institution_id, role, status)` with signed cookie `institution_id` binding and `require_roles(...)` guards. | `VoS-24` (SH-01, SH-08) | Phase 2 |
| **FR-SUB-01** | **Super Admin Control Plane & KYB Gate:** Out-of-band `super_admin` users manage `/super-admin` to verify institutions (`verification_status="verified"` required before launching `cbt`), suspend abusive tenants, and audit actions. | `VoS-25` (SH-07) | Phase 3 |
| **FR-SUB-02** | **Subscription Plans & Quota Enforcement:** Enforce INR plan tiers (`free_trial` ₹0, `solo` ₹499, `starter` ₹1,999, `institutional_pro` ₹5,999, `enterprise` ₹19,999) via `PlanQuotaService` & `TenantContext` covering seat counts, quiz counts, concurrent candidates, and plan-gated CBT/proctor UI + HTTP `402/403` enforcement. | `VoS-26` (SH-12, SH-08) | Phase 3 |
| **FR-SUB-03** | **Billing Dashboard & Payment Reconciliation:** `Institution Admin` views plan usage meters on `/institution/billing`; billing events enforce idempotent reconciliation. | `VoS-26` (SH-12, SH-08) | Phase 3 |
| **FR-CBT-01** | **Verified CBT Roster & Admit Cards:** `Exam Controller` imports candidate CSVs with Q06 dry-run duplicate preview (or approves OTP self-registrations) and generates unique `admit_code` credentials. | `VoS-27` (SH-09) | Phase 4 |
| **FR-CBT-02** | **CBT Scheduling Windows & Negative Marking:** `CBTExamConfig` configures `scheduled_start_utc`, `scheduled_end_utc`, `duration_minutes`, `late_join_cutoff_minutes`, and optional `negative_marking_ratio`. | `VoS-28` (SH-09) | Phase 4 |
| **FR-CBT-03** | **Pre-Exam Paper Locking:** Once a CBT is scheduled/locked (`paper_locked=True`), edits/deletes to quiz questions or quiz mode are blocked (`HTTP 409`). | `VoS-28` (SH-09) | Phase 4 |
| **FR-CBT-04** | **Authoritative Server Timer & Auto-Finalization:** Server computes `remaining_seconds` from UTC deadline, rejects expired writes past grace interval, and auto-finalizes timed-out attempts. | `VoS-29` (SH-11) | Phase 5 |
| **FR-CBT-05** | **NTA 5-State Question Palette:** CBT player tracks `not_visited`, `not_answered`, `answered`, `marked_review`, and `answered_marked_review` (counted in evaluation) with `Save & Next`, `Clear`, `Mark for Review & Next`, and pre-submit summary. | `VoS-30` (SH-11) | Phase 5 |
| **FR-CBT-06** | **Continuous Autosave & Disconnect Resume:** Asynchronous `PUT /api/cbt/sessions/{code}/response` persists draft state; reconnects restore remaining timer, palette states, and deterministic option order without creating duplicate `Participant` rows. | `VoS-30` (SH-11) | Phase 5 |
| **FR-PROCTOR-01** | **Non-Invasive Browser Integrity Telemetry:** Record monotonic `proctor_events` (`tab_blur`, `fullscreen_exit`, `copy_attempt`, heartbeat drop/reconnect) during active `cbt` sessions (webcam/WebRTC deferred beyond `v3.0`). | `VoS-31` (SH-10) | Phase 6 |
| **FR-PROCTOR-02** | **Live Proctor Console & Audited Interventions:** Proctors monitor candidate statuses live and execute Poka-Yoke guarded actions (`Issue Warning`, audited `Extend Time`, `Force Submit / Disqualify`) logged to `audit_logs`. | `VoS-31` (SH-10) | Phase 6 |
| **FR-CTRL-01** | **Delayed Official Result Publishing:** Completed CBT sessions hold results in private review state until `Exam Controller` confirms **Publish Official Results** (`results_published=True`). | `VoS-32` (SH-09, SH-11) | Phase 6 |
| **FR-CTRL-02** | **CBT Scorecards, Official Exports & CBT Diagnostic Reports:** Once published, candidates view graded breakdown (incl. negative marks + multi-answer short answer credit); Controllers export official CSV/PDF grade sheets and inspect **Assessment Diagnostic Reports** (`/controller/sessions/{id}/diagnostics`, JSON + CSV/PDF) separating Weak Question Types and Weak Topics (treating unattempted CBT items as non-mastered without altering official negative-marked scores). | `VoS-32` (SH-09, SH-11) | Phase 6+ |
| **FR-Q5** | **Canonical Organization & Invite Deduplication:** Enforce `institutions.canonical_name` (`UNIQUE`), exclude free consumer email domains from org domain matching, and rotate `InstitutionInvite` tokens on resend. | `VoS-23` (SH-08) | Phase 2 |
| **FR-Q6** | **Webhook Idempotency & Role Escalation Prevention:** Enforce unique billing webhook `idempotency_key`; strip/reject untrusted `role` and `platform_role` form fields. | `VoS-25`, `VoS-26` | Phase 3 |
| **FR-Q7** | **Roster & Draft Response Deduplication:** Reject duplicate CSV `roll_number`/`email` entries prior to commit; enforce `UNIQUE(participant_id, question_id)` on live `cbt_responses` upserts. | `VoS-27`, `VoS-30` | Phases 4–5 |

### 8.3 Implemented `v3.0` Non-Functional Requirements

| ID | Category | Implemented Target | Delivery Phase |
| :--- | :--- | :--- | :---: |
| **NFR-09** | **Multi-Tenant Isolation** | $100\%$ of tenant APIs and SSR queries filter by validated active `institution_id`; cross-org reads/writes return `403/404`. | Phase 2 |
| **NFR-10** | **Cross-DB Uniqueness Parity** | Replaced SQLite-specific `collation="NOCASE"` with dialect-safe `func.lower()` functional indexing verified across SQLite and PostgreSQL `alembic upgrade head --sql`. | Phase 6 (`Verified v3.0`) |
| **NFR-11** | **CBT Resilience & Recovery** | Zero lost answered items across simulated network disconnect/refresh cycles; server timer governs expiration reliably. | Phase 5 |
| **NFR-12** | **Production Hardening** | Rate-limit auth/join/autosave routes, reject default `SECRET_KEY` in production mode, and attach strict HTTP `Content-Security-Policy` headers. | Phase 6 |

### 8.4 Delivered Data Model Extensions (`v3.0`–`v3.1`, Alembic Migrations `#5`–`#13`)

*Live `10` new ORM tables in `backend/db_models.py` (making **`16` ORM tables total**):* `institutions`, `institution_memberships`, `institution_invites`, `subscription_plans`, `subscriptions`, `audit_logs`, `cbt_exam_configs`, `cbt_registrations`, `cbt_responses`, and `proctor_events`, plus `questions.topic`, `questions.accepted_answers_json`, `quizzes.institution_id`, `users.platform_role`, and extended `participants` timer/status fields. See [`docs/roadmap-v3.md`](roadmap-v3.md) §4 and [`docs/database-design.md`](database-design.md).

### 8.5 Verified `v3.0` Traceability Matrix (`VoS-22` – `VoS-33`)

| Voice ID | Stakeholder | Requirement ID | Target Phase | Status |
| :--- | :--- | :--- | :---: | :---: |
| **VoS-22** | SH-02 (Learner / Student) | `FR-MODE-01`, `FR-Q4` | Phase 1 | ✅ Implemented (`v3.0`) |
| **VoS-23** | SH-08 / SH-01 | `FR-INST-01`, `FR-INST-02`, `FR-Q5` | Phase 2 | ✅ Implemented (`v3.0`) |
| **VoS-24** | SH-01 / SH-08 | `FR-INST-03`, `FR-INST-04` | Phase 2 | ✅ Implemented (`v3.0`) |
| **VoS-25** | SH-07 (Super Admin) | `FR-SUB-01`, `FR-Q6` | Phase 3 | ✅ Implemented (`v3.0`) |
| **VoS-26** | SH-12 (Billing Ops) | `FR-SUB-02`, `FR-SUB-03`, `FR-Q6` | Phase 3 | ✅ Implemented (`v3.0`) |
| **VoS-27** | SH-09 (Exam Controller) | `FR-CBT-01`, `FR-Q7` | Phase 4 | ✅ Implemented (`v3.0`) |
| **VoS-28** | SH-09 (Exam Controller) | `FR-CBT-02`, `FR-CBT-03` | Phase 4 | ✅ Implemented (`v3.0`) |
| **VoS-29** | SH-11 (CBT Candidate) | `FR-CBT-04`, `NFR-11` | Phase 5 | ✅ Implemented (`v3.0`) |
| **VoS-30** | SH-11 (CBT Candidate) | `FR-CBT-05`, `FR-CBT-06` | Phase 5 | ✅ Implemented (`v3.0`) |
| **VoS-31** | SH-10 (Proctor) | `FR-PROCTOR-01`, `FR-PROCTOR-02` | Phase 6 | ✅ Implemented (`v3.0`) |
| **VoS-32** | SH-09 / SH-11 | `FR-CTRL-01`, `FR-CTRL-02` | Phase 6 | ✅ Implemented (`v3.0`) |
| **VoS-33** | SH-06 (Platform Ops) | `NFR-10`, `NFR-12` | Phase 6 | ✅ Implemented (`v3.0`) |
