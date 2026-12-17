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
This document specifies the complete functional, non-functional, interface, data model, and traceability requirements for the **Online Quiz System (QuizzUp v3.1)** — a unified multi-tenant SaaS, classroom assessment, gamified Learning Mode, and proctored Real CBT web platform.

In strict compliance with the TQM engineering pipeline, every requirement is **empirically derived from formal stakeholder analysis** and **Voice of the Stakeholder (VoS)** translation, centered on **Quality Goal Q06 (Reduce Duplicate Entries)** through a four-tier defensive architecture (**Poka-Yoke**, canonical input normalization, Search-Before-Add collision checks, and database-level uniqueness/collation constraints).

### 1.2 Scope
The platform encompasses:
- **Backend Application (FastAPI + Uvicorn):** 7 REST API routers (`backend/api/`), 6 SSR routers (`frontend/routes/`), tenant RBAC & entitlement guards (`TenantContext`, `PlanQuotaService`), 4-tier Q06 validation, multi-alias auto-grading, gamified Learning Mode mechanics, Real CBT orchestration (`CBTService`), and Topic/Type Pareto diagnostics (`DiagnosticService`).
- **Relational Persistence Layer:** SQLAlchemy 2.0 ORM (**16 ORM entities** in `backend/db_models.py`) + **13 sequential Alembic migrations** (head `f4a9c2e81b15`) with PostgreSQL / SQLite WAL parity and dialect-safe `func.lower()` unique indexes (`0 COLLATE NOCASE`).
- **Web Presentation Layer (`QuizzUp`):** 33 Jinja2 SSR templates with Deep Purple/Cyan responsive CSS and strict Content Security Policy Level 3 (`0` inline JS handlers in `frontend/static/js/app.js`).
- **Quality Assurance Harness:** **152 automated pytest tests** (`16` modules) + **36 manual browser QA scenarios** (**188 total verified checks**).

### 1.3 Stakeholder Foundation & Voice Traceability
All requirements trace directly from **12 registered stakeholder groups (`SH-01`–`SH-12`)** and **33 verified stakeholder voices (`VoS-01`–`VoS-33`)** across **13 implemented modules (`M01`–`M13`)**:
- **Reference Document 1:** [Stakeholder Register & Module Matrix (docs/stakeholders.md)](stakeholders.md) (`SH-01`–`SH-12`, Rows `1`–`25`, `M01`–`M13`)
- **Reference Document 2:** [Voice of the Stakeholder & CTQ Translation (docs/voice-of-stakeholder.md)](voice-of-stakeholder.md) (`VoS-01`–`VoS-33`)
- **Reference Document 3:** [QuizzUp v3.0–v3.1 Implementation Roadmap (docs/roadmap-v3.md)](roadmap-v3.md)

| Stakeholder ID | Role | Key TQM Interest | Originating Voices |
| :--- | :--- | :--- | :--- |
| **SH-01** | Teacher / Instructor | Auth & profile privacy; tenant-scoped quiz/question dedupe; deletion safety nets; live analytics & diagnostics | `VoS-01`–`04`, `VoS-18`, `VoS-19`, `VoS-21`, `VoS-24` |
| **SH-02** | Student / Participant | Frictionless `/join` + Roll No. confirm modal; fair normalized grading; idempotent submits; Learning Mode streaks & recovery | `VoS-05`–`07`, `VoS-20`, `VoS-22` |
| **SH-03** | Quality Manager / QA Lead | TQM traceability; empirical defect register (`DEF-001`–`DEF-026`); HOQ, FMEA, Pareto/Fishbone & `188/188` QA gates | `VoS-08`, `VoS-09`, `VoS-10` |
| **SH-04** | Institution / Exam Governance | Relational cascade integrity; ISO 8601 UTC audit timestamps; answer-key stripping & option shuffling | `VoS-11`, `VoS-12` |
| **SH-05** | Software Engineering Team | 3-tier decoupling; canonical Pydantic pre-add validation; CSP Level 3 & `no-store` security headers | `VoS-13`, `VoS-14` |
| **SH-06** | System Administrator / Platform Ops | Multi-user concurrency; 13 reproducible PG/SQLite Alembic migrations (`func.lower()`); `/health` probes | `VoS-15`, `VoS-16`, `VoS-17`, `VoS-33` |
| **SH-07** | Super Software Admin | Platform-wide tenant supervision (`/super-admin`), KYB CBT verification gate, suspension & audit log | `VoS-25` |
| **SH-08** | Institution Admin | Org & 1-seat Solo registration, token-rotating staff invites, join-code approvals & quota visibility | `VoS-23`, `VoS-24` |
| **SH-09** | Exam Controller | CBT scheduling, CSV dry-run roster import, Admit Cards, `paper_locked`, delayed official publish & CSV/PDF diagnostics | `VoS-27`, `VoS-28`, `VoS-32` |
| **SH-10** | Proctor / Invigilator | Live browser telemetry monitoring (`tab_blur`, `fullscreen_exit`, `copy_attempt`), warnings & audited interventions | `VoS-31` |
| **SH-11** | CBT Candidate | Verified Admit Code check-in, authoritative UTC countdown, NTA 5-state palette & reconnect resume | `VoS-29`, `VoS-30`, `VoS-32` |
| **SH-12** | Billing / Finance Operations | INR subscription tiers (`₹0`–`₹19,999`), plan feature/seat quotas & webhook `idempotency_key` enforcement | `VoS-26` |

### 1.4 Definitions and Abbreviations
| Term | Definition |
| :--- | :--- |
| **CRUD** | Create, Read, Update, Delete operations |
| **Q06** | Quality Goal 06 — Reduce Duplicate Entries |
| **VoS / VoC** | Voice of the Stakeholder / Voice of the Customer |
| **CTQ** | Critical to Quality metric |
| **Poka-Yoke** | Mistake-proofing mechanisms designed to prevent human or operational error |
| **KYB** | Know Your Business — Super Admin institutional verification gate for Real CBT eligibility |
| **API / SSR** | Application Programming Interface (REST JSON) / Server-Side Rendered HTML |
| **FMEA / SQC / HOQ** | Failure Mode & Effects Analysis / Statistical Quality Control / House of Quality (QFD) |
| **PDCA** | Plan-Do-Check-Act continuous improvement (Kaizen) cycle |

