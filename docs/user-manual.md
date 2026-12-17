# User Manual — Online Quiz Assessment System (**QuizzUp**)

**Project:** Online Quiz System (**QuizzUp**) — Quality-Engineered Multi-Tier Anti-Duplicate Architecture  
**Course:** BBAT104 — Fundamentals of Total Quality Management (TQM)  
**Candidate:** Saksham Singh Saloni (Roll No: AU-24-5271)  
**Benchmark:** Wayground (formerly Quizizz) — Functional Quality & Robustness Baseline  
**Academic Session:** 2026–27  
**Document Version:** 3.1 (Synchronized with Multi-Tenant SaaS, Real CBT, Multi-Alias Short Answer & Assessment Diagnostics)  
**Date:** 2026-12-16  

---

## Table of Contents
1. [System Overview](#1-system-overview)
2. [Instructor Guide](#2-instructor-guide)
3. [Student & Real CBT Candidate Guide](#3-student--real-cbt-candidate-guide)
4. [Multi-Tenant SaaS, Exam Controller & Proctor Guide](#4-multi-tenant-saas-exam-controller--proctor-guide)
5. [Quality Goal Q06: Anti-Duplicate Defense Operations](#5-quality-goal-q06-anti-duplicate-defense-operations)
6. [Troubleshooting & Frequently Asked Questions (FAQ)](#6-troubleshooting--frequently-asked-questions-faq)
7. [Administrator & Operations Setup Guide](#7-administrator--operations-setup-guide)

---

## 1. System Overview

### 1.1 Purpose & Scope
The **Online Quiz Assessment System (QuizzUp)** is a production-grade assessment web platform engineered to deliver live formative and summative evaluations with deterministic auto-grading and zero duplicate database records.

Anchored by **Quality Goal Q06: Reduce Duplicate Entries** (BBAT104 Baseline No. 9), the platform deploys a four-tier defensive architecture covering database constraints, schema sanitization, service-level Search-Before-Add guards, and client-side Poka-Yoke dialogs.

### 1.2 Target Audiences
- **Instructors / Teachers & Org Admins:** Register an institution, Solo workspace, or staff invite; manage isolated quiz libraries, author MCQ / True-False / multi-alias Short Answer questions with optional topic tags, configure **Learning Mode**, **Class Test**, or scheduled **Real CBT**, launch 6-character PIN sessions, track real-time auto-updating leaderboards, inspect Student/Topic/Question-Type Assessment Diagnostic Reports with CSV/PDF exports, and manage org members/quotas.
- **Students & CBT Candidates:** Join classroom rooms in seconds via PIN and Roll Number (`learning` / `class_test` with Roll No. confirm modal) without needing an account, or check in to scheduled high-stakes Real CBT exams with an issued Admit Code (`/cbt/checkin`, NTA 5-state palette, UTC server timer, and official delayed scorecard).
- **Exam Controllers, Proctors & Super Admins:** Import candidate CSV rosters with Q06 dry-run preview, schedule and paper-lock Real CBT windows, monitor live browser proctoring telemetry (`warn`, `extend time`, `force submit`), publish official scorecards/gradebooks, verify institutional KYB (`/super-admin`), manage all `13` Alembic migrations, and run all **152 automated + 36 manual QA checks**.

### 1.3 System Architecture & Technology Stack
The platform runs as a unified FastAPI + Jinja2 SSR web server backed by SQLAlchemy 2.0 ORM (PostgreSQL in production or SQLite WAL in local dev/test):

```
+--------------------------------------------------------------------------+
|                        Client Web Browsers (QuizzUp UI)                  |
|    (Desktop, Tablet, Mobile — Deep Purple CSS3 / CSP Level 3 Vanilla JS) |
+------------------------------------+-------------------------------------+
                                     |  HTTP / REST / AJAX Requests
                                     v
+--------------------------------------------------------------------------+
|                     FastAPI Application & Middleware                     |
|   - Tamper-Proof Signed HTTP-Only Cookies (itsdangerous)                 |
|   - Cache-Control Middleware (no-store HTML anti-bfcache; static reval)  |
|   - SSR Routes (auth, teacher, student, controller, proctor, admin)       |
|   - REST APIs (/api/auth, /quizzes, /questions, /sessions, /cbt, /health)|
+------------------------------------+-------------------------------------+
                                     |
                                     v
+--------------------------------------------------------------------------+
|                   Domain Service Layer (backend/services/)               |
|   - AuthService, QuizService, QuestionService (Topic & Multi-Alias)      |
|   - SessionService, CBTService, DiagnosticService (<50%/50-74%/>=75%)    |
|   - GradingService, GameService, InstitutionService, PlanQuota, SuperAdmin|
+------------------------------------+-------------------------------------+
                                     |
                                     v
+--------------------------------------------------------------------------+
|                  Persistence & Relational ORM Layer                      |
|   - SQLAlchemy 2.0 Models (16 Entities: Users, Institutions,             |
|     Memberships, Invites, Plans, Subscriptions, AuditLogs, Quizzes,      |
|     Questions, Sessions, Participants, Submissions, CBT Configs/Regs/    |
|     Responses & Proctor Events)                                          |
|   - Dialect-safe func.lower() UNIQUE Indices, Composite Keys & CASCADE FKs   |
+--------------------------------------------------------------------------+
```

### 1.4 Hardware & Browser Requirements

| Component | Minimum Specification | Recommended Specification |
| :--- | :--- | :--- |
| **Operating System** | Windows 10/11, macOS 12+, Ubuntu 20.04+ | Windows 11 64-bit or Ubuntu 22.04 LTS |
| **Python Runtime** | Python 3.10+ | Python 3.11 or 3.13 |
| **RAM / Storage** | 2 GB RAM / 200 MB Disk | 4 GB+ RAM / 1 GB SSD |
| **Web Browsers** | Chrome 90+, Firefox 88+, Edge 90+, Safari 14+ | Latest Chrome or Microsoft Edge |
| **Network** | Local loopback (`127.0.0.1:8000`) or Campus LAN | Low-latency campus Wi-Fi / LAN |

---

## 2. Instructor Guide

### 2.1 Account Registration & Authentication
Instructors must register or log in to create quizzes and launch live sessions.

![Landing Page](../screenshots/01-landing-page.png)

1. Navigate to `http://127.0.0.1:8000/`.
2. Click **Register** (`/auth/register`) or **Teacher Login** (`/auth/login`).
3. On `/auth/register`, enter **Full Name**, **Institutional Email**, and **Password** ($\ge 6$ characters), then click **Create Account**.
4. New instructors land on `/dashboard?registered=true` with a first-time greeting (`Welcome, [Name]`) and clean zero states (`0` quizzes, `0` active sessions); returning instructors see `Welcome back, [Name]` (`DEF-010`, `DEF-011`).

![Instructor Login](../screenshots/02-instructor-login.png)

> [!NOTE]
> Duplicate email signups are intercepted with an alert banner (`ix_users_email` UNIQUE + Search-Before-Add). Logging out via **Logout** clears the session cookie and forces dynamic pages to bypass browser Back-button cache (`Cache-Control: no-store`, `DEF-020`).

### 2.2 Instructor Dashboard Navigation
The **Instructor Dashboard** (`/dashboard`) provides a tenant-isolated command center showing only quizzes and sessions created by your account (`Quiz.creator_id`):

![Instructor Dashboard](../screenshots/03-dashboard.png)

- **KPI Summary Cards:** Total Quizzes, Active Sessions, Total Participants, and Total Submissions (computed identically to `/profile` via `SessionService.get_instructor_stats()` SSOT).
- **Live & Recent Assessment Sessions:** Active/ended room codes, mode badges (`🎓 Learning` / `📋 Assessment`), enrolled counts, and **Analytics & Leaderboard** links.
- **Quiz Library Preview:** Quick links to edit questions or launch sessions directly.

### 2.3 Quiz Creation & Mode Selection
![Quiz Library](../screenshots/04-quiz-library.png)

1. Open **Quizzes** (`/quizzes`).
2. Fill in **Quiz Title** and optional **Description**.
3. Choose a **Quiz Mode**:
   - **📋 Class / Unit Test (`class_test`, frictionless summative):** Account-free 6-char PIN join with Roll No. confirmation modal, deterministically shuffled options, single batch submission (skipping optional items allowed), zero retries, and zero powerups (`HTTP 403`). *(Legacy `"assessment"` values normalize automatically to `"class_test"`.)*
   - **🎓 Learning Mode (`learning`, formative & gamified):** Interactive single-question stepper with instant feedback, auto-advance, streak fire badge (`🔥 Streak: X / 3`), capped distinct powerup unlocks, and Spaced Retrieval Second Chance recovery.
   - **🏛️ Real CBT Assessment (`cbt`, KYB & plan-entitled):** Available on `Institutional Pro` / `Enterprise` plans (`allow_cbt_mode=True`). Scheduled by an Exam Controller (`/controller/cbt`) with UTC exam windows, `paper_locked` edit protection, Q06 CSV roster dry-run import, Admit Cards (`ADM-...`), NTA 5-state runner, live browser-telemetry proctoring, and delayed Official Publish.
4. Click **+ Add Quiz**.

> [!IMPORTANT]
> **Canonical Q06 Duplicate Guard (`DEF-013` / PG Parity):** Quiz titles collapse internal multiple spaces into single spaces (`" ".join(v.split())`) and enforce tenant-scoped uniqueness case-insensitively (`uq_institution_quiz_title_ci` / `uq_unscoped_quiz_title_ci` via `func.lower()`). Titles differing only in casing or spacing within the same workspace are rejected immediately.

### 2.4 Question Authoring (MCQ, True/False, Short Answer)
Click **Questions** or **Edit Questions** to open `/quizzes/{id}/questions`:

![Question Editor](../screenshots/05-question-editor.png)

- **Multiple Choice (MCQ):** Provide 2–4+ options (supports 2–6 options at API level) and mark the correct option radio button.
- **True / False:** Select `True` or `False`.
- **Short Answer (Multi-Alias Support):** Enter the **Expected Answer (Primary)** (e.g. `Ishikawa`) and optionally add up to **10 Alternate Accepted Answers** using `+ Add Variant` chips (e.g. `Fishbone`, `Fishbone Diagram`, `Cause and Effect`, or comma/pipe-separated); grading normalizes case and internal spaces uniformly across all accepted variants.
- **Topic / Concept Tag (Optional):** Assign a topic or concept (e.g. `FMEA`, `House of Quality (QFD)`, `Pareto & Root Cause`) with autocomplete from existing topics on the quiz; blank tags automatically group under `General` inside Assessment Diagnostic Reports.
- **Point Value:** Integer weight from `1` to `100` (default `1`).
- Duplicate question prompts within the same quiz are rejected automatically (`uq_quiz_question_text_ci`), and **Delete** actions are guarded by a **Poka-Yoke confirmation modal**.

### 2.5 Launching a Live Assessment Session
1. From `/dashboard`, `/quizzes`, or `/quizzes/{id}/questions`, click **Launch Session**.
2. The server generates an unambiguous 6-character code (omitting visually confusing `0, O, 1, I`) and opens `/sessions/{session_id}/results`.
3. Share the 6-character code and `/join` URL with students (clicking the hero session code copies it directly).

![Session Launch](../screenshots/06-session-launch.png)

### 2.6 Live Monitoring, Leaderboard & Item Accuracy
Instructors inspect live sessions at **`/sessions/{session_id}/results`** (accessible via **Analytics & Leaderboard** on the Dashboard):

![Session Leaderboard](../screenshots/11-leaderboard.png)

- **Automated Live Background Sync (`DEF-015`):** While `status == 'active'`, the analytics view polls `/api/sessions/{session_id}/results` (and refreshes the inline Pareto Diagnostic Snapshot card) every **4 seconds** (automatically pausing when the browser tab is hidden) so new participant joins and score submissions update live without manual `F5` refreshes.
- **Session Statistics:** Total Participants, Completed Tests, Average Score, and Highest Score.
- **Participant Leaderboard:** Ranked scores with percentage badges and, for Learning Mode sessions, conditional columns for **Peak Streak (🔥)**, **Powerups Used**, and **Retries**.
- **Item-Wise Accuracy Analytics:** Per-question response ratios and color-coded accuracy progress bars highlighting topics needing classroom review.
- **Assessment Diagnostic Report (`/sessions/{id}/diagnostics` & `/controller/sessions/{id}/diagnostics`):**
  ![Assessment Diagnostic Report](../screenshots/19-diagnostic-report.png)
  - Categorizes mastery into **Struggling (`< 50%`)**, **Developing (`50–74%`)**, and **Proficient (`>= 75%`)** bands across both **Classroom / Learning** and **Real CBT** sessions.
  - **Trouble by Question Type & Topic (Pareto Worst-First):** Displays how many evaluated students struggled (`< 50%`) per format (`MCQ`, `True / False`, `Short Answer`) and per `topic` tag (`General` fallback). Click any red struggle count badge to cross-filter the Student Matrix below.
  - **Student Trouble Matrix:** Aligned columns separating **Weak Question Types (`<50%`)** and **Weak Topics (`<50%`)** per student, with live filter pills (`All`, `Struggling Overall`, `Any Trouble Area`), live student/ID search, and one-click **Export Diagnostic CSV** / **Export Diagnostic PDF** (formatted with atomic non-splitting student blocks).

### 2.7 Terminating an Active Session
1. Click **End Live Session** on `/sessions/{session_id}/results` (or **End** on `/dashboard`).
2. Confirm in the Poka-Yoke modal.
3. Session transitions to `ended`; active students attempting to refresh `/take` or submit late are evicted immediately to `/join?ended={code}` with a warning notice (`DEF-016`).

### 2.8 Profile & Credential Management
Click your badge `👤 [Your Name]` in the navigation bar to open `/profile`:
- **Teaching Activity & Impact (2×2 Grid):** Matches your Dashboard metrics identically.
- **✏️ Update Profile & Security Accordion:** Toggle to reveal AJAX forms for updating Display Name (`1–100` chars, updates header & navbar pill live without reload) and changing your password (requires current `bcrypt`-verified password and matching $\ge 6$-char confirmation).

---

## 3. Student & Real CBT Candidate Guide

### 3.1 Joining a Live Assessment (PIN Entry)
Students require zero accounts or installations.

![Student Join Portal](../screenshots/07-student-join.png)

1. Open `http://127.0.0.1:8000/join`.
2. Enter **Session Code**, **Your Full Name**, and **Student ID / Roll Number** (automatically uppercased), then click **Enter Assessment Room →**.
3. **Sticky Error Recovery (`DEF-014`):** If you accidentally enter a Roll Number already used in that session, the system rejects the collision while retaining your Name and Code and automatically placing focus on the Roll Number field for fast correction.

### 3.2 Taking the Assessment
The room at `/session/{code}/take?participant_id={id}` adapts to the quiz's configured mode:

#### 📋 Assessment Mode (Summative Proctored Exam)
![Take Assessment](../screenshots/08-take-quiz.png)
- Options are deterministically shuffled per `(participant_id, question_id)` to deter neighboring screen copying while remaining consistent on page refresh.
- Skipping uncertain questions is supported without client-side `required` blockers (`DEF-017`); unattempted items receive `0` points (`"No answer provided."`).

#### 🎓 Learning Mode (Interactive Stepper, Streaks & Powerups)
- **Step-by-Step Runner:** Answer one question at a time with instant visual correctness banners (`✓ Correct! Well done` / `✕ Incorrect`) and Web Audio tones (with `🔊 Sound ON` / `🔇 Sound OFF` mute toggle saved in `localStorage`).
- **Streak Counter & Distinct Powerups:** Reaching **3 consecutive correct answers** grants an unearned powerup (drawing without replacement so all 3 powerups unlock across consecutive 3-streaks up to `MAX_POWERUPS = 3`, per `DEF-019`):
  - **🎯 50:50:** Strikes through and disables 2 incorrect options on an MCQ.
  - **⚡ Double Surge:** Doubles points earned on the active question.
  - **🛡️ Second Chance:** Lets you retry a previously missed question after a **3-question spacing cooldown** (`gap >= 3`). Options reshuffle (`attempt=2`) and a correct redemption executes an in-place SQL `UPDATE` on your existing `Submission` row—keeping Q06 single-submission integrity intact.
- **Final Redemption Round:** If you finish all questions holding an unused Second Chance and unredeemed missed questions, a prompt offers a final redemption turn before opening your scorecard.

### 3.3 Submitting Answers (Poka-Yoke Confirmation)
In Assessment Mode, clicking **Submit Quiz Answers →** opens a Poka-Yoke confirmation modal before transmission, and client JS locks the button (`Processing...`) to block double-clicks.

![Poka-Yoke Confirmation Modal](../screenshots/09-poka-yoke-modal.png)

### 3.4 Reviewing Scorecards & Performance Breakdown
Upon finishing, `/session/{code}/results?participant_id={id}` displays Total Score, Max Score, Accuracy Percentage, (for Learning Mode) Peak Streak and Powerups Used, and an itemized breakdown showing your response alongside the canonical correct answer.

![Student Scorecard](../screenshots/10-scorecard.png)

### 3.5 Taking a Scheduled Real CBT Exam (Candidate Guide)
![CBT 5-State Runner](../screenshots/16-cbt-5state-runner.png)

1. **Check-In & Admit Card Verification (`/cbt/checkin`):** Unlike zero-login classroom PINs (`/join`), high-stakes Real CBT exams require a verified roster entry or approved self-registration (`/cbt/{code}/register`). Enter **Session Code**, **Admit Code** (`ADM-...`), and **Roll Number** to view your verified exam briefing and launch `/cbt/{code}/take`.
2. **Authoritative Server UTC Countdown & NTA 5-State Palette:** Answers autosave asynchronously (`PUT /api/cbt/sessions/{code}/response`) across all 5 states (`Not Visited`, `Not Answered`, `Answered`, `Marked for Review`, and `Answered & Marked for Review`—counted toward your score). Clicking **Save & Next** on the final item wraps cleanly to Question 1 (`DEF-025`).
3. **Reconnect Resume & Official Result Concealment:** Reloading or switching tabs resumes seamlessly from your remaining server UTC time without creating duplicate participant rows. Submitting lands on `/cbt/{code}/submitted` with results intentionally concealed (`HTTP 403` on `/result`) until the Exam Controller publishes official scorecards:
   ![CBT Published Official Scorecard](../screenshots/18-cbt-published-scorecard.png)

---

## 4. Multi-Tenant SaaS, Exam Controller & Proctor Guide

### 4.1 Multi-Path Registration & Workspace Switcher (`/auth/register`)
![Onboarding Tabs](../screenshots/13-onboarding-tabs.png)

- **Three Onboarding Paths:** Users register as a **Solo Educator** (1-seat `inst_type="solo"` workspace), **Register an Institution** (atomic org + trial subscription + `Institution Admin`), or **Join Existing Institution** (Join Code or tokenized invite `/auth/accept-invite`).
- **Workspace Switcher:** Members belonging to two or more tenants switch active contexts cleanly from the top navbar **Workspace Switcher** (re-issuing the signed cookie with the active `institution_id`).

### 4.2 Institution Members & INR Billing (`/institution/members`, `/institution/billing`)
- **Member Roster & Live Sync (`DEF-024`):** `Institution Admin` users send/resend token-rotating invites, approve pending join requests (with live 4-second navbar pending badge sync), remove members cleanly, and rotate join codes.
- **India-First INR Plan Quotas:** View live seat, quiz, and candidate quota meters across tiers (`free_trial` ₹0 to `enterprise` ₹19,999). Non-CBT tiers hide CBT/Proctor tabs cleanly and return `HTTP 402` if accessed directly (`DEF-021`, `DEF-022`).

### 4.3 Exam Controller CBT Console & Diagnostics (`/controller/cbt`)
![Controller CBT Roster](../screenshots/15-cbt-controller-roster.png)

- Schedule `cbt` time windows (`scheduled_start_utc`..`scheduled_end_utc`), duration, and negative marking ratio (`-0.25x`), automatically setting `paper_locked=True` to block mid-exam edits (`HTTP 409`).
- Bulk-import candidate CSV rosters with Q06 dry-run duplicate preview (`roll_number`/`email`) and issue Admit Cards (`/cbt/admit-card/{code}`).
- Review live provisional scores (`4s` monitor), inspect **Diagnostic Reports** (`/controller/sessions/{id}/diagnostics`), confirm **Publish Official Results**, and export official CSV/PDF gradebooks.

### 4.4 Live Proctor Telemetry & Moderation (`/proctor`, `/proctor/sessions/{id}`)
![Live Proctor Console](../screenshots/17-proctor-telemetry.png)

- Proctors monitor real-time connection status (`ONLINE`, `STALE`, `OFFLINE`, `SUBMITTED`, `NOT_STARTED`), `tab_blur`, `fullscreen_exit`, and `copy_attempt` flags with form-focus polling guards (`DEF-025`).
- Execute Poka-Yoke confirmed **`Warn`**, audited **`Extend Time` (+min)**, and **`Force Submit` / `DQ`** interventions permanently recorded in `AuditLog`.

### 4.5 Platform Super Admin KYB Control Plane (`/super-admin`)
![Super Admin Console](../screenshots/14-super-admin-console.png)

- Out-of-band `super_admin` operators (created exclusively via CLI `python -m backend.manage_admin`) approve Institutional **KYB verification** (the second required key unlocking Real CBT), toggle tenant suspension, override plans, and audit governance/billing events.

---

## 5. Quality Goal Q06: Anti-Duplicate Defense Operations

### 5.1 The 4-Tier Defensive Hierarchy

```
+--------------------------------------------------------------------------+
|  Tier 4: Client-Side Poka-Yoke & UX Safeguards                           |
|  - Confirmation modals on deletes, session close & quiz submission       |
|  - Double-submit button disabling & sticky duplicate-join recovery       |
+------------------------------------+-------------------------------------+
                                     v
+--------------------------------------------------------------------------+
|  Tier 2: Pre-Add Input Boundary Sanitization (Pydantic v2)               |
|  - Multi-whitespace collapsing (" ".join(v.split())) & blank rejection   |
|  - Option count bounds (2-6) & MCQ answer-key inclusion enforcement      |
+------------------------------------+-------------------------------------+
                                     v
+--------------------------------------------------------------------------+
|  Tier 3: Service-Layer Search-Before-Add (SBA) Guards                    |
|  - Canonical pre-queries checking email, quiz title, prompt & roll no.   |
|  - HTTP 409 Conflict early exits + active session status enforcement     |
+------------------------------------+-------------------------------------+
                                     v
+--------------------------------------------------------------------------+
|  Tier 1: Relational Storage Constraints (PostgreSQL / SQLite ORM)        |
|  - UNIQUE users(email), sessions(session_code), tenant lower(quizzes.title) |
|  - Composite uq_quiz_question_text_ci(quiz_id, lower(question_text))        |
|  - Composite uq_session_participant(session_id, student_identifier)      |
|  - Composite uq_participant_question(participant_id, question_id)        |
+--------------------------------------------------------------------------+
```

### 5.2 Duplicate Enrollment Handling (Roll Number Collision)
If `STU-1001` already joined session `TQM101`, a second attempt (`stu-1001` or `STU-1001`) is uppercased, detected by `SessionService.join_session`, blocked by `uq_session_participant`, and rejected with HTTP `409` (API) or a sticky danger alert on `/join`.

### 5.3 Duplicate Answer Submission Interception & Back-Button Shield
![Duplicate Rejection Alert](../screenshots/12-duplicate-rejection.png)

- **Double-Click:** Disabled immediately by `app.js` double-submit prevention.
- **Browser Back-Button Re-Submission:** Server checks `submissions` for existing rows belonging to `participant_id`; if found, `/take` redirects straight to `/session/{code}/results` and `/submit` returns `HTTP 409 Conflict`.

### 5.4 Case-Insensitive Normalization
`GradingService.evaluate_answer` trims surrounding whitespace and normalizes casing via `strip().casefold()`, so `"Japan"`, `"  japan  "`, and `"JAPAN"` are evaluated identically with zero false negatives.

---

## 6. Troubleshooting & Frequently Asked Questions (FAQ)

### 6.1 Instructor Troubleshooting
| Symptom | Probable Cause | Corrective Action |
| :--- | :--- | :--- |
| **"A quiz with title '...' already exists."** | Existing quiz matches in the current tenant after collapsing spaces and ignoring case (`func.lower()`). | Choose a distinct quiz title (e.g. append Section or Term). |
| **HTTP 403 when opening a quiz or deleting.** | Quiz belongs to a different instructor account (`Quiz.creator_id`). | Ensure you are logged into the account that authored the quiz. |
| **Students cannot join or get redirected to `/join?ended=...`.** | Session code mistyped or instructor already ended the session. | Check `/dashboard` to verify session status is `active` and share exact 6-char code. |

### 6.2 Student Troubleshooting
| Symptom | Probable Cause | Corrective Action |
| :--- | :--- | :--- |
| **"Student ID '...' has already joined session."** | Your Roll Number is already registered in this room. | Check for typos in your Roll Number (the form keeps your Name filled in) or ask your instructor. |
| **Second Chance button is disabled in Learning Mode.** | Fewer than 3 questions have passed since you missed a question (`gap < 3`). | Keep answering questions; it unlocks at `gap >= 3` or during the Final Redemption Round at the end. |
| **Skipped questions show `0 pt`.** | Unattempted items in Assessment Mode are cleanly graded as `"No answer provided."`. | Expected behavior—you are never blocked from submitting due to blank items. |

---

## 7. Administrator & Operations Setup Guide

### 7.1 System Prerequisites & Environment Setup
```powershell
cd "d:\AU\Notes\Semester 5\TQM\Project\BBAT104_TQM_[AU-24-5271]"
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### 7.2 Database Initialization & Alembic Migrations
```powershell
# Apply all 13 schema migrations (`f4a9c2e81b15` head across 16 ORM tables)
alembic upgrade head
```

### 7.3 Database Seeding
```powershell
python -m backend.seed
```
- **Default Seeded Teacher:** `teacher@university.edu` / `password123` (`Prof. Alex Smith`)
- **Sample Quiz & Active Room Code:** `"TQM Quality Fundamentals Midterm"`, session PIN **`TQM101`**

### 7.4 Launching the Web Server & Health Probes
```powershell
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --reload
```
- **QuizzUp Portal:** `http://127.0.0.1:8000/`
- **Health Probes:** `http://127.0.0.1:8000/health` & `/api/health`
- **Swagger / ReDoc:** `http://127.0.0.1:8000/docs` & `/redoc`

### 7.5 Running Automated Tests
```powershell
pytest tests/ --junitxml=test-results/automated-results.xml -v
```
- **Current Verified Baseline (`QuizzUp v3.1`):** **152 Automated Tests Passed (`100%`)** + **36 Manual Test Cases Verified (`100%`)** = **188 Total Checks Passing**. Use `python -m backend.seed --demo-v3` to pre-seed `TQM101`, `LRN101`, `CBT101`, `Apex Engineering University`, and `superadmin@quizzup.io` alongside the baseline dataset.
