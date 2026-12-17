# Voice of the Stakeholder (VoS) & CTQ Translation

**Course:** BBAT104 — Fundamentals of Total Quality Management (TQM)  
**Academic Session:** 2026–27  
**Student:** Saksham Singh Saloni (Roll No: AU-24-5271)  
**Project Baseline:** Baseline No. 9 — Online Quiz System  
**Assigned Quality Goal:** Q06 — Reduce Duplicate Entries  
**Document Version:** 3.1 (Unified `SH-01`–`SH-12` Voice-to-CTQ Breakdown across `VoS-01`–`VoS-33`)  
**Date:** 2026-12-16  

---

## 1. Introduction & TQM Methodology

In Total Quality Management (TQM) and Six Sigma frameworks, product excellence begins with listening to the **Voice of the Customer (VoC)** and **Voice of the Stakeholder (VoS)**. Stakeholders articulate requirements in informal, natural language ("raw voices"). Converting these voices through a structured **Critical to Quality (CTQ) Flowdown** eliminates ambiguity and scope drift:

```mermaid
flowchart LR
    VOC["🗣️ Stakeholder Voice\n(Qualitative statement)"] --> NEED["🎯 Interpreted Need\n(Core operational objective)"]
    NEED --> DRIVER["⚙️ Quality Driver\n(System capability or process)"]
    DRIVER --> CTQ["📊 CTQ Metric\n(Verifiable engineering spec)"]
    CTQ --> REQ["📝 SRS Requirement\n(Traceable ID)"]
```

This document executes **Stage 2** of the TQM pipeline, organizing all **33 verified stakeholder voices (`VoS-01`–`VoS-33`)** directly under their owning **12 stakeholder groups (`SH-01`–`SH-12`)** from [Stage 1 (`docs/stakeholders.md`)](stakeholders.md) (mirrored in [`BBAT104_Stakeholder_Analysis_[AU-24-5271].xlsx`](../tqm/BBAT104_Stakeholder_Analysis_[AU-24-5271].xlsx)).

---

## 2. Voice to CTQ Translation Matrices (Grouped by Stakeholder `SH-01` – `SH-12`)

### 2.1 `SH-01`: Teacher / Instructor / Quiz Conductor (Primary Internal Customer)

```mermaid
flowchart TD
    V1["Voice: 'I don't want to accidentally create the same quiz twice when clicking save.'"]
    N1["Need: Duplicate quiz prevention"]
    D1["Driver: Title uniqueness check & canonical whitespace check"]
    C1["CTQ: 0 duplicate quiz titles per tenant in DB; 409 Conflict returned"]
    V1 --> N1 --> D1 --> C1

    V2["Voice: 'I shouldn't accidentally put the same question into a quiz multiple times.'"]
    N2["Need: Scoped duplicate question prevention"]
    D2["Driver: Search-Before-Add check within quiz scope"]
    C2["CTQ: Identical question text blocked within same quiz ID; 409 Conflict"]
    V2 --> N2 --> D2 --> C2

    V3["Voice: 'If I misclick delete, my quiz shouldn't vanish immediately.'"]
    N3["Need: Interactive safety net for destructive operations"]
    D3["Driver: Poka-Yoke / Confirmation Dialogs"]
    C3["CTQ: 100% of DELETE operations require explicit client confirmation"]
    V3 --> N3 --> D3 --> C3
```