---

## 2. Overall System Description

### 2.1 System Architecture Overview

```mermaid
flowchart TD
    subgraph Clients["Web Clients (Browser — QuizzUp v3.1)"]
        TC["🧑‍🏫 Instructor & Org Admin\n(/dashboard, /quizzes, /sessions, /members, /billing)"]
        OPS["🛡️ Controller, Proctor & Super Admin\n(/controller/cbt, /proctor, /super-admin)"]
        SC["🧑‍🎓 Students & CBT Candidates\n(/join, /session/{code}/take, /cbt/checkin, /cbt/{code}/take)"]
    end

    subgraph Backend["Backend Application (FastAPI + Uvicorn)"]
        MW["Middleware & Auth Plane\n(Signed Cookies, TenantContext, rate_limit, no-store)"]
        WEB["6 SSR Web Routers\n(auth, teacher, student, institution, super_admin, controller)"]
        API["7 REST API Routers\n(/api/auth, /institutions, /super-admin, /cbt, /quizzes, /questions, /sessions)"]
        SVC["11 Domain Services\n(Auth, Quiz, Question, Session, Grading, Game, Diagnostic, Institution, Quota, SuperAdmin, CBT)"]
        REPO["7 Repositories\n(SQLAlchemy 2.0 ORM)"]
    end

    DB[("16-Table Relational Database\n(PostgreSQL Prod / SQLite WAL Dev\nPK, FK CASCADE, func.lower() UNIQUE)")]

    TC -->|HTTP Cookie| MW
    OPS -->|RBAC / KYB| MW
    SC -->|PIN / Admit Code / AJAX| MW
    MW --> WEB
    MW --> API
    WEB --> SVC
    API --> SVC
    SVC --> REPO
    REPO --> DB
```

### 2.2 Three-Mode Assessment Architecture & Onboarding

| Dimension | `learning` (Learning Mode) | `class_test` (Class / Unit Test) | `cbt` (Real CBT Assessment) |
| :--- | :--- | :--- | :--- |
| **Student Entry** | Account-free 6-char PIN + Roll No. (`/join`) | Account-free 6-char PIN + Roll No. (`/join`) | Verified CSV/Approved Roster + Admit Code (`/cbt/checkin`) |
| **Typo / Q06 Guard** | Roll No. Confirm Modal + `uq_session_participant` | Roll No. Confirm Modal + `uq_session_participant` | Q06 CSV dry-run + `uq_cbt_session_user` & `uq_cbt_session_roll` |
| **Powerups & Retries** | Enabled (`MAX_POWERUPS=3`, 3-Q Cooldown) | Blocked (`HTTP 403`) | Blocked (`HTTP 403`) |
| **Timing & Persistence** | Live session bounded | Live session bounded | Authoritative UTC countdown + `cbt_responses` UPSERT resume |
| **Result Visibility** | Immediate feedback + scorecard | Post-submit scorecard | Delayed until Exam Controller sets `results_published=True` |

### 2.3 Key Design Principles
1. **Separation of Concerns:** UI presentation (`templates/`, CSP Level 3 `app.js`) is isolated from domain services (`backend/services/`) and ORM repositories (`backend/repositories/`).
2. **Server-Side Authority:** Client inputs are untrusted. Duplicate detection, tenant/creator authorization, `PlanQuotaService` entitlements, session timing, option shuffling, and grading execute server-side.
3. **Defense-in-Depth (Q06):** Duplicate reduction spans four synchronized tiers (`PRIMARY/UNIQUE` DB constraints + `func.lower()` parity $\rightarrow$ Pydantic canonical whitespace collapse $\rightarrow$ Search-Before-Add `HTTP 409` $\rightarrow$ Poka-Yoke modals, button locks & dry-run CSV previews).
4. **Referential Integrity & Tenant Scoping:** Multi-tenant resources isolate by `institution_id` + `creator_id` (`ON DELETE CASCADE` on tenant/quiz children, `ON DELETE SET NULL` on user creator history).

---

## 3. Functional Requirements

### 3.0 Authentication, Multi-Tenant Onboarding & Access Control (`M01`, `M09`)

| ID | Requirement Specification | Source Voice | Release Scope |
| :--- | :--- | :--- | :--- |
| **FR-AUTH-01** | **Account Registration:** Users register with name, email, and password ($\ge 6$ chars). Emails are normalized and checked against existing accounts to reject duplicate signups with `HTTP 409`; salted native `bcrypt` hashes passwords with initial `login_count = 0` driving first-login onboarding (`DEF-010`). | `VoS-21` (`SH-01`) | Core (`v2.0+`) |
| **FR-AUTH-02** | **Authentication & Signed Cookie Session:** Login verifies credentials via `bcrypt`, issues a tamper-proof `itsdangerous` HTTP-only signed cookie (`quiz_session`), and increments `login_count`. | `VoS-21` (`SH-01`) | Core (`v2.0+`) |
| **FR-AUTH-03** | **Session Invalidation & Anti-bfcache Protection:** Logout clears `quiz_session` (`path="/"`), and middleware attaches `Cache-Control: no-store, no-cache, must-revalidate, max-age=0` on dynamic HTML routes so browser Back-button navigation never leaks stale state (`DEF-020`). | `VoS-21` (`SH-01`) | Core (`v2.0+`) |
| **FR-INST-01** | **Institution & Solo Educator Onboarding:** `/auth/register` provides atomic **Register an Institution** (`Institution` + Trial `Subscription` + `Institution Admin`) and **Solo Educator** (1-seat `inst_type="solo"`) flows alongside **Join Existing Tenant**. | `VoS-23` (`SH-08`, `SH-01`) | `v3.0` Phase 2 |
| **FR-INST-02** | **Member Invites & Join Code Queue:** Staff (`instructor`, `exam_controller`, `proctor`) join existing tenants via tokenized invite links (`/auth/accept-invite`) or Join Code + Admin approval queue without self-assigning elevated roles, with live member/pending-badge sync and member removal (`DEF-024`). | `VoS-23` (`SH-08`, `SH-01`) | `v3.0` Phase 2 |
| **FR-INST-03** | **Tenant-Scoped Quiz Uniqueness:** Quizzes scope to `institution_id`, replacing global title uniqueness with `UNIQUE(institution_id, lower(title))` so peer organizations never collide. | `VoS-24` (`SH-01`, `SH-08`) | `v3.0` Phase 2 |
| **FR-INST-04** | **Decoupled Identity & Multi-Org Switcher:** Tenant roles live in `InstitutionMembership(user_id, institution_id, role, status)` with HMAC-bound `institution_id` workspace switching and `require_roles(...)` RBAC guards. | `VoS-24` (`SH-01`, `SH-08`) | `v3.0` Phase 2 |

