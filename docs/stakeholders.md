# Stakeholder Register & Module Traceability Matrix: Online Quiz System

**Course:** BBAT104 — Fundamentals of Total Quality Management (TQM)  
**Academic Session:** 2026–27  
**Student:** Saksham Singh Saloni (Roll No: AU-24-5271)  
**Project Baseline:** Baseline No. 9 — Online Quiz System  
**Assigned Quality Goal:** Q06 — Reduce Duplicate Entries  
**Document Version:** 2.0 (Comprehensive 11-Column Stakeholder-to-Module & TQM Matrix)  
**Date:** 2026-12-02  

---

## 1. Executive Summary & TQM Context

In Total Quality Management (TQM), quality is defined by translating every stakeholder and customer expectation into measurable process discipline, verified software modules, error-proofing (**Poka-Yoke**) mechanisms, and quantifiable **Key Performance Indicators (KPIs)**.

Following the quality pipeline executed across this project:
$$\text{Identify Stakeholders} \longrightarrow \text{Capture Voices (VoS)} \longrightarrow \text{Derive SRS} \longrightarrow \text{Allocate Modules} \longrightarrow \text{Implement Controls} \longrightarrow \text{Verify (QA)} \longrightarrow \text{TQM Analysis}$$

This document serves two synchronized purposes:
1. Preserves the formal **Stakeholder IDs (`SH-01` through `SH-06`)** referenced across [Voice of the Stakeholder](voice-of-stakeholder.md), [Software Requirements Specification (SRS)](SRS.md), and [SIPOC Process Map](../tqm/sipoc.md).
2. Establishes the **11-Column Master Stakeholder-to-Module & TQM Traceability Matrix** (Section 3), mapping every customer requirement (`VoC`) to business activities, numbered system modules (`M01`–`M08`), user roles, SRS IDs, SQLAlchemy database entities, 4-tier Poka-Yoke controls, and empirical TQM KPIs.

---

## 2. Stakeholder Classification Summary (`SH-01` – `SH-06`)

| Stakeholder ID | Stakeholder / Actor | Category | Primary System Scope | Q06 Relevance |
| :--- | :--- | :--- | :--- | :--- |
| **SH-01** | **Teacher / Instructor** | Primary User (Internal Customer) | Auth & profile management, quiz & question authoring, dual-mode setup, live session administration, analytics & leaderboards. | **High:** Primary beneficiary of Search-Before-Add HTTP 409 guards, whitespace canonicalization, and destructive confirmation modals. |
| **SH-02** | **Student / Participant** | Primary User (External Customer) | Ephemeral PIN join, proctored Assessment Mode, interactive Learning Mode (streaks, powerups, Spaced Second Chance), scorecards. | **High:** Protected by composite DB uniqueness (`uq_session_participant`, `uq_participant_question`), double-submit locks, and normalized grading. |
| **SH-03** | **Quality Manager / QA Lead** | Quality Governance & Release Readiness | Enforces TQM pipeline rigor, FMEA/Pareto/Fishbone/PDCA controls, defect tracking, and automated/manual QA gates. | **High:** Requires verifiable 100% pass evidence and multi-tier Q06 defense traceability before release. |
| **SH-04** | **Institution / Exam Governance** | Organizational Customer & Compliance | Enforces assessment integrity (answer-key isolation, shuffled choices), audit timestamps, and zero orphan records. | **Medium:** Relies on relational integrity (`ON DELETE CASCADE`, `UNIQUE` constraints) and ISO 8601 UTC audit trails. |
| **SH-05** | **Software Engineering Team** | Internal Maintainer | Maintains 3-tier decoupled codebase, Pydantic boundary validation, CSP Level 3 frontend, and anti-bfcache headers. | **High:** Translates Q06 requirements across ORM, Pydantic, Service, API, and DOM layers. |
| **SH-06** | **System Administrator / Platform Ops** | Support & Operations | Manages PostgreSQL/SQLite persistence, concurrency pragmas, Alembic schema migrations, seeding, and health probes. | **Medium:** Ensures storage-engine integrity, reproducible DDL upgrades, and production availability. |

---

## 3. Master Stakeholder-to-Module & TQM Traceability Matrix