| VoS ID | Stakeholder | Raw Voice Statement | Interpreted Need | Quality Driver | CTQ Metric / Specification | Target SRS ID |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **VoS-01** | SH-01 (Teacher) | *"I don't want to accidentally create the same quiz twice when clicking save."* | Prevent duplicate quiz entries. | Search Before Add + Canonical DB Unique index (`func.lower()`). | Title collision check (case-insensitive, multi-space collapsed). `HTTP 409` returned on collision. $0$ duplicate quiz titles allowed per tenant. | `FR-Q1`, `FR-Q3`, `FR-01`, `FR-03` |
| **VoS-02** | SH-01 (Teacher) | *"I shouldn't accidentally put the same question into a quiz multiple times."* | Prevent duplicate questions within a quiz. | Composite functional uniqueness validation (`uq_quiz_question_text_ci`). | Search before adding question to quiz. Duplicate question text in the same `quiz_id` rejected with `409`. | `FR-Q1`, `FR-Q3`, `FR-05`, `FR-07` |
| **VoS-03** | SH-01 (Teacher) | *"If I misclick delete, my entire quiz shouldn't vanish without warning."* | Error-proofing against accidental data deletion or room close. | Poka-Yoke confirmation dialogs. | 100% of delete and session termination UI actions require explicit confirmation via modal dialog. | `FR-Q4`, `FR-04`, `FR-08` |
| **VoS-04** | SH-01 (Teacher) | *"I need to see how many questions are in each quiz and monitor live sessions without refreshing."* | Intuitive assessment management, workspace isolation, and diagnostic breakdowns. | Tenant-scoped aggregates, `4s` polling & Topic/Type Pareto diagnostics. | Dashboard/quiz list scope strictly by `creator_id`; active sessions auto-sync every `4s`; diagnostics report `< 50%` struggles cleanly. | `FR-02`, `FR-14` |
| **VoS-18** | SH-01 (Teacher) | *"I need to view my teaching impact metrics, keep my profile name up to date, and maintain secure account credentials."* | Instructor profile, unified teaching analytics, and password lifecycle. | Single Source of Truth stats (`get_instructor_stats`) & Tier 2 validated AJAX updates. | Dashboard & Profile show identical tenant-scoped stats; display name trims whitespace; password update verifies bcrypt hash. | `FR-15` |
| **VoS-19** | SH-01, SH-02 | *"Instructors need both strict summative exams and interactive formative practice sessions."* | Support Dual/Multi-Mode Assessment per quiz. | Mode configuration (`learning` vs. `class_test` / `cbt`) & mode governance. | Instructors toggle modes on creation; summative modes block powerups/retries with `HTTP 403`. | `FR-16` |
| **VoS-21** | SH-01 (Teacher) | *"My account should stay private across logouts and shared computers, with no duplicate instructor signups."* | Secure instructor authentication and session invalidation. | Signed HTTP-only cookie + `Cache-Control: no-store` middleware + unique email guard. | `ix_users_email` blocks duplicate signup (`409`); logout clears cookie and HTML routes bypass bfcache (`no-store`). | `FR-AUTH-01`–`03` |
| **VoS-24** | SH-01 & SH-08 | *"Two colleges must both be able to name a quiz 'Midterm Exam', and teachers at two coaching institutes shouldn't need two logins."* | Tenant-scoped uniqueness + decoupled identity/membership roles. | `UNIQUE(institution_id, lower(title))` + `InstitutionMembership` RBAC. | Zero cross-college title collisions; 1 global `User` holds distinct roles per tenant; `403/404` across tenants. | `FR-INST-03`, `FR-INST-04`, `NFR-09` |

---

### 2.2 `SH-02`: Student / Learner / Class Test Participant (Primary External Customer)

```mermaid
flowchart TD
    V4["Voice: 'My answer should be marked right even if I typed Python vs python.'"]
    N4["Need: Fair, intelligent evaluation"]
    D4["Driver: Normalized automated grading"]
    C4["CTQ: Exact match after casefolding and whitespace trimming = 100% accuracy"]
    V4 --> N4 --> D4 --> C4

    V5["Voice: 'If my Wi-Fi jitters, I shouldn't submit twice or get disqualified.'"]
    N5["Need: Idempotent session join & answer submission"]
    D5["Driver: Unique composite constraints on participant and submission"]
    C5["CTQ: 1 participant record per (session, identifier); 1 submission per (participant, question)"]
    V5 --> N5 --> D5 --> C5
```