### 3.1 Quiz & Question Bank Authoring (`M02`)

| ID | Requirement Specification | Source Voice | Release Scope |
| :--- | :--- | :--- | :--- |
| **FR-01** | **Create Quiz:** Authenticated instructors create quizzes with canonicalized titles (multi-whitespace collapsed), description, delivery mode (`class_test`, `learning`, or `cbt`; legacy `"assessment"` normalized to `"class_test"`), owning `institution_id`, and `creator_id`. Duplicate titles in the same tenant are blocked case-insensitively (`DEF-013`). | `VoS-01` (`SH-01`) | `v2.0`–`v3.1` |
| **FR-02** | **List Quizzes (Tenant-Scoped):** Lists quizzes scoped to the active tenant/creator with mode badge, live question count, and timestamps (`DEF-011`). | `VoS-04` (`SH-01`) | Core (`v2.0+`) |
| **FR-03** | **Update Quiz:** Updates quiz title, description, and mode while re-running canonical duplicate checks against sibling quizzes and enforcing `paper_locked` guards (`HTTP 409`). | `VoS-01` (`SH-01`) | `v2.0`–`v3.0` |
| **FR-04** | **Delete Quiz:** Owners delete quizzes after Poka-Yoke modal confirmation (`403` for non-owners; `409` if paper-locked), cascading to child questions and sessions. | `VoS-03`, `VoS-11` | `v2.0`–`v3.0` |
| **FR-05** | **Add Question to Quiz:** Owners add `mcq` ($2$–$6$ options), `true_false`, or `short_answer` (up to $10$ canonical `accepted_answers` aliases) with points ($1$–$100$), order index, and optional `topic` tag (defaulting to `"General"` in diagnostics). Intra-quiz duplicate prompts return `409`. | `VoS-02`, `VoS-14` | `v2.0`–`v3.1` |
| **FR-06** | **List Questions by Quiz:** Retrieves ordered questions for an authorized quiz owner/controller. | `VoS-02` (`SH-01`) | Core (`v2.0+`) |
| **FR-07** | **Update Question:** Edits prompt, `topic`, options, primary key, `accepted_answers`, and points while validating MCQ option membership and blocking duplicate prompts (unless `paper_locked=True`). | `VoS-02`, `VoS-14` | `v2.0`–`v3.1` |
| **FR-08** | **Delete Question:** Removes individual questions after Poka-Yoke confirmation, cascading to child submissions. | `VoS-03`, `VoS-11` | Core (`v2.0+`) |

### 3.2 Live Session, Learning Mode, Auto-Grading & Classroom Analytics (`M03`–`M06`)

| ID | Requirement Specification | Source Voice | Release Scope |
| :--- | :--- | :--- | :--- |
| **FR-09** | **Start & End Quiz Session:** Generates unambiguous 6-char room PINs (omitting `0, O, 1, I`) and supports Poka-Yoke confirmed session termination blocking late joins/submits (`DEF-016`). | `VoS-03`, `VoS-06` | Core (`v2.0+`) |
| **FR-10** | **Ephemeral Student Join:** Account-free students join active rooms via PIN, Full Name, and uppercased Roll Number (`student_identifier`). Closed sessions return `400`; duplicate Roll Numbers return `409` / sticky SSR recovery retaining Name (`DEF-014`). | `VoS-06` (`SH-02`) | Core (`v2.0+`) |
| **FR-MODE-01** | **Three-Mode Taxonomy & `/join` Confirmation:** Enforces `learning`, `class_test` (`assessment` alias), and `cbt`. `/join` triggers a Poka-Yoke Roll No. confirmation modal prior to POST while rejecting `cbt` public PIN joins. | `VoS-22` (`SH-02`) | `v3.0` Phase 1 |
| **FR-11** | **Submit Answer & Integrity Lock:** `class_test` submits batch answers (supporting optional skipped items per `DEF-017`). Closed rooms reject submissions (`DEF-016`); duplicate participant submissions fail (`HTTP 409`). Student fetches strip `correct_answer` and deterministically shuffle options (`get_shuffled_options`). | `VoS-06`, `VoS-11` | Core (`v2.0+`) |
| **FR-12** | **Automated Objective Grading:** `GradingService` evaluates MCQ, True/False, and multi-alias `short_answer` (up to $10$ normalized `accepted_answers_json` variants) via `strip().casefold()`, scoring skipped items as $0$ pts (`"No answer provided."`). | `VoS-05` (`SH-02`) | `v2.0`–`v3.1` |
| **FR-13** | **Student Scorecard & Breakdown:** Displays Total Score, Max Score, Accuracy %, itemized responses, and (for Learning Mode) Peak Streak and Powerups Used. | `VoS-07` (`SH-02`) | Core (`v2.0+`) |
| **FR-14** | **Instructor Analytics, Live Sync & Diagnostic Report:** Provides `4s` auto-polling session results (`DEF-015`), leaderboard, item accuracy bars, and **Assessment Diagnostic Reports** (`/sessions/{id}/diagnostics`) separating Struggling (`< 50%`), Developing (`50–74%`), and Proficient (`>= 75%`) cohorts by Question Type and Topic (Pareto worst-first) with clickable cross-filters and RFC-4180 CSV / block-paginated PDF exports. | `VoS-04` (`SH-01`) | `v2.0`–`v3.1` |
| **FR-15** | **Instructor Profile & SSOT Impact Metrics:** Shares `SessionService.get_instructor_stats()` SSOT across `/dashboard` and `/profile` (`DEF-012`), plus AJAX display-name and `bcrypt`-verified password updates. | `VoS-18` (`SH-01`) | Core (`v2.0+`) |
| **FR-16** | **Dual Classroom Modes (`class_test` vs. `learning`):** `class_test` runs proctored batch grading with powerups blocked (`403`), whereas `learning` runs an interactive single-question stepper with instant feedback (`DEF-018`), auto-advance (`DEF-023`), streak counter, and Web Audio mute toggle. | `VoS-19` (`SH-01`, `SH-02`) | `v2.0`–`v3.1` |
| **FR-17** | **Gamified Powerup & Spaced Retrieval Engine:** In Learning Mode, 3 consecutive correct answers unlock an unearned powerup (drawn without replacement per `DEF-019`) up to `MAX_POWERUPS = 3`: `fifty_fifty`, `double_surge`, and `second_chance` ($\ge 3$-question cooldown or Final Redemption, `attempt=2` reshuffle, and in-place SQL `UPDATE` on `Submission` preserving `uq_participant_question`). | `VoS-20` (`SH-02`) | Core (`v2.0+`) |

