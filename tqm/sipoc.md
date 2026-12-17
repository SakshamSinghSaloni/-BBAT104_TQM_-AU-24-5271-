# SIPOC Process Map — Online Quiz Assessment System (**QuizzUp**)

**Project:** Online Quiz System — Quality-Engineered Multi-Tier Anti-Duplicate Architecture  
**Course:** BBAT104 — Fundamentals of Total Quality Management  
**Baseline:** Baseline No. 9 (Quality Goal Implementation)  
**Milestone:** Stage 8+ — Expanded Process Architecture & Quality Artefacts  
**Standard:** ISO 9001:2015 Clause 4.4 (Quality Management System & Its Processes)  
**Last Updated:** 2026-12-16  

---

## 1. Process Overview & Objectives

In Total Quality Management (TQM), **SIPOC** (**S**uppliers, **I**nputs, **P**rocess, **O**utputs, **C**ustomers) defines the exact boundaries, inputs, transformations, and measurable deliverables of every operational workflow.

For the **Online Quiz Assessment System (`QuizzUp v3.1`)**, three synchronized lifecycles govern platform operations:
1. **Lifecycle 1: Instructor Authentication, Quiz Authoring & Session Administration** *(Instructor Perspective — Modules `M01`, `M02`, `M03`, `M06`)*
2. **Lifecycle 2: Live Classroom / Learning Participation & Automated Evaluation** *(Student Perspective — Modules `M03`, `M04`, `M05`)*
3. **Lifecycle 3: Multi-Tenant SaaS Onboarding, Real CBT Runner, Proctoring & Diagnostics** *(SaaS & CBT Perspective — Modules `M09`–`M13`)*

Both lifecycles embed the **4-Tier Q06 Anti-Duplicate Defense Architecture**, multi-instructor tenant isolation (`creator_id`), and real-time telemetry synchronization.

---

## 2. High-Level SIPOC Flowchart

```mermaid
flowchart LR
    subgraph S["1. SUPPLIERS"]
        S1["Instructors & Org Admins (SH-01, SH-08)"]
        S2["Super Admin, Controller & Proctor (SH-07, SH-09, SH-10, SH-12)"]
        S3["Students & CBT Candidates (SH-02, SH-11, SH-03, SH-04)"]
    end

    subgraph I["2. INPUTS"]
        I1["Auth, Tenant Signup & INR Plan Quotas"]
        I2["Quizzes (3 Modes), Multi-Alias Items & Topics"]
        I3["PIN + Roll No. OR CSV Roster & UTC Window"]
        I4["Responses, Powerups & Browser Telemetry"]
    end

    subgraph P["3. PROCESS (QuizzUp v3.1 Core)"]
        P1["RBAC, KYB Gate & Profile SSOT"]
        P2["Canonical Sanitization & Pydantic Bounds"]
        P3["Search-Before-Add 409, CSV Dry-Run & Paper Lock"]
        P4["3-Mode Delivery, 5-State CBT UPSERT & Proctoring"]
    end

    subgraph O["4. OUTPUTS"]
        O1["Scoped Quiz Banks & Collision-Free PINs"]
        O2["Admit Cards & Deterministic Auto-Grades"]
        O3["Live Monitor, Diagnostic Pareto & AuditLogs"]
        O4["Delayed Official Scorecards, CSV & PDF Exports"]
    end

    subgraph C["5. CUSTOMERS"]
        C1["Students & CBT Examinees (SH-02, SH-11)"]
        C2["Faculty, Controllers & Proctors (SH-01, SH-09, SH-10)"]
        C3["Institution, QA & Platform Auditors (SH-03, SH-04, SH-08)"]
    end

    S --> I
    I --> P
    P --> O
    O --> C

    classDef stage fill:#f5f3ff,stroke:#6d28d9,stroke-width:2px;
    class S,I,P,O,C stage;
```

---

## 3. Lifecycle 1: Instructor Auth, Authoring & Live Session Admin

### 3.1 Process Boundaries
- **Start Trigger:** Instructor registers (`/auth/register`) or logs in (`/auth/login`), manages `/profile`, authors quizzes/questions (`/quizzes`), and launches a live session (`/quizzes/{id}/sessions`).
- **Stop Trigger:** Active 6-character PIN is monitored live via 4-second auto-polling analytics (`/sessions/{id}/results`) and closed cleanly via **End Live Session**.