| VoS ID | Stakeholder | Raw Voice Statement | Interpreted Need | Quality Driver | CTQ Metric / Specification | Target SRS ID |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **VoS-05** | SH-02 (Student) | *"My answer should be counted correct even if I used different capital letters, accidental spaces, or a valid synonym."* | Case-insensitive, whitespace-tolerant & alias-aware grading. | Canonical normalization + multi-alias matching (`GradingService`). | Grading normalizes expected, alternate `accepted_answers`, and submitted answers via `' '.join(...split()).casefold()`. False negatives $= 0\%$. Blank/skipped items cleanly score $0$ pts. | `NFR-03`, `FR-12` |
| **VoS-06** | SH-02 (Student) | *"If my internet lags and I double-click submit, I shouldn't get an error or duplicate score."* | Submission idempotency; duplicate join prevention; sticky form recovery. | Database composite uniqueness + Poka-Yoke double-submit lock + sticky join SSR. | Enforce `uq_session_participant` and `uq_participant_question`; closed sessions evict cleanly; duplicate join preserves `student_name`. | `FR-Q1`, `FR-10`, `FR-11` |
| **VoS-07** | SH-02 (Student) | *"I want to see my score and which questions I got right as soon as I finish."* | Immediate, transparent performance feedback. | Automated result compilation. | Scorecard with points, accuracy rate, optional peak streak/powerups, and question breakdown renders in $< 100\text{ ms}$. | `FR-13` |
| **VoS-20** | SH-02 (Student) | *"In practice mode, give me streaks and second-chance learning tools without letting people cheat or game scores."* | Gamified formative recovery with anti-abuse Q06 guardrails. | Gamified Streak & Spaced Retrieval Engine (`GameService`). | 1 powerup every 3 streaks (`MAX_POWERUPS=3`, distinct draw); Second Chance enforces 3-question cooldown (or Final Redemption) and updates existing `Submission` row in place (`0` duplicates). | `FR-17`, `FR-Q1` |
| **VoS-22** | SH-02 (Learner / Student) | *"Separate fun Learning quizzes from strict Class Unit Tests, and let me double-check my Roll No. before joining so typos don't block me."* | Explicit `learning` vs `class_test` mode split + Roll No. typo guard without login friction. | 3-Mode taxonomy + `/join` Poka-Yoke Roll No. modal. | Confirm pop-up intercepts 100% of `/join` submits; `class_test` blocks powerups (`403`); account-free join preserved. | `FR-MODE-01`, `FR-Q4` |

---

### 2.3 `SH-03`: Quality Manager / QA Lead (Quality Governance & Release Gatekeeper)

| VoS ID | Stakeholder | Raw Voice Statement | Interpreted Need | Quality Driver | CTQ Metric / Specification | Target SRS ID |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **VoS-08** | SH-03 (QA Lead) | *"Maintain full end-to-end traceability from stakeholder voices through requirements, code modules, and test evidence."* | Process rigor and auditability across releases. | Quality governance & 11-column traceability matrix. | $100\%$ bidirectional traceability linking every Stakeholder & Voice to Module, Code, Test, and Defect Log. | `SRS §1.3`, `SRS §7` |
| **VoS-09** | SH-03 (QA Lead) | *"Every discovered defect must be logged with empirical metrics and 5-Why root cause data to drive FMEA and pre-release QA defect analytics."* | Internal QA defect analytics for continuous improvement. | IEEE 829 Defect Register & Pre-Release QA Pareto/Fishbone. | Automated JUnit XML reports + Defect Register tracking severity, 5-Why RCA, and closure for $100\%$ of 26 internal QA defects (`DEF-001`–`DEF-026`). | `docs/testing.md`, `docs/defect-log.md`, `tqm/` |
| **VoS-10** | SH-03 (QA Lead) | *"Verify objectively before release that every Q06 anti-duplicate defense, 3-mode flow, SaaS RBAC, CBT & diagnostic check passes 100%."* | Repeatable automated and manual release gating. | CI automated regression suite + manual verification. | $100\%$ pass rate across **152 automated pytest tests** (`16` modules) and **36 manual test scenarios (`TC-MAN-01`–`36`)** = **188 verified checks**. | `FR-Q1`–`FR-Q7`, `NFR-08` |

---

### 2.4 `SH-04`: Institution / Assessment Governance (Client Compliance)