### 3.3 Multi-Tenant Plans, Billing Quotas & Super Admin (`M10`)

| ID | Requirement Specification | Source Voice | Release Scope |
| :--- | :--- | :--- | :--- |
| **FR-SUB-01** | **Super Admin Control Plane & KYB Gate:** CLI-provisioned `super_admin` operators (`/super-admin`) verify genuine institutions (`verification_status="verified"` required for `cbt`), suspend tenants, override plans, and log actions to `audit_logs`. | `VoS-25` (`SH-07`) | `v3.0` Phase 3 |
| **FR-SUB-02** | **INR Subscription Plans & Entitlement Quotas:** Enforces INR plan tiers (`free_trial` ₹0, `solo` ₹499, `starter` ₹1,999, `institutional_pro` ₹5,999, `enterprise` ₹19,999) via `PlanQuotaService` & `TenantContext`, hiding unentitled CBT/Proctor tabs and returning `HTTP 402`/`403` when exceeded (`DEF-021`, `DEF-022`). | `VoS-26` (`SH-12`, `SH-08`) | `v3.0`–`v3.1` |
| **FR-SUB-03** | **Billing Dashboard & Idempotent Webhooks:** `Institution Admin` views live quota meters and INR formatting on `/institution/billing`; billing webhooks enforce `idempotency_key` deduplication. | `VoS-26` (`SH-12`, `SH-08`) | `v3.0`–`v3.1` |

### 3.4 Scheduled Real CBT, Proctoring & Official Publish (`M11`–`M13`)

| ID | Requirement Specification | Source Voice | Release Scope |
| :--- | :--- | :--- | :--- |
| **FR-CBT-01** | **Verified CBT Roster & Admit Cards:** `Exam Controller` imports candidate CSVs with Q06 dry-run duplicate preview (or approves open self-registrations) and issues unique `admit_code` credentials (`/cbt/admit-card/{code}`). | `VoS-27` (`SH-09`) | `v3.0` Phase 4 |
| **FR-CBT-02** | **CBT Scheduling Windows & Negative Marking:** `CBTExamConfig` sets `scheduled_start_utc`, `scheduled_end_utc`, `duration_minutes`, `late_join_cutoff_minutes`, and optional `negative_marking_ratio` (`FLOAT`). | `VoS-28` (`SH-09`) | `v3.0` Phase 4 |
| **FR-CBT-03** | **Pre-Exam Paper Locking:** Scheduled/locked CBTs set `paper_locked=True`, rejecting quiz or question mutations with `HTTP 409`. | `VoS-28` (`SH-09`) | `v3.0` Phase 4 |
| **FR-CBT-04** | **Authoritative Server Timer & Auto-Finalization:** Server computes `remaining_seconds` from `min(server_deadline_utc, scheduled_end_utc)`, blocks writes past grace window, and auto-finalizes timed-out attempts. | `VoS-29` (`SH-11`) | `v3.0` Phase 5 |
| **FR-CBT-05** | **NTA 5-State Question Palette:** CBT runner tracks `not_visited`, `not_answered`, `answered`, `marked_review`, and `answered_marked_review` (counted in evaluation) with `Save & Next` (wrapping cleanly per `DEF-025`), `Clear Response`, `Mark for Review & Next`, and pre-submit summary. | `VoS-30` (`SH-11`) | `v3.0` Phase 5 |
| **FR-CBT-06** | **Continuous Autosave & Disconnect Resume:** Asynchronous `PUT /api/cbt/sessions/{code}/response` persists 5-state drafts; reconnects restore countdown, answers, and deterministic option order without creating duplicate `Participant` rows. | `VoS-30` (`SH-11`) | `v3.0` Phase 5 |
| **FR-PROCTOR-01** | **Non-Invasive Browser Integrity Telemetry:** Records monotonic `proctor_events` (`tab_blur`, `fullscreen_exit`, `copy_attempt`, heartbeat transitions) during active `cbt` sessions. | `VoS-31` (`SH-10`) | `v3.0` Phase 6 |
| **FR-PROCTOR-02** | **Live Proctor Console & Audited Interventions:** Proctors monitor live status (`ONLINE`/`STALE`/`OFFLINE`/`SUBMITTED`) with form-focus polling guards and perform Poka-Yoke confirmed `Issue Warning`, `Extend Time`, and `Force Submit / Disqualify` actions logged to `audit_logs`. | `VoS-31` (`SH-10`) | `v3.0` Phase 6 |
| **FR-CTRL-01** | **Delayed Official Result Publishing:** Completed CBT candidates see a concealed `/submitted` receipt (`HTTP 403` on `/result`) until `Exam Controller` confirms **Publish Official Results** (`results_published=True`). | `VoS-32` (`SH-09`, `SH-11`) | `v3.0` Phase 6 |
| **FR-CTRL-02** | **CBT Scorecards, Official Exports & CBT Diagnostics:** Post-publish reveals itemized scores (including negative marks and multi-alias short answers); Controllers export official RFC-4180 CSV / PDF gradebooks and inspect `/controller/sessions/{id}/diagnostics` (treating unattempted CBT items as non-mastered in diagnostics without altering official negative-marked scores). | `VoS-32` (`SH-09`, `SH-11`) | `v3.0`–`v3.1` |