### 3.2 SIPOC Matrix Table

| Element | Component | Detailed Specifications & Criteria |
| :--- | :--- | :--- |
| **Suppliers (S)** | • Instructor (`SH-01`)<br>• Quality Manager / QA Lead (`SH-03`)<br>• System Administrator (`SH-06`) | Authenticated educators (`role='teacher'`) creating assessments under `Quiz.creator_id` tenant boundaries. |
| **Inputs (I)** | • Credentials (`email`, `password`, display `name`)<br>• Quiz Metadata (`title`, `description`, `mode`: `class_test`/`learning`/`cbt`)<br>• Question Items (MCQ `2–6` options, True/False, multi-alias Short Answer, optional `topic` tag) & Point Weights ($1\text{–}100$) | Canonical UTF-8 strings (`" ".join(v.split())`), verified answer keys, bcrypt hashes. |
| **Process (P)** | **Step 1:** Bcrypt Auth & `login_count` Onboarding (`AuthService`)<br>**Step 2:** Tier 2 Canonical Input Sanitization (Pydantic v2)<br>**Step 3:** Tier 3 Search-Before-Add Check (`409` Conflict)<br>**Step 4:** Tier 1 ORM Persistence (`func.lower()` functional index + tenant/creator isolation)<br>**Step 5:** 6-Char Session Generation, `4s` Polling Sync & Session Close (`SessionService`) | Sequential server-enforced pipeline backed by SQLAlchemy transactions and HTTP `no-store` anti-bfcache headers (`DEF-020`). |
| **Outputs (O)** | • Signed HTTP-only cookie (`quiz_session`)<br>• Creator-Scoped Quiz & Question Catalog<br>• Collision-Free 6-Char Session PIN (`active` / `ended`)<br>• Live Leaderboard & SQC Accuracy Breakdown<br>• Poka-Yoke Delete/Close Modals (`_confirm_modal.html`) | Unified metrics across `/dashboard` & `/profile` (`get_instructor_stats` SSOT), live polling analytics (`DEF-015`). |
| **Customers (C)**| • Participating Students (`SH-02`)<br>• Instructors (`SH-01`)<br>• Institution & QA Leads (`SH-03`, `SH-04`) | End users consuming reliable, duplicate-free classroom assessments and live metrics. |

### 3.3 Detailed Process Flow Diagram

```mermaid
flowchart TD
    Start(["Instructor Authenticates / Profile Verified"]) --> InputQuiz["Enter Quiz Title, Description & Mode\n(Assessment vs Learning)"]
    InputQuiz --> Tier2{"Tier 2: Canonical Pre-Add\nCollapse Spaces & Empty Check"}
    
    Tier2 -- "Fails (Empty)" --> Flash1["Flash Danger Alert\n(Title cannot be empty)"] --> InputQuiz
    Tier2 -- "Passes" --> Tier3{"Tier 3: Search-Before-Add\n(func.lower() Canonical Match?)"}
    
    Tier3 -- "Duplicate Exists" --> Flash2["Flash Danger Alert\n(HTTP 409 Conflict)"] --> InputQuiz
    Tier3 -- "Unique Title" --> Tier1["Tier 1: Insert Quiz scoped to creator_id\n(SQLAlchemy ORM + UNIQUE Constraint)"]
    
    Tier1 --> AddQ["Add Questions (MCQ / TF / Short Answer)"]
    AddQ --> ValQ{"Validate Options & Answer Key\n+ Unique Prompt per Quiz"}
    ValQ -- "Valid" --> SaveQ["Persist Question & Update Counts"]
    
    SaveQ --> LaunchSession["Click 'Launch Session'"]
    LaunchSession --> GenCode["Generate 6-Char Session PIN\n(Omits 0, O, 1, I; UNIQUE enforced)"]
    GenCode --> LiveSync["Monitor Live 4s Auto-Polling Analytics\n& End Session via Poka-Yoke Modal"]
```

---

## 4. Lifecycle 2: Student Classroom & Learning Participation (`class_test` & `learning`)