| No. | Stakeholder / Actor | Voice of Customer (VOC) – Requirements | Business Processes / Activities | Final Module Allocation | Submodules / Functionalities | Software User Role | SRS / Functional Requirements | Key Database Entities | Controls / Poka-Yoke | TQM KPI |
| :---: | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **1** | Teacher / Instructor (`SH-01`) | Register an instructor account easily without creating duplicate accounts for the same email. | Instructor signup, credential capture, email uniqueness verification | **M01 – Instructor Authentication & Account Management** | Instructor registration (`/auth/register`, `/api/auth/register`), password hashing, automatic session cookie login, new-user onboarding flag | Teacher | `FR-AUTH-01`, `FR-AUTH-02`, `FR-Q1`, `FR-Q2`, `FR-Q3` | `User` | Unique constraint `ix_users_email`; trimmed/lowercased email validation; Search-Before-Add HTTP `409` duplicate email rejection; min 6-char password | Duplicate email registration rate ($0\%$); signup validation accuracy ($100\%$) |
| **2** | Teacher / Instructor (`SH-01`) | Sign in securely, update display identity, change passwords safely, and log out without stale session leaks. | Login/logout lifecycle, profile viewing, credential & identity management | **M01 – Instructor Authentication & Account Management** | Login (`/auth/login`), logout (`/auth/logout`), `/profile` AJAX display name edit, password update, `login_count` tracking, signed cookie auth | Teacher | `FR-15`, `FR-AUTH-03`, `FR-Q2` | `User` | Native `bcrypt` verification; tamper-proof `itsdangerous` HTTP-only cookie (`quiz_session`); Tier 2 blank-name rejection (`422`); `Cache-Control: no-store` anti-bfcache header (`DEF-020`) | Unauthorized access incidents ($0$); post-logout session leakage ($0$) |
| **3** | Teacher / Instructor (`SH-01`) | Create and edit quizzes with clear titles, descriptions, and Assessment vs. Learning modes without title collisions. | Quiz authoring, metadata editing, assessment mode selection, workspace isolation | **M02 – Quiz & Question Bank Management** | Quiz library (`/quizzes`, `/api/quizzes`), quiz create/update, mode toggle (`assessment` / `learning`), creator-scoped listing (`creator_id`) | Teacher | `FR-01`, `FR-02`, `FR-03`, `FR-16`, `FR-Q1`, `FR-Q2`, `FR-Q3` | `Quiz`, `User` | `UNIQUE` case-insensitive `quizzes.title` (`NOCASE`); multi-whitespace collapse (`DEF-013`); Search-Before-Add HTTP `409`; owner authorization guard (`creator_id`, `DEF-011`) | Duplicate quiz title rate ($0\%$); HTTP `409` collision interception rate ($100\%$) |
| **4** | Teacher / Instructor (`SH-01`) | Add and edit MCQ, True/False, and Short Answer questions without duplicate prompts or invalid answer keys. | Question bank authoring, option configuration, point weighting, ordering | **M02 – Quiz & Question Bank Management** | Question editor (`/quizzes/{id}/questions`, `/api/questions`), MCQ (2–6 options JSON), True/False, Short Answer, points ($1\text{–}100$), `order_index` | Teacher | `FR-05`, `FR-06`, `FR-07`, `FR-Q1`, `FR-Q2`, `FR-Q3` | `Question`, `Quiz` | Composite `UNIQUE(quiz_id, question_text)` (`uq_quiz_question_text`); Pydantic validation ensuring `correct_answer in options`; dynamic JS field disabling (`DEF-004`) | Scoped duplicate question rate ($0\%$); invalid MCQ answer-key defects ($0\%$) |
| **5** | Teacher / Instructor (`SH-01`) | Prevent accidental permanent loss of quizzes or question banks from a single misclick on delete. | Destructive confirmation verification & cascading relational cleanup | **M02 – Quiz & Question Bank Management** | Quiz deletion (`DELETE /api/quizzes/{id}`) and question deletion (`DELETE /api/questions/{id}`) with interactive confirmation guard | Teacher | `FR-04`, `FR-08`, `FR-Q4`, `NFR-01` | `Quiz`, `Question`, `Session`, `Participant`, `Submission` | Client-side Poka-Yoke modal (`_confirm_modal.html`, `data-confirm`) intercepting all destructive UI clicks; storage-level `ON DELETE CASCADE` | Accidental deletion rate ($0\%$); post-delete orphan record count ($0$) |
| **6** | Teacher / Instructor (`SH-01`) | Launch live sessions with readable, collision-free room codes and close sessions cleanly when testing ends. | Live room creation, PIN generation, session status lifecycle control | **M03 – Live Session & Participant Access Control** | Launch session (`/quizzes/{id}/sessions`, `/api/sessions`), unambiguous 6-char code generator (excludes `0, O, 1, I`), End Session workflow | Teacher | `FR-09`, `FR-Q1`, `FR-Q4` | `Session`, `Quiz` | `UNIQUE(session_code)` (`ix_sessions_session_code`); 10-attempt collision-retry loop; Poka-Yoke end-session modal; server guard blocking ended sessions (`DEF-016`) | Session code collision rate ($0\%$); post-close unauthorized submissions ($0$) |
| **7** | Student / Participant (`SH-02`) | Join live quizzes immediately with Name, Roll No., and Session Code without registration friction or duplicate joins. | Ephemeral student enrollment, room validation, Roll No. deduplication | **M03 – Live Session & Participant Access Control** | Student join portal (`/join`, `/api/sessions/{code}/join`), Roll No. uppercasing, closed-session block, form name preservation on collision | Student (Ephemeral) | `FR-10`, `FR-Q1`, `FR-Q2`, `FR-Q3` | `Participant`, `Session` | Composite `UNIQUE(session_id, student_identifier)` (`uq_session_participant`); Search-Before-Add HTTP `409`; closed-session rejection (`400`); name retention on error (`DEF-014`) | Duplicate roll-number joins per session ($0\%$); enrollment error handling accuracy ($100\%$) |
| **8** | Student / Participant (`SH-02`) & Institution Governance (`SH-04`) | Take fair evaluations where answer keys cannot be inspected in network traffic and nearby screens show shuffled options. | Secure assessment delivery, payload stripping, deterministic option shuffling | **M04 – Proctored Assessment & Auto-Grading Engine** | Quiz delivery (`/session/{code}/take`, `/api/sessions/{code}/questions`), answer-omitted payload (`get_session_questions`), seeded option shuffle per `(participant_id, question_id, attempt)` | Student (Ephemeral) | `FR-16`, `NFR-03` | `Question`, `Session`, `Participant` | Explicit server-side removal of `correct_answer` from student payloads; deterministic `random.Random` shuffling without extra DB rows; ended-session redirect | Answer-key payload exposure incidents ($0$); FMEA FM-06 RPN reduction ($504 \rightarrow 2$, $-99.6\%$) |
| **9** | Student / Participant (`SH-02`) | Submit answers without double-submit crashes on slow Wi-Fi and receive fair grading despite capitalization or extra spaces. | Batch quiz submission, duplicate submission block, automated objective grading | **M04 – Proctored Assessment & Auto-Grading Engine** | Batch submit (`/session/{code}/submit`), MCQ/True-False/Short-Answer evaluator (`GradingService`), unanswered-item tolerance, submit confirmation modal | Student (Ephemeral) | `FR-11`, `FR-12`, `FR-Q1`, `FR-Q4`, `NFR-03` | `Submission`, `Participant`, `Question` | Composite `UNIQUE(participant_id, question_id)` (`uq_participant_question`); pre-submit guard (`409`); JS double-submit button lock + confirm modal; `.strip().casefold()` grading | Duplicate submission rate ($0\%$); short-answer false-negative rate ($0\%$); grading latency ($<100\text{ ms}$) |
| **10** | Student / Participant (`SH-02`) | View total score, percentage accuracy, and itemized correct/incorrect feedback right after finishing. | Post-quiz scorecard compilation, rank & review presentation | **M04 – Proctored Assessment & Auto-Grading Engine** | Student results page (`/session/{code}/results`), score & accuracy card, Learning Mode peak streak summary, per-question breakdown | Student (Ephemeral) | `FR-13`, `FR-16` | `Submission`, `Participant`, `Question`, `Session` | Read-only scoped scorecard rendering validated against `participant_id` & `session_code`; access blocked cleanly if session terminated prior to start | Scorecard computation time ($<100\text{ ms}$); grading calculation accuracy ($100\%$) |
| **11** | Student / Participant (`SH-02`) | Practice interactively in Learning Mode with instant feedback, streaks, and capped powerups without score inflation. | Step-by-step formative answering, streak progression, powerup reward drops | **M05 – Learning Mode, Streaks & Spaced Powerup Engine** | Interactive stepper (`take.html`, `app.js`), real-time check (`POST /answer`), 3-streak powerup unlocks (distinct draw: `50:50`, `Double Surge`, `Second Chance`), audio toggle | Student (Ephemeral) | `FR-16`, `FR-17` | `Quiz`, `Participant` (`game_state_json`), `Submission`, `Question` | Strict mode guard returning `403` for powerups in `assessment` mode; Upper Specification Limit `MAX_POWERUPS = 3`; draw-without-replacement (`DEF-019`) | Hard-cap violations ($0$); Assessment-mode powerup leaks ($0\%$) |
| **12** | Student / Participant (`SH-02`) | Recover missed questions via spaced retry rather than instant guessing, while preserving single-submission DB integrity. | Spaced retrieval cooldown tracking, distractor masking, multiplier scoring, score update | **M05 – Learning Mode, Streaks & Spaced Powerup Engine** | `50:50` distractor elimination, `Double Surge` $2\times$ points, `Second Chance` modal with 3-question cooldown, `attempt=2` reshuffle, Final Redemption Round | Student (Ephemeral) | `FR-17`, `FR-Q1` | `Participant` (`game_state_json`), `Submission`, `Question` | Cognitive Poka-Yoke cooldown (`gap >= 3` questions, HTTP `400` earlier); `50:50` preserves correct answer; `Second Chance` performs SQL `UPDATE` on existing `Submission` (never `INSERT`) | Duplicate `Submission` rows after retry ($0$); cooldown enforcement accuracy ($100\%$) |
| **13** | Teacher / Instructor (`SH-01`) | Monitor live participants, view leaderboards, track powerup/retry usage, and inspect question-level accuracy. | Real-time session monitoring, leaderboard ranking, item-wise SQC accuracy analytics | **M06 – Analytics, Leaderboards & Reports (MIS)** | Session analytics (`/sessions/{id}/results`, `/api/sessions/{id}/results`), auto-polling sync (`DEF-015`), Total/Submitted/Avg/Max cards, conditional Learning columns (`Peak Streak`, `Powerups`, `Retries`), per-question accuracy bars | Teacher | `FR-14`, `FR-16` | `Session`, `Participant`, `Submission`, `Question` | Authenticated teacher access check; read-only live sync polling; empty-cohort division-by-zero guards | Live sync accuracy ($100\%$); item accuracy calculation precision ($100\%$) |
| **14** | Teacher / Instructor (`SH-01`) | Review consistent cumulative teaching metrics across dashboard and profile views scoped strictly to own quizzes. | Instructor impact aggregation, cross-view dashboard & profile synchronization | **M06 – Analytics, Leaderboards & Reports (MIS)** | Dashboard (`/dashboard`) & Profile (`/profile`) 2×2 stats (`Quizzes Authored`, `Active Sessions`, `Students Enrolled`, `Assessments Graded`) via `get_instructor_stats()` | Teacher | `FR-02`, `FR-14`, `FR-15` | `User`, `Quiz`, `Session`, `Participant`, `Submission` | Single Source of Truth service method (`SessionService.get_instructor_stats`) scoped by `creator_id` (`DEF-012`), blocking cross-instructor data visibility (`DEF-011`) | Cross-view stat discrepancy ($0$); cross-tenant data leaks ($0$) |
| **15** | Institution / Exam Governance (`SH-04`) | Guarantee tamper-resistant grades, complete ISO timestamps, and zero orphaned assessment data across deletes. | Institutional data governance, chronological auditing, relational cascade hygiene | **M07 – Data Integrity, Security & Q06 Defense Architecture** | Non-nullable ISO 8601 UTC audit timestamps (`created_at`, `updated_at`, `started_at`, `joined_at`, `ended_at`, `submitted_at`), cascading deletes, ACID constraints | Institution / Governance | `NFR-01`, `NFR-02`, `FR-Q1` | `User`, `Quiz`, `Question`, `Session`, `Participant`, `Submission` | `PRAGMA foreign_keys = ON` (SQLite) & PostgreSQL FK `ON DELETE CASCADE`; non-nullable audit timestamps; declarative `UniqueConstraint`s | Orphaned child records ($0$); timestamp audit completeness ($100\%$) |
| **16** | Software Engineering Team (`SH-05`) | Maintain a decoupled 3-tier codebase with strict boundary validation, CSP compliance, and zero cache leaks. | 3-tier architecture governance, boundary validation, security & static asset hardening | **M07 – Data Integrity, Security & Q06 Defense Architecture** | API $\rightarrow$ Service $\rightarrow$ Repository layering, Pydantic v2 validators (`backend/models.py`), CSP Level 3 event-delegated JS (`app.js`), HTTP `Cache-Control` middleware | Engineering / Maintainer | `NFR-04`, `FR-Q2`, `FR-Q3`, `FR-Q4` | `User`, `Quiz`, `Question`, `Session`, `Participant`, `Submission` | Zero SQL in services; zero HTTP/UI in repositories; pre-DB `422` Pydantic checks; zero inline JS/handlers (`DEF-009`); `no-store` HTML cache headers (`DEF-020`) | Cross-tier leakage incidents ($0$); CSP Level 3 console violations ($0$); Vital Few recurrence ($0\%$) |
| **17** | Quality Manager / QA Lead (`SH-03`) | Govern TQM risk controls and defect reduction using empirical defect logs and quantitative SQC tools rather than synthetic metrics. | Quality governance, failure-mode risk mitigation, Pareto/Ishikawa RCA & PDCA improvement | **M08 – Quality Assurance, TQM Governance & Platform Operations** | AIAG/VDA FMEA (`tqm/fmea.md`), SIPOC (`tqm/sipoc.md`), 80/20 Pareto (`tqm/pareto.md`), 6M Fishbone (`tqm/fishbone.md`), 4-Cycle PDCA (`tqm/pdca.md`), IEEE 829 Defect Log (`DEF-001`–`DEF-020`) | Quality Manager | `SRS §1.3`, `SRS §7`, `NFR-08` | `Defect_Log` (`docs/defect-log.md`), `TQM Artifacts` (`tqm/*.md`) | Bidirectional traceability (`SH` $\rightarrow$ `VoS` $\rightarrow$ `SRS` $\rightarrow$ `Code` $\rightarrow$ `Test` $\rightarrow$ `Defect`); 5-Why root cause analysis; formal defect closure checks | Aggregate FMEA RPN reduction ($98.98\%$: $3,250 \rightarrow 33$); Top-5 defect concentration ($75.0\%$); open critical defects ($0$) |
| **18** | Quality Manager / QA Lead (`SH-03`) | Confirm objectively through repeatable CI regression suites and manual QA checks that all Q06 features and dual modes pass 100%. | Automated regression execution, JUnit XML reporting, manual browser QA sign-off | **M08 – Quality Assurance, TQM Governance & Platform Operations** | 9 pytest suites (`tests/test_*.py`), JUnit XML artifact (`test-results/automated-results.xml`), 26-scenario manual test plan (`docs/manual-test-plan.md`, `docs/testing.md`) | QA Lead / Release Engineer | `NFR-08`, `FR-Q1`–`FR-Q4`, `FR-16`, `FR-17` | `Automated_Test_Suite`, `Manual_Test_Plan` | Isolated `StaticPool` DB test fixtures; documented Windows loopback execution harness (`DEF-007`); full end-to-end HTML + API coverage | Automated pass rate ($100\%$ — $99/99$); manual QA pass rate ($100\%$ — $26/26$ = **125 checks**) |
| **19** | System Administrator / Platform Ops (`SH-06`) | Run the platform reliably under concurrent classroom load with automated migrations, seed data, and health checks. | DB provisioning, concurrent write handling, versioned DDL upgrades, seeding & monitoring | **M08 – Quality Assurance, TQM Governance & Platform Operations** | SQLAlchemy PostgreSQL/SQLite engine (`backend/database.py`), Alembic migrations (`alembic/`), demo seeding (`backend/seed.py`), `/health` & `/api/health` endpoints | System Administrator | `NFR-05`, `NFR-06`, `NFR-07` | `Alembic_Version`, all 6 Core ORM Tables | `check_same_thread=False` + WAL pragmas (`DEF-001`); automated `alembic upgrade head` migrations (zero manual prod SQL); static `no-cache, must-revalidate` headers | Health endpoint latency ($<50\text{ ms}$); migration failure rate ($0\%$); DB write lock errors ($0$) |