### 3.5 Q06 Quality Goal Requirements (`FR-Q1` – `FR-Q7`)

| ID | Quality Feature | Requirement Specification | Source Voice |
| :--- | :--- | :--- | :--- |
| **FR-Q1** | **Unique ID Constraints** | Database enforces `ix_users_email`, `uq_institution_quiz_title_ci`, `uq_unscoped_quiz_title_ci`, `ix_sessions_session_code`, `uq_quiz_question_text_ci`, `uq_session_participant`, and `uq_participant_question`. | `VoS-01`, `VoS-06`, `VoS-11`, `VoS-21` |
| **FR-Q2** | **Pre-add Validation** | Pydantic v2 schemas collapse multi-whitespace (`" ".join(v.split())`), trim blank strings, enforce bounds ($1 \le \text{points} \le 100$, $2 \le \text{options} \le 6$, alias cap $\le 10$), and validate MCQ keys before DB calls. | `VoS-14` (`SH-05`) |
| **FR-Q3** | **Search Before Add** | Service/repository queries audit emails, canonicalized quiz titles, scoped question prompts, and active session roll numbers prior to writes, returning `HTTP 409 Conflict` early. | `VoS-01`, `VoS-02`, `VoS-21` |
| **FR-Q4** | **Confirmation Dialogs** | Destructive actions, session closes, `/join` Roll No. checks, and exam/CBT submissions trigger client Poka-Yoke confirmation modals (`_confirm_modal.html`) + double-submit locks. | `VoS-03`, `VoS-06`, `VoS-22` |
| **FR-Q5** | **Canonical Org & Invite Deduplication** | Enforces unique `institutions.canonical_name`, excludes free consumer domains from tenant domain matching, and rotates `InstitutionInvite` tokens on resend. | `VoS-23` (`SH-08`) |
| **FR-Q6** | **Webhook Idempotency & Role Escalation Guard** | Enforces `UNIQUE(audit_logs.idempotency_key)` on billing webhooks and strips/blocks untrusted client `role`/`platform_role` inputs. | `VoS-25`, `VoS-26` |
| **FR-Q7** | **Roster & Draft Response Deduplication** | Rejects duplicate CSV `roll_number`/`email` rows during dry-run import; enforces `UNIQUE(participant_id, question_id)` on live `cbt_responses` `UPSERT`. | `VoS-27`, `VoS-30` |

---

## 4. Non-Functional Requirements (NFRs)

| ID | Category | Specification & CTQ Target | Source Voice | Scope |
| :--- | :--- | :--- | :--- | :--- |
| **NFR-01** | **Data Integrity** | Foreign keys enforce `ON DELETE CASCADE` (tenants/quizzes/questions/sessions/participants/submissions/CBT tables) and `ON DELETE SET NULL` (`users` creator references), leaving $0$ orphan rows. | `VoS-11` (`SH-04`) | Core |
| **NFR-02** | **Auditability** | All transactional and audit tables record standardized ISO 8601 UTC timestamps (`created_at`, `updated_at`, `started_at`, `joined_at`, `ended_at`, `submitted_at`, `occurred_at`). | `VoS-12` (`SH-04`) | Core |
| **NFR-03** | **Evaluation Fairness** | Automated grading normalizes whitespace and Unicode case via `strip().casefold()` (`0%` false negatives); skipped items cleanly yield `0` pts in classroom modes. | `VoS-05` (`SH-02`) | Core |
| **NFR-04** | **Architectural Decoupling & CSP** | Strict API $\rightarrow$ Service $\rightarrow$ Repository separation (`services/` has zero SQL; `repositories/` has zero HTTP/UI); strict CSP Level 3 across all `33` HTML templates (`0` inline JS handlers) + scoped `/docs` CSP (`DEF-026`). | `VoS-13` (`SH-05`) | Core + `v3.1` |
| **NFR-05** | **Concurrency & Scalability** | Supports multi-user writes via PostgreSQL pooling or SQLite WAL + `check_same_thread=False` with $0$ lock failures (`DEF-001`). | `VoS-15` (`SH-06`) | Core |
| **NFR-06** | **Schema Versioning** | Database DDL changes run exclusively through **13 sequential Alembic migrations** under `alembic/versions/` (`head: f4a9c2e81b15`). | `VoS-16` (`SH-06`) | Core–`v3.1` |
| **NFR-07** | **Observability & Cache Control** | `GET /health` and `GET /api/health` respond `< 50 ms`; `/static/` serves `no-cache, must-revalidate` and dynamic HTML serves `no-store` (`DEF-020`). | `VoS-17` (`SH-06`) | Core |
| **NFR-08** | **Testability & QA Coverage** | Maintains **$100\%$ pass rate** across **152 automated pytest tests** (`16` modules) and **36 manual scenarios** (**188 verified checks**). | `VoS-10` (`SH-03`) | `v3.1` |
| **NFR-09** | **Multi-Tenant Isolation** | $100\%$ of tenant APIs and SSR views filter by active validated `institution_id`; cross-tenant reads/mutations return `403`/`404`. | `VoS-24` (`SH-08`) | `v3.0` Phase 2 |
| **NFR-10** | **Cross-DB Uniqueness Parity** | Replaced SQLite `COLLATE NOCASE` with dialect-safe `func.lower()` functional indexes verified on SQLite and offline PostgreSQL DDL (`0 NOCASE`). | `VoS-33` (`SH-06`) | `v3.0` Phase 6 |
| **NFR-11** | **CBT Resilience & Recovery** | Zero lost answered items across network disconnects or reloads; server UTC deadline governs expiry reliably. | `VoS-29` (`SH-11`) | `v3.0` Phase 5 |
| **NFR-12** | **Production Hardening** | Slowapi rate limiting (`HTTP 429`) on auth/join/autosave endpoints, production `SECRET_KEY >= 32` startup check, and strict CSP HTTP headers. | `VoS-33` (`SH-06`) | `v3.0` Phase 6 |