### 4.1 Process Boundaries
- **Start Trigger:** Student visits `/join` (zero login required), enters Name, Roll Number, and 6-character PIN, and confirms in the Roll No. Poka-Yoke modal.
- **Stop Trigger:** Student completes either summative **Class Test Mode** (`class_test`, batch submit; powerups blocked `403`) or interactive **Learning Mode** (`learning`, stepper + streaks + Spaced Second Chance) and receives their instant scorecard (`/session/{code}/results`).

### 4.2 SIPOC Matrix Table

| Element | Component | Detailed Specifications & Criteria |
| :--- | :--- | :--- |
| **Suppliers (S)** | • Participating Students (`SH-02`)<br>• Active Session Engine (`M03`)<br>• Institutional Enrollment Roster (`SH-04`) | Ephemeral candidates presenting Roll Number / Student ID and valid active session code. |
| **Inputs (I)** | • 6-Char Session PIN (`TQM101`)<br>• Student Name & Uppercased Roll No. (`student_identifier`)<br>• Assessment Answers (optional skips allowed) or Learning Mode Powerup Requests (`50:50`, `double_surge`, `second_chance`) | Normalized strings, validated participant IDs, single/batch answer payloads. |
| **Process (P)** | **Step 1:** Active Room Check (`status == 'active'`; evicts if ended `DEF-016`)<br>**Step 2:** Duplicate Join Block + Sticky SSR Form (`DEF-014`)<br>**Step 3:** Answer-Key Omitted Delivery & Deterministic Option Shuffling<br>**Step 4:** Mode-Specific Execution:<br>&nbsp;&nbsp;• *Assessment Mode:* Poka-Yoke Confirm Modal + Batch Auto-Grading (`GradingService`)<br>&nbsp;&nbsp;• *Learning Mode:* Real-time feedback, 3-streak distinct powerups (`MAX=3`, `DEF-019`), 3-Q cooldown Second Chance (`UPDATE` in place)<br>**Step 5:** Instant Scorecard & Instructor Leaderboard Sync | Sub-$100\text{ ms}$ grading response with strictly 1 `Submission` row per `(participant_id, question_id)`. |
| **Outputs (O)** | • Unique `Participant` record (with `game_state_json` in Learning Mode)<br>• Immutable `Submission` rows (`uq_participant_question`)<br>• Student Scorecard (Score, %, Peak Streak, Powerups Used, Review)<br>• Live Teacher Leaderboard & Question Accuracy Analytics | Deterministic, tamper-resistant evaluation metrics with 0 duplicate submissions. |
| **Customers (C)**| • Participating Student (`SH-02`)<br>• Instructor (`SH-01`)<br>• Institution & QA Governance (`SH-03`, `SH-04`) | Direct consumers of fast, fair, error-proof educational evaluation. |

---

## 5. Lifecycle 3: Multi-Tenant SaaS Onboarding & Proctored Real CBT (`v3.0`–`v3.1`)

### 5.1 Process Boundaries
- **Start Trigger:** Institution Admin / Solo Educator onboards via `/auth/register`, Super Admin completes KYB verification (`/super-admin`), and Exam Controller schedules a Real CBT window (`/controller/cbt`) with Q06 CSV candidate import and `paper_locked=True`.
- **Stop Trigger:** Verified CBT Candidates check in via Admit Code (`/cbt/checkin`), complete the 5-state runner under live browser proctoring (`/proctor`), and Exam Controller publishes official scorecards, CSV/PDF gradebooks, and Assessment Diagnostic Reports (`/controller/sessions/{id}/diagnostics`).

### 5.2 SIPOC Matrix Table