| VoS ID | Stakeholder | Raw Voice Statement | Interpreted Need | Quality Driver | CTQ Metric / Specification | Target SRS ID |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **VoS-11** | SH-04 (Institution) | *"Assessment data must remain consistent and untampered with; deleting a quiz must not leave orphaned questions."* | Relational referential integrity and answer-key security. | Foreign key cascade rules + answer stripping + deterministic shuffling. | `ON DELETE CASCADE` yields $0$ orphans; student question payloads omit `correct_answer` (`0` leaks); options shuffle per participant. | `NFR-01`, `FR-Q1`, `FR-16` |
| **VoS-12** | SH-04 (Institution) | *"System timestamps must record exactly when quizzes, sessions, and submissions occur."* | Chronological audit trail. | ISO 8601 UTC timestamps. | All tables include non-nullable `created_at` / `started_at` / `joined_at` / `submitted_at` in standardized ISO format. | `NFR-02` |

---

### 2.5 `SH-05`: Software Engineering Team (Internal Maintainers)

| VoS ID | Stakeholder | Raw Voice Statement | Interpreted Need | Quality Driver | CTQ Metric / Specification | Target SRS ID |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **VoS-13** | SH-05 (Engineering) | *"The codebase should have clean separation so UI changes don't break database queries, and follow CSP Level 3 security."* | Maintainable, decoupled architecture & clean frontend boundary. | Three-tier separation (API $\rightarrow$ Service $\rightarrow$ Repo) + SSOT `app.js`. | Services contain zero SQL; Repositories contain zero HTTP/UI logic; templates have zero inline JS handlers (`0` CSP violations). | `NFR-04`, `architecture` |
| **VoS-14** | SH-05 (Engineering) | *"Input validation should catch bad data at the boundary before it hits the database."* | Robust defensive programming (Pre-add validation). | Pydantic schema validation. | Empty/whitespace strings, invalid MCQ option counts ($<2$ or $>6$), or answers absent from options rejected with `422`/`400` before DB call. | `FR-Q2`, `backend/models.py` |

---

### 2.6 `SH-06`: System Administrator / Platform Ops (Support & Operations)

| VoS ID | Stakeholder | Raw Voice Statement | Interpreted Need | Quality Driver | CTQ Metric / Specification | Target SRS ID |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **VoS-15** | SH-06 (Platform Ops) | *"The system must handle multiple concurrent student submissions during an exam without database file-lock errors."* | Concurrency and multi-user scalability. | Production RDBMS support & SQLite concurrency pragmas. | Engine supports concurrent writes via PostgreSQL pooling or SQLite WAL + `check_same_thread=False`. Write timeouts $= 0$. | `NFR-05`, `ADR-002` |
| **VoS-16** | SH-06 (Platform Ops) | *"Database schema changes must be reproducible and automated across environments."* | Version-controlled schema management. | Alembic schema migration scripts. | All DDL managed through **13 tracked Alembic migrations** (`alembic upgrade head`, SQLite & PG parity). Manual SQL scripts on prod $= 0$. | `NFR-06`, `alembic/` |
| **VoS-17** | SH-06 (Platform Ops) | *"I need health-check endpoints to verify backend availability and uptime."* | Operational observability. | Readiness health probes. | `GET /health` and `GET /api/health` return `200 OK` JSON status with documentation link in $< 50\text{ ms}$. | `NFR-07`, `backend/main.py` |
| **VoS-33** | SH-06 (Platform Ops) | *"Case-insensitive uniqueness constraints must run identically on PostgreSQL production as well as local SQLite."* | Zero-friction production PostgreSQL DDL parity & security hardening. | Dialect-safe `func.lower()` functional indexing + rate limiting + prod `SECRET_KEY` check. | `alembic upgrade head --sql` (postgres) passes with $0$ `COLLATE NOCASE` syntax errors across all 13 revisions. | `NFR-10`, `NFR-12` |

---

### 2.7 `SH-07`: Super Software Admin (Platform Governance)

| VoS ID | Stakeholder | Raw Voice Statement | Interpreted Need | Quality Driver | CTQ Metric / Specification | Target SRS ID |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **VoS-25** | SH-07 (Super Admin) | *"Verify genuine institutions before letting them host high-stakes Real CBTs, and allow suspending abusive tenants cleanly."* | Platform trust gating (KYB) & tenant lifecycle governance. | `verification_status` gate + isolated `/super-admin` console + `AuditLog`. | Unverified orgs allowed `learning`/`class_test` trial, blocked from `cbt` (`403`); zero client self-promotion to `super_admin`. | `FR-SUB-01`, `FR-Q6` |

---