---

## 5. External Interface Requirements

### 5.1 User Interfaces (**QuizzUp** Web Application)
- **Instructor & Tenant Consoles:** Responsive Deep Purple/Cyan interface (`style.css?v=3.0.11`, `app.js?v=3.0.11`) for `/auth/register`, `/auth/login`, `/dashboard`, `/quizzes` (3-mode toggles), question editor (optional `topic` & multi-alias short-answer chips), `4s` live session analytics & Diagnostic Reports, `/profile`, `/members`, `/billing` (INR), `/controller/cbt`, `/proctor`, and `/super-admin`.
- **Student & Candidate Portals:** Mobile-first sticky PIN join (`/join`) with Roll No. confirmation modal, mode-aware classroom runner (`/session/{code}/take`), NTA 5-state Real CBT runner (`/cbt/checkin`, `/cbt/{code}/take`), concealed receipt, and itemized/official scorecards.

### 5.2 Software Interfaces
- **FastAPI Framework:** REST endpoints across 7 routers (`/api/auth`, `/api/institutions`, `/api/super-admin`, `/api/cbt`, `/api/quizzes`, `/api/questions`, `/api/sessions`, plus `/health` and `/api/health`) and SSR HTML routes across 6 routers (`frontend/routes/`).
- **Relational Persistence Engine:** SQLAlchemy 2.0 ORM supporting PostgreSQL (`psycopg2-binary`) or SQLite (`PRAGMA foreign_keys = ON`).
- **Alembic Engine:** Automated schema upgrades via `alembic upgrade head` (`13` revisions).

---

## 6. Data Model & Integrity Constraints (`backend/db_models.py` — 16 ORM Tables)

### 6.1 Core Classroom Assessment Tables (Tables `1`–`6`)

| Table Name | Primary Key | Foreign Keys & Cascade Rules | Uniqueness Constraints (Q06 Tier 1) | Key Columns & Modifiers |
| :--- | :--- | :--- | :--- | :--- |
| `users` | `id` (INTEGER PK) | None | `ix_users_email` (`email` UNIQUE) | `password_hash`, `name`, `role`, `platform_role` (`'user'`\|`'super_admin'`), `login_count` (`0`), `created_at` |
| `quizzes` | `id` (INTEGER PK) | `creator_id` $\rightarrow$ `users(id)` `SET NULL`, `institution_id` $\rightarrow$ `institutions(id)` `CASCADE` | `uq_institution_quiz_title_ci` / `uq_unscoped_quiz_title_ci` | `description`, `mode` (`learning`\|`class_test`\|`cbt`, default `'class_test'`), `created_at`, `updated_at` |
| `questions` | `id` (INTEGER PK) | `quiz_id` $\rightarrow$ `quizzes(id)` `CASCADE` | `uq_quiz_question_text_ci` (`quiz_id`, `func.lower(question_text)`) | `question_type`, `topic`, `options_json`, `correct_answer`, `accepted_answers_json`, `points`, `order_index` |
| `sessions` | `id` (INTEGER PK) | `quiz_id` $\rightarrow$ `quizzes(id)` `CASCADE` | `ix_sessions_session_code` (`session_code` UNIQUE) | `status` (`'active'`\|`'scheduled'`\|`'ended'`), `started_at`, `ended_at` |
| `participants`| `id` (INTEGER PK) | `session_id` $\rightarrow$ `sessions(id)` `CASCADE`, `user_id` $\rightarrow$ `users(id)` `SET NULL` | `uq_session_participant` (`session_id`, `student_identifier`) | `student_name`, `joined_at`, `game_state_json`, `server_deadline_utc`, `last_heartbeat_at`, `attempt_status`, `time_extension_minutes` |
| `submissions` | `id` (INTEGER PK) | `participant_id` $\rightarrow$ `participants(id)` `CASCADE`, `question_id` $\rightarrow$ `questions(id)` `CASCADE` | `uq_participant_question` (`participant_id`, `question_id`) | `answer_text`, `is_correct`, `points_awarded` (`FLOAT`, default `0.0`), `submitted_at` |

### 6.2 Multi-Tenant SaaS & Real CBT Tables (Tables `7`–`16`, Migrations `#5`–`#13`)