| Element | Component | Detailed Specifications & Criteria |
| :--- | :--- | :--- |
| **Suppliers (S)** | • Super Software Admin (`SH-07`)<br>• Institution Admin (`SH-08`)<br>• Exam Controller (`SH-09`)<br>• Proctor / Invigilator (`SH-10`)<br>• Billing Ops (`SH-12`) | KYB verification gate (`verified` + `allow_cbt_mode`), `PlanQuotaService` INR entitlement limits, and idempotent payment webhooks (`UNIQUE(audit_logs.idempotency_key)`). |
| **Inputs (I)** | • Institution signup / domain invite (`Institution`, `InstitutionInvite`)<br>• Candidate CSV roster (`roll_number`, `email`, `name`)<br>• `CBTExamConfig` UTC schedule + negative marking ratio (`-0.25x`)<br>• Browser telemetry beacons (`tab_blur`, `fullscreen_exit`, `copy_attempt`, heartbeat) | Canonical org dedupe (`409`), free email domain exclusion, CSV dry-run duplicate preview (`uq_cbt_session_user` / `uq_cbt_session_roll`), and rate-limited telemetry payloads. |
| **Process (P)** | **Step 1:** Tenant onboarding & KYB + INR plan activation<br>**Step 2:** CBT roster commit, Admit Code generation & auto `paper_locked=True` (`409` on paper edits)<br>**Step 3:** Candidate CBT Runner (`min(server_deadline_utc, scheduled_end_utc)` + `5s` grace, NTA 5-state palette, `cbt_responses` UPSERT)<br>**Step 4:** Live Proctor telemetry console (warnings, audited time extensions & force-submit + `AuditLog`)<br>**Step 5:** Controller review, Diagnostic Pareto analysis & Official Result Publish (`results_published=True`) | Pre-exam edit lock, authoritative server timer, single-`Participant` reconnect resume, concealed `/submitted` screen (`HTTP 403` pre-publish), and cross-tenant isolation. |
| **Outputs (O)** | • Verified Admit Cards (`/cbt/admit-card/{code}`)<br>• Zero-loss NTA CBT submissions (`uq_cbt_participant_question`)<br>• Timestamped `ProctorEvent` & `AuditLog` trails<br>• Official Negative-Marked Scorecards, CSV/PDF Gradebooks & Topic/Type Diagnostic Reports | Full end-to-end CBT dress rehearsal & diagnostics verified across `test_phase3`–`test_phase6`, `test_diagnostics`, and `TC-MAN-27`–`TC-MAN-36`. |
| **Customers (C)** | • CBT Candidates (`SH-11`)<br>• Exam Controllers (`SH-09`)<br>• Institution Leadership (`SH-08`)<br>• Quality & Platform Auditors (`SH-03`) | Zero duplicate CBT seats/responses (`Q06`), immutable moderation ledger, and cross-DB PostgreSQL/SQLite DDL parity (`0 NOCASE`). |

---

## 6. Critical-to-Quality (CTQ) Process Measures

| Process Step | Quality Characteristic | Target CTQ Metric | Verification Mechanism |
| :--- | :--- | :---: | :--- |
| **Instructor Tenant Isolation** | Cross-Account Privacy & Security | $0$ Cross-Tenant Leaks & $0$ bfcache Leaks | `Quiz.creator_id` scoping + `Cache-Control: no-store` (`test_pages.py`) |
| **Title & Prompt Canonicalization** | Case & Multi-Space Uniqueness | $0\%$ Duplicate Quizzes / Prompts | `" ".join(v.split())` + `func.lower()` functional indexes + HTTP `409` checks |
| **Session Code & Lifecycle** | Uniqueness & Termination Guard | $0\%$ Code Collisions / Late Submits | `ix_sessions_session_code` + `status == 'active'` gate (`DEF-016`) |
| **Student Enrollment** | Participant Uniqueness & Sticky UX | $0\%$ Duplicate Joins | `uq_session_participant` + sticky form preservation (`DEF-014`) |
| **Assessment Delivery** | Answer-Key Security & Shuffling | $0\%$ Answer Exposure | `correct_answer` stripped + `get_shuffled_options` |
| **Submission & Spaced Retry** | Single-Row Integrity & Powerup Cap | $1$ row / `(participant_id, question_id)`, $\le 3$ Powerups | `uq_participant_question` + in-place SQL `UPDATE` (`test_game_modes.py`) |
| **Automated Grading** | Normalization & Skip Tolerance | $100\%$ Grading Accuracy | `strip().casefold()` + multi-alias matching + blank `0` pt grading (`test_grading.py`) |
| **System Verification** | Full QA Suite Pass Rate | **188 / 188 Checks Passing ($100\%$)** | **152 automated tests** (`pytest tests/ -v`) + **36 manual cases** |