---

## 4. Final Module Allocation Architecture (`M01` – `M08`)

The 19 stakeholder requirements consolidate cleanly into **8 modular software & governance components**:

| Module Code | Final Module Allocation | Primary Codebase & Artifact Ownership | Core Entities |
| :--- | :--- | :--- | :--- |
| **M01** | **Instructor Authentication & Account Management** | `backend/api/auth.py`, `backend/services/auth_service.py`, `backend/repositories/user_repo.py`, `backend/middleware/auth.py`, `frontend/routes/auth_routes.py`, `frontend/templates/profile.html` | `User` |
| **M02** | **Quiz & Question Bank Management** | `backend/api/quizzes.py`, `backend/api/questions.py`, `backend/services/quiz_service.py`, `backend/services/question_service.py`, `frontend/templates/quizzes/` | `Quiz`, `Question` |
| **M03** | **Live Session & Participant Access Control** | `backend/api/sessions.py`, `backend/services/session_service.py`, `backend/repositories/session_repo.py`, `frontend/routes/student_routes.py`, `frontend/templates/student/join.html` | `Session`, `Participant` |
| **M04** | **Proctored Assessment & Auto-Grading Engine** | `backend/services/grading_service.py`, `backend/services/session_service.py`, `frontend/templates/student/take.html`, `frontend/templates/student/results.html` | `Question`, `Participant`, `Submission` |
| **M05** | **Learning Mode, Streaks & Spaced Powerup Engine** | `backend/services/game_service.py`, `backend/api/sessions.py`, `frontend/static/js/app.js`, `frontend/templates/student/take.html` | `Quiz`, `Participant`, `Submission` |
| **M06** | **Analytics, Leaderboards & Reports (MIS)** | `backend/services/session_service.py`, `frontend/routes/teacher_routes.py`, `frontend/templates/dashboard.html`, `frontend/templates/sessions/results.html` | `Quiz`, `Session`, `Participant`, `Submission` |
| **M07** | **Data Integrity, Security & Q06 Defense Architecture** | `backend/db_models.py`, `backend/models.py`, `backend/main.py`, `frontend/templates/partials/_confirm_modal.html`, `frontend/static/js/app.js` | All 6 ORM Entities |
| **M08** | **Quality Assurance, TQM Governance & Platform Operations** | `tqm/` (`fmea.md`, `sipoc.md`, `pareto.md`, `fishbone.md`, `pdca.md`), `docs/`, `tests/`, `alembic/`, `backend/database.py`, `backend/seed.py` | All 6 ORM Entities + TQM/QA Artifacts |