| Table Name | Role / Domain | Foreign Keys | Key Q06 Constraints & `v3.0–v3.1` Columns |
| :--- | :--- | :--- | :--- |
| `institutions` | Tenant org / Solo workspace | — | `canonical_name`, `slug`, `official_domain`, `join_code` UNIQUE; `inst_type`, `verification_status` |
| `institution_memberships` | Scoped user-to-org RBAC | `user_id`, `institution_id` (`CASCADE`), `invited_by_user_id` (`SET NULL`) | `uq_user_institution_membership` (`user_id`, `institution_id`), `role`, `status` |
| `institution_invites` | Token-rotating staff invites | `institution_id` (`CASCADE`), `invited_by_user_id` (`SET NULL`) | `uq_institution_invite_email` (`institution_id`, `email`), `token_hash` UNIQUE |
| `subscription_plans` | INR commercial tiers | — | `code` UNIQUE, `currency` (`'INR'`), `price_monthly_cents`, quota caps, `allow_cbt_mode`, `allow_proctoring` |
| `subscriptions` | Active tenant plan | `institution_id` (`CASCADE`), `plan_id` (`RESTRICT`) | `institution_id` UNIQUE, `status`, `starts_at`, `ends_at` |
| `audit_logs` | Webhook / Admin / Proctor ledger | `actor_user_id` (`SET NULL`), `institution_id` (`CASCADE`) | `ix_audit_logs_idempotency_key` (`idempotency_key` UNIQUE nullable), `action`, `details_json` |
| `cbt_exam_configs` | CBT window, lock & publish | `session_id` (`CASCADE`), `approved_by_controller_id` (`SET NULL`) | `session_id` UNIQUE, `scheduled_start_utc`, `scheduled_end_utc`, `paper_locked`, `results_published`, `negative_marking_ratio` |
| `cbt_registrations` | Verified roster & Admit Cards | `session_id`, `institution_id`, `user_id` (`CASCADE`) | `uq_cbt_session_user`, `uq_cbt_session_roll`, `admit_code` UNIQUE |
| `cbt_responses` | Live 5-state autosave drafts | `participant_id`, `question_id` (`CASCADE`) | `uq_cbt_participant_question` (`participant_id`, `question_id`), `palette_state`, `selected_answer` |
| `proctor_events` | Browser integrity telemetry | `session_id`, `participant_id` (`CASCADE`) | `event_type`, `details_json`, `occurred_at` |

*(Full column-level schema, ERD, and migration history live in [`docs/database-design.md`](database-design.md).)*

---

## 7. End-to-End Requirements Traceability Matrix (`VoS-01` – `VoS-33`)