### 2.8 `SH-08`: Institution Admin (Tenant Organizational Owner)

| VoS ID | Stakeholder | Raw Voice Statement | Interpreted Need | Quality Driver | CTQ Metric / Specification | Target SRS ID |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **VoS-23** | SH-08 (Admin) & SH-01 (Solo) | *"Let colleges register an organization or freelance tutors pick a Solo plan, and let staff join existing orgs via invite without creating duplicate orgs."* | Multi-tenant onboarding (Institution / Join / 1-seat Solo workspace) with Q06 tenant deduplication. | `Institution`, `InstitutionInvite`, `InstitutionMembership` + Search-Before-Add. | Canonical `canonical_name` (`UNIQUE`) returns `409` on duplicate org; resend invite rotates token; Solo plan provisions 1-seat tenant. | `FR-INST-01`, `FR-INST-02`, `FR-Q5` |

*(See also [`VoS-24`](#21-sh-01-teacher--instructor--quiz-conductor-primary-internal-customer) above for tenant-scoped quiz titles & multi-organization switching co-owned with `SH-01`.)*

---

### 2.9 `SH-09`: Exam Controller (Institutional Assessment Authority)

| VoS ID | Stakeholder | Raw Voice Statement | Interpreted Need | Quality Driver | CTQ Metric / Specification | Target SRS ID |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **VoS-27** | SH-09 (Controller) | *"Upload our candidate list via CSV, catch duplicate roll numbers before import, and generate verified Admit Cards."* | Verified candidate roster onboarding with pre-commit dedupe. | CSV dry-run Q06 validator + `CBTRegistration`. | 100% of duplicate CSV `roll_number`/`email` rows flagged prior to commit; unauthorized students blocked (`403`). | `FR-CBT-01`, `FR-Q7` |
| **VoS-28** | SH-09 (Controller) | *"Schedule strict start/cutoff windows, configure negative marking, and lock the quiz paper so teachers can't edit it mid-exam."* | Exam schedule enforcement & immutable exam papers. | `CBTExamConfig` + `paper_locked` mutation guard. | Scheduled/live CBT quizzes reject question edits (`409`); early/late join boundaries enforced strictly by server UTC clock. | `FR-CBT-02`, `FR-CBT-03` |
| **VoS-32** | SH-09 & SH-11 | *"Hold Real CBT results privately until the Exam Controller reviews anomalies and publishes official scorecards."* | Controlled, verifiable result publication, official exports & CBT diagnostics. | Delayed reveal (`results_published` lock), Controller release modal & `/diagnostics`. | Candidate sees receipt only until `results_published=True`; post-publish exposes negative-marked scorecards, CSV/PDF gradebooks & Diagnostic Reports. | `FR-CTRL-01`, `FR-CTRL-02` |

---

### 2.10 `SH-10`: Proctor / Invigilator (Live Exam Operations)

| VoS ID | Stakeholder | Raw Voice Statement | Interpreted Need | Quality Driver | CTQ Metric / Specification | Target SRS ID |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **VoS-31** | SH-10 (Proctor) | *"Show live connection/tab-switch flags during Real CBTs and keep an audit trail for extra time or force-submits."* | Non-invasive live exam supervision & accountable interventions. | `ProctorEvent` telemetry + `/proctor` console + `AuditLog`. | Tab-blur, fullscreen-exit, and heartbeat drops appear live; $100\%$ of extensions/force-submits log actor & reason. | `FR-PROCTOR-01`, `FR-PROCTOR-02` |

---

### 2.11 `SH-11`: CBT Candidate (High-Stakes Verified Student)

| VoS ID | Stakeholder | Raw Voice Statement | Interpreted Need | Quality Driver | CTQ Metric / Specification | Target SRS ID |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **VoS-29** | SH-11 (Candidate) | *"Guarantee exact server countdown timing that submits automatically if time runs out even if my network drops at the end."* | Fair, tamper-proof CBT exam timing. | Authoritative server deadline + auto-finalization guard. | `remaining_seconds` computed from server UTC; expired attempts auto-finalize without client reliance. | `FR-CBT-04`, `NFR-11` |
| **VoS-30** | SH-11 (Candidate) | *"Give me a real NTA-style 5-state question palette with Save & Next and Review flags, and restore everything if my browser reloads."* | Authentic CBT ergonomics + continuous autosave resilience. | `cbt_responses` (`UPSERT`) + idempotent `Participant` resume. | Reconnecting restores 100% of saved responses, 5-state badges, and remaining seconds with $0$ duplicate participant rows. | `FR-CBT-05`, `FR-CBT-06` |

*(See also [`VoS-32`](#29-sh-09-exam-controller-institutional-assessment-authority) for delayed CBT scorecard visibility co-owned with `SH-09`.)*

---

### 2.12 `SH-12`: Billing / Finance Operations (Commercial Platform Operations)

| VoS ID | Stakeholder | Raw Voice Statement | Interpreted Need | Quality Driver | CTQ Metric / Specification | Target SRS ID |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **VoS-26** | SH-12 (Billing Ops) | *"Enforce INR plan seat and concurrency limits cleanly and prevent duplicate billing activation from webhook retries."* | Subscription quota governance & idempotent payment processing. | `PlanQuotaService` + `AuditLog` webhook `idempotency_key`. | Exceeding plan seats/quizzes/CBT flag fails cleanly (`402`/`403`); replayed webhook keys produce $0$ duplicate activations; INR UI formatted via `en-IN`. | `FR-SUB-02`, `FR-SUB-03`, `FR-Q6` |

---

## 3. Master VoS-to-SRS Requirements Traceability Summary (`VoS-01` – `VoS-33`)

| Voice ID | Originating Stakeholder | Core Quality Need | Assigned SRS Requirement ID |
| :--- | :--- | :--- | :--- |
| **VoS-01** | SH-01 (Teacher) | Duplicate quiz title prevention & canonical matching | `FR-Q1`, `FR-Q3`, `FR-01`, `FR-03` |
| **VoS-02** | SH-01 (Teacher) | Scoped duplicate question prevention | `FR-Q1`, `FR-Q3`, `FR-05`, `FR-07` |
| **VoS-03** | SH-01 (Teacher) | Interactive deletion & termination confirmation | `FR-Q4`, `FR-04`, `FR-08`, `FR-09` |
| **VoS-04** | SH-01 (Teacher) | Overview quiz stats, live monitoring & Pareto diagnostics | `FR-02`, `FR-14` |
| **VoS-05** | SH-02 (Student) | Case-insensitive, whitespace-trimmed, multi-alias & skip-tolerant grading | `NFR-03`, `FR-12` |
| **VoS-06** | SH-02 (Student) | Idempotent joins, double-submit protection & sticky form recovery | `FR-Q1`, `FR-10`, `FR-11` |
| **VoS-07** | SH-02 (Student) | Instant result transparency & scorecard | `FR-13` |
| **VoS-08** | SH-03 (QA Lead) | TQM pipeline compliance & 11-column traceability | `SRS §1.3`, `SRS §7` |
| **VoS-09** | SH-03 (QA Lead) | Internal QA defect logging for FMEA & pre-release Pareto (`DEF-001`–`DEF-026`) | `docs/testing.md`, `docs/defect-log.md`, `tqm/` |
| **VoS-10** | SH-03 (QA Lead) | Automated & manual Q06 verification (152 + 36 = 188 checks) | `FR-Q1`–`FR-Q7`, `NFR-08` |
| **VoS-11** | SH-04 (Institution) | Cascade integrity, answer-key omission & option shuffling | `NFR-01`, `FR-Q1`, `FR-16` |
| **VoS-12** | SH-04 (Institution) | Chronological ISO 8601 audit timestamps | `NFR-02` |
| **VoS-13** | SH-05 (Engineering) | 3-tier decoupling & strict CSP Level 3 frontend | `NFR-04` |
| **VoS-14** | SH-05 (Engineering) | Pre-add Pydantic boundary validation | `FR-Q2` |
| **VoS-15** | SH-06 (Platform Ops) | Concurrent multi-user persistence | `NFR-05`, `ADR-002` |
| **VoS-16** | SH-06 (Platform Ops) | Reproducible Alembic migrations (13 revisions, PG/SQLite parity) | `NFR-06`, `NFR-10` |
| **VoS-17** | SH-06 (Platform Ops) | Uptime health check endpoints (`/health`, `/api/health`) | `NFR-07` |
| **VoS-18** | SH-01 (Teacher) | Instructor profile dashboard, display name update & password change | `FR-15` |
| **VoS-19** | SH-01, SH-02 | Dual/Multi-Mode Assessment (`learning` vs. `class_test`/`cbt`) | `FR-16` |
| **VoS-20** | SH-02 (Student) | Capped powerups (`MAX_POWERUPS=3`), distinct drops & Spaced Second Chance | `FR-17`, `FR-Q1` |
| **VoS-21** | SH-01 (Teacher) | Instructor account registration, login security & anti-bfcache logout guard | `FR-AUTH-01`–`03` |
| **VoS-22** | SH-02 (Learner / Student) | 3-Mode taxonomy (`learning`/`class_test`/`cbt`) & `/join` Roll No. confirmation modal | `FR-MODE-01`, `FR-Q4` |
| **VoS-23** | SH-08 / SH-01 (Admin / Solo) | Institution signup, invite join, Solo Tutor 1-seat workspace & Q06 org dedupe | `FR-INST-01`, `FR-INST-02`, `FR-Q5` |
| **VoS-24** | SH-01 / SH-08 | Tenant-scoped quiz uniqueness & multi-org membership switcher | `FR-INST-03`, `FR-INST-04`, `NFR-09` |
| **VoS-25** | SH-07 (Super Admin) | Institution KYB verification gate for Real CBT & tenant suspension | `FR-SUB-01`, `FR-Q6` |
| **VoS-26** | SH-12 (Billing Ops) | Subscription plan INR quotas & idempotent billing webhook handling | `FR-SUB-02`, `FR-SUB-03`, `FR-Q6` |
| **VoS-27** | SH-09 (Exam Controller) | CSV candidate roster import with Q06 duplicate preview & Admit Cards | `FR-CBT-01`, `FR-Q7` |
| **VoS-28** | SH-09 (Exam Controller) | CBT schedule windows, negative marking & pre-exam paper locking | `FR-CBT-02`, `FR-CBT-03` |
| **VoS-29** | SH-11 (CBT Candidate) | Authoritative server timer & expiry auto-finalization | `FR-CBT-04`, `NFR-11` |
| **VoS-30** | SH-11 (CBT Candidate) | NTA 5-state question palette, continuous autosave & disconnect resume | `FR-CBT-05`, `FR-CBT-06` |
| **VoS-31** | SH-10 (Proctor) | Live browser telemetry monitoring, warnings & audited interventions | `FR-PROCTOR-01`, `FR-PROCTOR-02` |
| **VoS-32** | SH-09 / SH-11 | Concealed CBT scores until Exam Controller moderation, official publish & diagnostics | `FR-CTRL-01`, `FR-CTRL-02` |
| **VoS-33** | SH-06 (Platform Ops) | PostgreSQL & SQLite dialect-safe case-insensitive uniqueness parity | `NFR-10`, `NFR-12` |

---

## 4. Downstream Traceability Status

Stage 2 traceability feeds directly into the delivered **`QuizzUp v3.1`** engineering & TQM ecosystem:
1. **Requirements Specification:** [docs/SRS.md](SRS.md) (`FR-AUTH-01`–`03`, `FR-01`–`17`, `FR-MODE/INST/SUB/CBT/PROCTOR/CTRL`, `FR-Q1`–`Q7`, `NFR-01`–`12` — **100% Implemented**).
2. **House of Quality (HOQ / QFD):** [tqm/hoq.md](../tqm/hoq.md) & [BBAT104_House_of_Quality_HOQ_[AU-24-5271].xlsx](../tqm/BBAT104_House_of_Quality_HOQ_[AU-24-5271].xlsx).
3. **Module Allocation & Excel Register:** [docs/stakeholders.md](stakeholders.md) & [BBAT104_Stakeholder_Analysis_[AU-24-5271].xlsx](../tqm/BBAT104_Stakeholder_Analysis_[AU-24-5271].xlsx) (`M01`–`M13` Verified).
4. **Verification & Quality Audits:** [docs/testing.md](testing.md), [docs/defect-log.md](defect-log.md), and [tqm/](../tqm/README.md).