> [!NOTE]
> **v2.0 Baseline vs. Planned v3.0 Expansion:** Modules **M01–M08** (`SH-01`–`SH-06`, Rows 1–19 above) represent the **Implemented & Verified `v2.0` Release** (125 passing QA checks). Multi-institutional onboarding, Solo Educator workspaces, commercial subscriptions, Super Admin governance, and proctored Real CBT workflows are specified below as **Planned `v3.0`** ([Roadmap](roadmap-v3.md), [Scope §4](scope.md#4-out-of-scope)).

---

## 4.1 Planned `v3.0` Expansion — Multi-Institutional SaaS & Real CBT (`SH-07` – `SH-12`, `M09` – `M13`)

> [!IMPORTANT]
> **Status — Planned (Not Yet Implemented):** None of the tables, routes, or modules in Section 4.1 exist in the `v2.0` codebase yet. They define the target SaaS & Real CBT architecture across Roadmap Phases 1–6.

### Planned SaaS & CBT Stakeholder Extensions (`SH-07` – `SH-12`)

| Stakeholder ID | Stakeholder / Actor | Category | Planned v3.0 System Scope | Q06 Relevance |
| :--- | :--- | :--- | :--- | :--- |
| **SH-07** | **Super Software Admin** | Platform Governance | Platform-wide tenant supervision, Institution KYB approval (unlocking `cbt` mode), suspension, plan overrides, audit review. | **High:** Enforces global tenant integrity and idempotent billing reconciliation. |
| **SH-08** | **Institution Admin** | Tenant Organizational Owner | Registers institution (`Institution` + trial `Subscription`), invites/approves staff (`Instructor`, `Exam Controller`, `Proctor`), manages Solo/Org billing & quotas. | **High:** Protected by canonical name/domain Search-Before-Add (`HTTP 409`) and token-rotating invite deduplication. |
| **SH-09** | **Exam Controller** | Institutional Assessment Authority | Schedules CBT windows, configures negative marking, locks question papers (`paper_locked`), imports CSV candidate rosters, publishes official results. | **High:** Uses Q06 CSV dry-run preview to catch duplicate roll numbers/emails before roster persistence. |
| **SH-10** | **Proctor / Invigilator** | Live Exam Operations | Monitors real-time browser telemetry console (`tab_blur`, `fullscreen_exit`, heartbeat), issues warnings, grants audited extra time, force-submits. | **Medium:** Logs non-duplicative monotonic proctor events and audited force-submit state transitions. |
| **SH-11** | **CBT Candidate** | High-Stakes Verified Student | Signs in via verified roster/Admit Code, answers with server timer + 5-state NTA palette + continuous autosave/resume, receives delayed published scorecards. | **High:** Protected by `UNIQUE(session_id, user_id)`, `UNIQUE(session_id, roll_number)`, and idempotent `UPSERT` autosave (`cbt_responses`). |
| **SH-12** | **Billing / Finance Operations** | Commercial Platform Operations | Defines plan tiers (`free_trial`..`enterprise`), quota caps (`allow_cbt_mode`, seat/concurrency limits), and webhook payment reconciliation. | **High:** Enforces payment webhook `idempotency_key` uniqueness and single active subscription per tenant. |

*(Note: Ephemeral **`SH-02` Learners & Class Test Students** continue with zero-account `/join` enhanced in Phase 1 with a Roll No. confirmation modal, while **Solo Educators** onboard under `SH-01` / `SH-08` via a 1-seat `inst_type="solo"` tenant.)*

### Planned `v3.0` Additional Modules (`M09` – `M13`)

| Module Code | Planned Module Allocation | Target Phase | Planned Key Entities |
| :--- | :--- | :--- | :--- |
| **M09** | **Multi-Institutional Onboarding, Solo Workspaces & Membership RBAC** | Phase 2 | `Institution`, `InstitutionMembership`, `InstitutionInvite`, `Quiz` (`institution_id`) |
| **M10** | **Subscription Plans, Quota Guard & Super Admin Control Plane** | Phase 3 | `SubscriptionPlan`, `Subscription`, `AuditLog` |
| **M11** | **CBT Candidate Roster, Scheduling, Admit Cards & Paper Locking** | Phase 4 | `CBTExamConfig`, `CBTRegistration` |
| **M12** | **Real CBT Exam Runner (Server Timer, 5-State Palette, Autosave & Resume)** | Phase 5 | `CBTResponse`, `Participant` (extended), `Submission` |
| **M13** | **Browser-Telemetry Proctor Console & Controller Result Release** | Phase 6 | `ProctorEvent`, `AuditLog`, `CBTExamConfig` (`results_published`) |

### Planned `v3.0` Stakeholder Traceability Preview

| No. | Stakeholder / Actor | Planned VOC Requirement | Target Module | Planned SRS IDs | Planned Controls / Poka-Yoke |
| :---: | :--- | :--- | :--- | :--- | :--- |
| **20** | Learner / Class Student (`SH-02`) | Confirm Roll No. on `/join` before submitting; keep `class_test` free of powerups. | **M03 / M04** (Phase 1) | `FR-MODE-01`, `FR-Q4` | Poka-Yoke Roll No. confirm modal before `POST`; `403` on powerups in `class_test` & `cbt` |
| **21** | Institution Admin (`SH-08`) & Instructor (`SH-01`) | Register an institution or 1-seat Solo Educator workspace, or join via invite/code without duplicate orgs or duplicate emails. | **M09** (Phase 2) | `FR-INST-01`–`04`, `FR-Q5` | Canonical `institutions.canonical_name` (`UNIQUE`); exclude consumer domains (`gmail.com`) from domain match; token-rotating `InstitutionInvite`; tenant-scoped `UNIQUE(institution_id, title)` |
| **22** | Super Admin (`SH-07`) & Billing Ops (`SH-12`) | Enforce subscription quotas, approve institutions (KYB) before Real CBT access, and prevent duplicate billing charges. | **M10** (Phase 3) | `FR-SUB-01`–`03`, `FR-Q6` | `PlanQuotaService` hard caps; KYB `verification_status == 'verified'` gate for `cbt`; webhook `idempotency_key` `UNIQUE`; out-of-band `super_admin` provisioning |
| **23** | Exam Controller (`SH-09`) | Import CSV candidate rosters without duplicates, lock papers before live CBT, and schedule exam windows & negative marking. | **M11** (Phase 4) | `FR-CBT-01`–`03`, `FR-Q7` | Q06 CSV dry-run collision preview; `UNIQUE(session_id, user_id)` & `UNIQUE(session_id, roll_number)`; `paper_locked` HTTP `409` edit block |
| **24** | CBT Candidate (`SH-11`) | Take timed CBTs with NTA 5-state palette, survive network disconnects seamlessly, and view official scores once published. | **M12** (Phase 5) | `FR-CBT-04`–`06`, `NFR-11` | Server-authoritative timer & auto-finalize; `UPSERT` `cbt_responses` (`UNIQUE(participant_id, question_id)`); single `Participant` resume; concealed score until `results_published` |
| **25** | Proctor (`SH-10`) & Exam Controller (`SH-09`) | Supervise live browser integrity events, handle audited interventions, and publish moderated CBT scorecards/CSV exports. | **M13** (Phase 6) | `FR-PROCTOR-01`–`02`, `FR-CTRL-01`–`02` | Browser telemetry events (`tab_blur`, `fullscreen_exit`); Poka-Yoke modals + `AuditLog` for time extensions/force-submits/publish; PostgreSQL `func.lower()` case-insensitive parity |

---

## 5. Stakeholder Power vs. Interest Grid (Mendelow's Matrix)

To prioritize quality requirements and communication channels across product engineering and operations, stakeholders are classified on the **Power vs. Interest Grid**:

```mermaid
quadrantChart
    title Stakeholder Power vs. Interest Matrix
    x-axis Low Interest --> High Interest
    y-axis Low Power --> High Power
    quadrant-1 Manage Closely (Key Players)
    quadrant-2 Keep Satisfied
    quadrant-3 Monitor (Minimum Effort)
    quadrant-4 Keep Informed
    "SH-01: Teacher": [0.85, 0.75]
    "SH-02: Student": [0.80, 0.40]
    "SH-03: Quality / QA": [0.95, 0.90]
    "SH-04: Institution": [0.40, 0.85]
    "SH-05: Engineering": [0.90, 0.65]
    "SH-06: Platform Ops": [0.60, 0.55]
```

### Engagement Strategy by Quadrant
1. **Manage Closely (High Power, High Interest):**
   - **SH-03 (Quality Manager / QA Lead):** Release candidates must meet 100% automated/manual QA gates, zero critical defects, and empirical SQC/FMEA risk targets.
   - **SH-01 (Teacher / Instructor):** Authoring, session hosting, profile security, and live analytics workflows remain frictionless and Q06-guarded.
2. **Keep Satisfied (High Power, Low/Moderate Interest):**
   - **SH-04 (Institution / Exam Governance):** Enforce storage-level integrity, payload answer hiding, and ISO 8601 auditability.
3. **Keep Informed (Low/Moderate Power, High Interest):**
   - **SH-02 (Student / Participant):** Ensure intuitive PIN join, dual-mode responsiveness, transparent scorecards, and fair grading.
   - **SH-05 (Software Engineering Team):** Maintain 3-tier decoupling, Pydantic pre-add boundaries, and CSP compliance.
4. **Monitor (Moderate Power, Moderate Interest):**
   - **SH-06 (System Administrator / Platform Ops):** Provide `/health` and `/api/health` readiness probes, Alembic migrations, and reproducible seed utilities.

---

## 6. Downstream Traceability Links

All rows and modules in Sections 2–4 reflect the **Implemented `v2.0` Release**, while Section 4.1 documents the **Planned `v3.0` SaaS & Real CBT** expansion:
- **v3.0 Phased Implementation Roadmap:** [docs/roadmap-v3.md](roadmap-v3.md) (Phases 0–6, Solo Educator & Browser-Telemetry decisions)
- **Voice of Stakeholder & CTQ Trees:** [docs/voice-of-stakeholder.md](voice-of-stakeholder.md) (`VoS-01`–`VoS-21` Verified; `VoS-22`–`VoS-33` Planned)
- **Software Requirements Specification:** [docs/SRS.md](SRS.md)
- **Relational Schema & Constraints:** [docs/database-design.md](database-design.md) & [backend/db_models.py](../backend/db_models.py)
- **Verification & QA Evidence (99 Automated + 26 Manual = 125 Checks):** [docs/testing.md](testing.md) & [docs/manual-test-plan.md](manual-test-plan.md)
- **Defect & Root-Cause Governance:** [docs/defect-log.md](defect-log.md) & [tqm/](../tqm/)