| Voice ID | Stakeholder | Requirement ID | System Component / Module | Verification Evidence | Status |
| :--- | :--- | :--- | :--- | :--- | :---: |
| **VoS-01** | SH-01 (Teacher) | `FR-01`, `FR-03`, `FR-Q3` | `backend/services/quiz_service.py`, `backend/models.py` (`M02`) | `test_api_q06_search_before_add_rejects_duplicate_quiz`, `test_quiz_creation_rejects_multi_space_and_casing_duplicates` | ✅ Verified |
| **VoS-02** | SH-01 (Teacher) | `FR-05`, `FR-07`, `FR-Q3` | `backend/services/question_service.py` (`M02`) | `test_api_q06_search_before_add_rejects_duplicate_question`, `test_question_creation_rejects_multi_space_and_casing_duplicates` | ✅ Verified |
| **VoS-03** | SH-01 (Teacher) | `FR-04`, `FR-08`, `FR-09`, `FR-Q4` | `frontend/static/js/app.js`, `_confirm_modal.html` (`M02`, `M03`) | `TC-MAN-07` (Confirmation Modals), end-session eviction checks | ✅ Verified |
| **VoS-04** | SH-01 (Teacher) | `FR-02`, `FR-14` | `backend/api/quizzes.py`, `backend/services/diagnostic_service.py` (`M02`, `M06`) | `test_api_list_quizzes`, `test_multi_instructor_quiz_authorization_guard`, `test_diagnostics.py` | ✅ Verified |
| **VoS-05** | SH-02 (Student) | `FR-12`, `NFR-03` | `backend/services/grading_service.py` (`M04`) | `test_short_answer_case_insensitivity`, `test_short_answer_whitespace_trimming`, `test_short_answer_multiple_accepted_answers_ssr_authoring_and_grading` | ✅ Verified |
| **VoS-06** | SH-02 (Student) | `FR-10`, `FR-11`, `FR-Q1` | `backend/services/session_service.py`, `student_routes.py` (`M03`, `M04`) | `test_q06_unique_participant_per_session_constraint`, `test_duplicate_submission_rejected`, `test_join_form_duplicate_preserves_student_name_and_clears_id` | ✅ Verified |
| **VoS-07** | SH-02 (Student) | `FR-13` | `frontend/templates/student/results.html` (`M04`) | `test_student_web_flow`, `test_session_results_analytics`, `TC-MAN-24` | ✅ Verified |
| **VoS-08** | SH-03 (QA Lead) | `SRS §1.3`, `SRS §7` | `docs/` (`stakeholders.md` $\rightarrow$ `SRS.md`, `M08`) | Bidirectional document consistency & traceability audit | ✅ Verified |
| **VoS-09** | SH-03 (QA Lead) | Empirical TQM Data | `docs/testing.md`, `docs/defect-log.md`, `tqm/` (`M08`) | JUnit XML (`automated-results.xml`), 26 closed QA defects (`DEF-001`–`DEF-026`), HOQ, FMEA, Pareto/Fishbone, PDCA | ✅ Verified |
| **VoS-10** | SH-03 (QA Lead) | `NFR-08` | `tests/` (`16` modules, `M08`) | `pytest tests/ --junitxml=test-results/automated-results.xml -v` (**152/152 passed**, **36/36 manual**) | ✅ Verified |
| **VoS-11** | SH-04 (Institution) | `NFR-01`, `FR-16` | `backend/db_models.py`, `backend/services/session_service.py` (`M04`, `M07`) | `test_foreign_key_cascade_deletion`, `test_get_session_questions_omits_answers`, `test_deterministic_option_shuffling` | ✅ Verified |
| **VoS-12** | SH-04 (Institution) | `NFR-02` | `backend/db_models.py`, `backend/repositories/` (`M07`) | `test_tables_created_successfully` (schema inspection across all `16` ORM tables) | ✅ Verified |
| **VoS-13** | SH-05 (Engineering) | `NFR-04` | `backend/` & `frontend/static/js/app.js` (`M07`) | Architectural audit + `TC-MAN-25` (CSP Level 3 zero violations) | ✅ Verified |
| **VoS-14** | SH-05 (Engineering) | `FR-Q2` | `backend/models.py` (`M07`) | `test_services.py` (all 7 tests), `test_api_q06_pre_add_validation_rejects_empty_title` | ✅ Verified |
| **VoS-15** | SH-06 (Platform Ops) | `NFR-05` | `backend/database.py` (`M08`) | SQLite WAL + `check_same_thread=False` + PostgreSQL pooling (`ADR-002`) | ✅ Verified |
| **VoS-16** | SH-06 (Platform Ops) | `NFR-06` | `alembic/versions/` (`M08`) | `alembic upgrade head` across all 13 sequential revisions (`f4a9c2e81b15`) | ✅ Verified |
| **VoS-17** | SH-06 (Platform Ops) | `NFR-07` | `backend/main.py` (`M08`) | `GET /health` & `GET /api/health` readiness probes; `test_html_and_static_cache_control_headers` | ✅ Verified |
| **VoS-18** | SH-01 (Teacher) | `FR-15` | `backend/api/auth.py`, `backend/services/session_service.py`, `profile.html` (`M01`, `M06`) | `test_profile_page_renders_for_authenticated_teacher`, `test_dashboard_and_profile_stats_consistency_with_activity` | ✅ Verified |
| **VoS-19** | SH-01, SH-02 | `FR-16` | `backend/api/quizzes.py`, `frontend/templates/student/take.html` (`M04`, `M05`) | `test_quiz_creation_with_modes`, `test_assessment_mode_strictly_forbids_powerups_and_retries` | ✅ Verified |
| **VoS-20** | SH-02 (Student) | `FR-17`, `FR-Q1` | `backend/services/game_service.py`, `frontend/static/js/app.js` (`M05`) | `test_consecutive_streaks_award_distinct_powerups`, `test_api_second_chance_cooldown_and_single_submission` | ✅ Verified |
| **VoS-21** | SH-01 (Teacher) | `FR-AUTH-01`–`03` | `backend/api/auth.py`, `frontend/routes/auth_routes.py`, `backend/main.py` (`M01`) | `test_register_teacher_success`, `test_registration_greeting_and_empty_dashboard_isolation`, `test_html_and_static_cache_control_headers` | ✅ Verified |
| **VoS-22** | SH-02 (Learner / Student) | `FR-MODE-01`, `FR-Q4` | `frontend/templates/student/join.html`, `backend/models.py` (`M03`, `M04`) | `test_join_page_renders_roll_no_confirmation_modal_hooks`, `TC-MAN-28` | ✅ Verified |
| **VoS-23** | SH-08 / SH-01 | `FR-INST-01`, `FR-INST-02`, `FR-Q5` | `backend/services/institution_service.py`, `frontend/routes/institution_routes.py` (`M09`) | `test_phase2_tenancy.py` (8 tests), `TC-MAN-27`, `TC-MAN-35` | ✅ Verified |
| **VoS-24** | SH-01 / SH-08 | `FR-INST-03`, `FR-INST-04`, `NFR-09` | `backend/db_models.py`, `backend/middleware/auth.py` (`M09`) | `test_phase2_tenancy.py` (`uq_institution_quiz_title_ci` & RBAC isolation) | ✅ Verified |
| **VoS-25** | SH-07 (Super Admin) | `FR-SUB-01`, `FR-Q6` | `backend/services/super_admin_service.py`, `/super-admin` (`M10`) | `test_phase3_billing_superadmin.py` (5 tests), `TC-MAN-29` | ✅ Verified |
| **VoS-26** | SH-12 (Billing Ops) | `FR-SUB-02`, `FR-SUB-03`, `FR-Q6` | `backend/services/quota_service.py`, `backend/utils/money.py` (`M10`) | `test_phase3_billing_superadmin.py`, `test_entitlements_and_inr_pricing.py` (5 tests) | ✅ Verified |
| **VoS-27** | SH-09 (Exam Controller) | `FR-CBT-01`, `FR-Q7` | `backend/services/cbt_service.py`, `frontend/routes/controller_routes.py` (`M11`) | `test_phase4_cbt_roster.py` (6 tests), `TC-MAN-30` | ✅ Verified |
| **VoS-28** | SH-09 (Exam Controller) | `FR-CBT-02`, `FR-CBT-03` | `backend/services/cbt_service.py`, `backend/services/question_service.py` (`M11`) | `test_phase4_cbt_roster.py` (`paper_locked` `409` & UTC windows) | ✅ Verified |
| **VoS-29** | SH-11 (CBT Candidate) | `FR-CBT-04`, `NFR-11` | `backend/services/cbt_service.py`, `frontend/templates/cbt/take.html` (`M12`) | `test_phase5_cbt_runner.py` (8 tests), `TC-MAN-31` | ✅ Verified |
| **VoS-30** | SH-11 (CBT Candidate) | `FR-CBT-05`, `FR-CBT-06` | `frontend/static/js/app.js`, `backend/db_models.py` (`M12`) | `test_phase5_cbt_runner.py` (5-state palette, UPSERT resume & `Q4` wrap) | ✅ Verified |
| **VoS-31** | SH-10 (Proctor) | `FR-PROCTOR-01`, `FR-PROCTOR-02` | `frontend/templates/proctor/`, `backend/api/cbt.py` (`M13`) | `test_phase6_proctor_publish_hardening.py` (4 tests), `TC-MAN-32` | ✅ Verified |
| **VoS-32** | SH-09 / SH-11 | `FR-CTRL-01`, `FR-CTRL-02` | `backend/services/cbt_service.py`, `diagnostic_service.py`, `pdf_export.py` (`M13`, `M06`) | `test_phase6_proctor_publish_hardening.py`, `test_diagnostics.py`, `TC-MAN-33`, `TC-MAN-36` | ✅ Verified |
| **VoS-33** | SH-06 (Platform Ops) | `NFR-10`, `NFR-12` | `backend/config.py`, `backend/main.py`, `alembic/` (`M08`, `M07`) | `test_phase6_proctor_publish_hardening.py`, `test_diagnostics.py` (PG `--sql`, `0 NOCASE`) | ✅ Verified |
