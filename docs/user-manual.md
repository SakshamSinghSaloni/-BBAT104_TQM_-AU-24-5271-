# User Manual — Online Quiz Assessment System

**Project:** Online Quiz System — Quality-Engineered Multi-Tier Anti-Duplicate Architecture  
**Course:** BBAT104 — Fundamentals of Total Quality Management (TQM)  
**Candidate:** Saksham Singh Saloni (Roll No: AU-24-5271)  
**Benchmark:** Wayground (formerly Quizizz) — Quality & Robustness Baseline  
**Academic Session:** 2026–27  
**Document Version:** 1.0 (Production Release)  
**Date:** 2026-11-27  

---

## Table of Contents
1. [System Overview](#1-system-overview)
   - 1.1 [Purpose & Scope](#11-purpose--scope)
   - 1.2 [Target Audiences](#12-target-audiences)
   - 1.3 [System Architecture & Technology Stack](#13-system-architecture--technology-stack)
   - 1.4 [Hardware & Browser Requirements](#14-hardware--browser-requirements)
2. [Instructor Guide](#2-instructor-guide)
   - 2.1 [Account Registration & Authentication](#21-account-registration--authentication)
   - 2.2 [Instructor Dashboard Navigation](#22-instructor-dashboard-navigation)
   - 2.3 [Quiz Creation & Title Conflict Prevention](#23-quiz-creation--title-conflict-prevention)
   - 2.4 [Question Authoring (MCQ, True/False, Short Answer)](#24-question-authoring-mcq-truefalse-short-answer)
   - 2.5 [Launching a Live Assessment Session](#25-launching-a-live-assessment-session)
   - 2.6 [Real-Time Monitoring, Leaderboard & Item Accuracy](#26-real-time-monitoring-leaderboard--item-accuracy)
   - 2.7 [Terminating an Active Session](#27-terminating-an-active-session)
   - 2.8 [Profile & Credential Management](#28-profile--credential-management)
3. [Student Guide](#3-student-guide)
   - 3.1 [Joining a Live Assessment (PIN Entry)](#31-joining-a-live-assessment-pin-entry)
   - 3.2 [Taking the Assessment](#32-taking-the-assessment)
   - 3.3 [Submitting Answers (Poka-Yoke Modal Confirmation)](#33-submitting-answers-poka-yoke-modal-confirmation)
   - 3.4 [Reviewing Scorecards & Performance Analytics](#34-reviewing-scorecards--performance-analytics)
4. [Quality Goal Q06: Anti-Duplicate Defense Operations](#4-quality-goal-q06-anti-duplicate-defense-operations)
   - 4.1 [The 4-Tier Defensive Hierarchy](#41-the-4-tier-defensive-hierarchy)
   - 4.2 [Duplicate Enrollment Handling (Roll Number Collision)](#42-duplicate-enrollment-handling-roll-number-collision)
   - 4.3 [Duplicate Answer Submission Interception (HTTP 409 & Back-Button Shield)](#43-duplicate-answer-submission-interception-http-409--back-button-shield)
   - 4.4 [Case-Insensitive Normalization & Evaluation Consistency](#44-case-insensitive-normalization--evaluation-consistency)
5. [Troubleshooting & Frequently Asked Questions (FAQ)](#5-troubleshooting--frequently-asked-questions-faq)
   - 5.1 [Instructor Troubleshooting](#51-instructor-troubleshooting)
   - 5.2 [Student Troubleshooting](#52-student-troubleshooting)
   - 5.3 [Error Response & Alert Catalog](#53-error-response--alert-catalog)
6. [Administrator & Evaluator Setup Guide](#6-administrator--evaluator-setup-guide)
   - 6.1 [System Prerequisites & Environment Setup](#61-system-prerequisites--environment-setup)
   - 6.2 [Database Initialization & Alembic Migrations](#62-database-initialization--alembic-migrations)
   - 6.3 [Database Seeding](#63-database-seeding)
   - 6.4 [Launching the Web Application Server](#64-launching-the-web-application-server)
   - 6.5 [Executing Automated Tests & Verification Harness](#65-executing-automated-tests--verification-harness)

---

## 1. System Overview

### 1.1 Purpose & Scope
The **Online Quiz Assessment System** is an enterprise-grade academic platform built to administer interactive quizzes, deliver automated real-time grading, and maintain absolute relational integrity. 

Operating under **Baseline No. 9** of course **BBAT104 (Fundamentals of Total Quality Management)**, the system is architected around **Quality Goal Q06: Reduce Duplicate Entries**. It deploys a rigorous 4-tier defense architecture preventing record duplication at the storage, validation, business service, and user interface tiers.

### 1.2 Target Audiences
- **Instructors / Teachers:** Authorized educators who create quizzes, author questions across multiple cognitive formats (MCQ, True/False, Short Answer), launch live assessment sessions with unique 6-character PINs, monitor student submissions in real time, and analyze question-level accuracy.
- **Students / Participants:** Learners who enter session codes, authenticate with unique student roll numbers, complete assessments on desktop or mobile devices, and receive immediate objective scorecards upon submission.
- **System Administrators / Evaluators:** Technical personnel and academic auditors responsible for database migrations, automated quality verification suites, and compliance auditing.

### 1.3 System Architecture & Technology Stack
The platform employs a decoupled, monolithic server-rendered architecture (FastAPI + Jinja2 + SQLAlchemy 2.0 ORM + SQLite):

```
+--------------------------------------------------------------------------+
|                        Client Web Browsers                               |
|          (Desktop, Laptop, Tablet, Mobile — HTML5 / CSS3 / Vanilla JS)   |
+------------------------------------+-------------------------------------+
                                     |  HTTP / REST Requests
                                     v
+--------------------------------------------------------------------------+
|                     FastAPI Application Gateway Layer                    |
|   - Middleware (CORS, Tamper-Proof Signed Session Cookies, Cache-Control)|
|   - SSR Route Controllers (frontend/routes/)                              |
|   - REST API Endpoints (/api/auth, /api/quizzes, /api/sessions)          |
+------------------------------------+-------------------------------------+
                                     |
                                     v
+--------------------------------------------------------------------------+
|                   Business Logic & Service Layer                         |
|   - AuthService (Registration, Bcrypt Password Verification)             |
|   - QuizService (Duplicate Title Detection, Question Composition)        |
|   - SessionService (Code Generation, Join Verification, Auto-Grading)    |
+------------------------------------+-------------------------------------+
                                     |
                                     v
+--------------------------------------------------------------------------+
|                  Persistence & Relational ORM Layer                      |
|   - SQLAlchemy 2.0 Declarative Models (User, Quiz, Question, Session...) |
|   - Repositories (UserRepository, QuizRepository, ParticipantRepository) |
|   - SQLite Database with Foreign Key Cascades & UNIQUE Constraints       |
+--------------------------------------------------------------------------+
```

### 1.4 Hardware & Browser Requirements

| Component | Minimum Specification | Recommended Specification |
| :--- | :--- | :--- |
| **Operating System** | Windows 10/11, macOS 12+, Ubuntu 20.04+ | Windows 11 64-bit or Ubuntu 22.04 LTS |
| **Python Runtime** | Python 3.10+ | Python 3.11 or 3.13 |
| **RAM** | 2 GB Available | 4 GB+ |
| **Disk Storage** | 200 MB for Application & SQLite DB | 1 GB SSD |
| **Web Browsers** | Google Chrome 90+, Mozilla Firefox 88+, Microsoft Edge 90+, Apple Safari 14+ | Latest Google Chrome or Microsoft Edge |
| **Network** | Local loopback (`127.0.0.1:8000`) or Campus LAN | $\ge 1\text{ Mbps}$ low-latency connection |

---

## 2. Instructor Guide

### 2.1 Account Registration & Authentication
Instructors must hold an authorized account to author assessments and launch live sessions.

![Landing Page](../screenshots/01-landing-page.png)

1. Navigate to the landing page at `http://127.0.0.1:8000/`.
2. Click **Teacher Login** or **Register** in the navigation header.
3. On the registration screen (`/auth/register`):
   - Enter your **Full Name** (e.g., `Prof. Alex Smith`).
   - Enter your **Institutional Email** (e.g., `teacher@university.edu`).
   - Enter a **Password** ($\ge 6$ characters).
4. Click **Create Account**. Upon successful validation, the system issues a tamper-proof signed session cookie and redirects directly to your Dashboard.

![Instructor Login](../screenshots/02-instructor-login.png)

> [!NOTE]
> The system enforces unique email registration. If an account already exists with that email address, the registration form intercepts the submission with a clear error banner: *"An account with this email address already exists."*

### 2.2 Instructor Dashboard Navigation
The **Instructor Dashboard** (`/dashboard`) serves as the central command console.

![Instructor Dashboard](../screenshots/03-dashboard.png)

The dashboard provides three primary views:
- **Active Assessment Sessions Monitor:** Displays live, open assessment rooms, active 6-character room codes, participant counts, and a direct link to the Live Leaderboard.
- **Quick Action Bar:** One-click shortcuts to **Create New Quiz**, view **Quiz Library**, or review your **Instructor Profile**.
- **Quiz Catalog Summary:** An inventory of authored quizzes showing total question counts, maximum achievable points, and recent activity timestamps.

### 2.3 Quiz Creation & Title Conflict Prevention

![Quiz Library](../screenshots/04-quiz-library.png)

1. From the navigation bar or dashboard, click **Quizzes** (`/quizzes`).
2. In the **Create New Quiz** card:
   - **Quiz Title:** Enter a descriptive, distinct title (e.g., `Fundamentals of TQM Baseline Assessment`).
   - **Description:** Enter optional instructions, syllabus alignment, or duration expectations.
   - **Assessment Mode:** Choose between two operational modes:
     - 📋 **Assessment Mode (Standard Summative):** Strictly proctored exam with randomized option orders per student, single batch submission, zero retries, and zero powerups.
     - 🎓 **Learning Mode (Formative & Gamified):** Interactive question stepper with instant grading feedback, streak tracking (🔥), powerup drops every 3 correct answers, and Spaced Retrieval Second Chance error recovery.
3. Click **+ Add Quiz**.

> [!IMPORTANT]
> **Q06 Tier 3 Defense in Action:** Quiz titles are case-insensitively verified. Attempting to create a quiz titled `fundamentals of tqm baseline assessment` when `Fundamentals of TQM Baseline Assessment` already exists will be intercepted by `QuizService` and rejected with an inline flash alert: *"A quiz with this title already exists. Please choose a distinct title."*

### 2.4 Question Authoring (MCQ, True/False, Short Answer)
After creating a quiz, click the **Edit Questions** button to access the Question Authoring Console (`/quizzes/{id}/questions`).

![Question Editor](../screenshots/05-question-editor.png)

The editor supports three cognitive evaluation question types:

```mermaid
flowchart TD
    QT{"Select Question Type"} -->|Multiple Choice| MCQ["Enter Prompt + 4 Options + Select Correct Option"]
    QT -->|True / False| TF["Enter Statement + Select True or False"]
    QT -->|Short Answer| SA["Enter Query + Input Exact Target Answer (Case-Insensitive)"]
```

#### Step-by-Step Question Entry:
1. **Question Prompt:** Enter the question statement (e.g., *"Which quality pioneer introduced the 14 Points for Management?"*).
2. **Question Type Selector:**
   - **Multiple Choice (MCQ):** Enter options A through D. Use the radio button selector to mark the designated correct answer.
   - **True / False:** Select whether the correct answer is `True` or `False`.
   - **Short Answer:** Enter the canonical target keyword (e.g., `W. Edwards Deming`). Evaluation during student grading is strictly case-insensitive.
3. **Point Value:** Specify point weight ($\ge 1$, default: 1).
4. Click **+ Add Question**.

> [!TIP]
> **Duplicate Question Shield (Q06 Tier 3):** If you accidentally attempt to add a question prompt identical to one already present in the current quiz, the pre-add check rejects the submission to prevent question bloat.

### 2.5 Launching a Live Assessment Session
Once your quiz has at least one question:

1. Return to the **Quiz Library** (`/quizzes`).
2. Locate your desired quiz and click **Launch Session**.
3. The platform generates an ephemeral, unique **6-character alphanumeric session PIN** (e.g., `J8K2M9`).
4. Instruct your students to navigate to `http://127.0.0.1:8000/join` and provide them with this session code.

![Session Launch](../screenshots/06-session-launch.png)

### 2.6 Real-Time Monitoring, Leaderboard & Item Accuracy
While the session is active, instructors can monitor student arrivals and scorecards in real time by clicking **View Leaderboard** (`/session/{code}/results`):

![Session Leaderboard](../screenshots/11-leaderboard.png)

- **Session Metric Header:** Displays the total enrolled participants, completed submissions, and the cohort average score.
- **Top Performer Podium:** Highlights the 1st, 2nd, and 3rd place student ranks with visual badges (🥇, 🥈, 🥉).
- **Comprehensive Score Table:** Lists every student's Name, Roll Number, Total Points Earned, Accuracy Percentage, and Submission Timestamp.
- **Item-Level Accuracy Breakdown:** Visualizes per-question cohort accuracy percentages, helping educators immediately pinpoint challenging concepts or curriculum gaps.

### 2.7 Terminating an Active Session
When the allocated examination time concludes:
1. In the Session Monitor, click **End Session**.
2. A **Poka-Yoke confirmation modal** will prompt: *"Are you sure you want to close this assessment session? Students will no longer be able to join or submit."*
3. Click **Confirm**. The session status transitions to `ended`. Prospective joins or late submissions are permanently blocked.

### 2.8 Profile & Credential Management
Access your profile by clicking your name badge `👤 Prof. Alex Smith` in the navigation bar (`/profile`):

- **Teaching Impact 2×2 Subgrid:** Displays your total quizzes authored, live active sessions, enrolled students, and total assessments graded.
- **Update Profile & Security Accordion:** Click the **✏️ Update Profile & Security** button to reveal the settings accordion:
  - **Edit Display Name:** Update your public educator name. Submissions utilize asynchronous AJAX (`fetch`), updating the header, avatar initial, and navbar badge without refreshing the page.
  - **Change Password:** Enter current password and verify new password ($\ge 6$ characters). Changes take effect immediately.

---

## 3. Student Guide

### 3.1 Joining a Live Assessment (PIN Entry)
Students require zero software installations to participate. Any standard web browser on a smartphone, tablet, laptop, or desktop is supported.

![Student Join Portal](../screenshots/07-student-join.png)

1. Open your browser and navigate to `http://127.0.0.1:8000/join`.
2. Complete the three required fields:
   - **Session Code:** The 6-character PIN announced by your instructor (e.g., `J8K2M9`).
   - **Full Name:** Your formal student name (e.g., `Alex Morgan`).
   - **Student ID / Roll Number:** Your university identification number (e.g., `STU-1001`).
3. Click **Join Assessment**.

> [!WARNING]
> **Q06 Tier 1 Duplicate Enrollment Block:** Each student roll number is strictly unique per assessment session. If a student attempts to join an active session using a roll number that has already registered, the server blocks entry with an HTTP 409 Conflict alert: *"A student with this roll number has already joined this session."*

### 3.2 Taking the Assessment
Upon successful room entry, you are redirected to the assessment workspace (`/session/{code}/take?participant_id={id}`), tailored to the instructor's configured mode:

#### 📋 Assessment Mode (Proctored Summative Exam):
![Take Assessment](../screenshots/08-take-quiz.png)
- **Session Header:** Displays the assessment title, participant identity, and total question count.
- **Randomized Option Shuffling:** Options are deterministically shuffled per participant and question to prevent adjacent copying while ensuring reproducible grading.
- **Batch Submission with Poka-Yoke Modal:** Answer all questions and submit simultaneously with a confirmation dialog preventing accidental double-submissions.

#### 🎓 Learning Mode (Interactive Gamified Stepper):
- **Interactive Question Runner:** Answers are checked question-by-question with immediate grading feedback banners.
- **Streak Flame Indicator (🔥):** Tracks consecutive correct answers (`Streak: X / 3`). An animated flame bump accompanies every correct response.
- **Powerup Drops:** Reaching 3 consecutive correct answers triggers an automated powerup award (up to a hard cap of 3 powerups per student):
  - **🎯 50:50:** Instantly strikes through and disables 2 incorrect distractors on the active question.
  - **⚡ Double Surge:** Activates 2× points on the current question with a golden pulsing badge.
  - **🛡️ Second Chance:** Unlocks error recovery for a previously missed question.
- **Spaced Retrieval Second Chance:**
  - *3-Question Cooldown:* To promote spaced cognitive retrieval, Second Chance cannot be used immediately after missing a question. It unlocks only when there is at least a 3-question gap (`current_index - missed_index >= 3`).
  - *Deterministic Option Reshuffling:* When activated, options are reshuffled fresh (`attempt=2`).
  - *Single-Submission Guarantee (Q06):* Correcting a retry updates the existing single `Submission` database row in place, resulting in strictly zero duplicate records.
- **Final Redemption Round:** If a student reaches the end of the quiz with an unused Second Chance powerup and unretried missed questions, an end-of-quiz redemption card allows them to redeem a missed question before finalizing scores.
- **Web Audio Synthesizer:** Synthesizes cheerful chimes for correct answers, low tones for incorrect responses, and celebratory arpeggios for powerup drops. An accessible toggle (`🔊 Sound ON` / `🔇 Sound OFF`) allows students to mute audio at any time.

### 3.3 Submitting Answers (Poka-Yoke Modal Confirmation)
When you have answered all questions:

1. Scroll to the bottom and click **Submit Quiz Answers**.
2. **Poka-Yoke Confirmation Dialog:** To prevent accidental submissions or slip errors, a modal overlay intercepts the click:
   > *"Are you sure you want to submit your assessment answers? Once confirmed, your responses cannot be altered."*
3. Click **Confirm Submission** to transmit your scorecard.

![Poka-Yoke Confirmation Modal](../screenshots/09-poka-yoke-modal.png)

### 3.4 Reviewing Scorecards & Performance Analytics
Upon submission, the automated evaluation engine computes your score in $<100\text{ ms}$ and redirects to your personal scorecard (`/session/{code}/results?participant_id={id}`):

![Student Scorecard](../screenshots/10-scorecard.png)

- **Scorecard Summary Banner:** Displays Total Score achieved, Maximum Possible Points, and overall Accuracy Percentage.
- **Itemized Question Review:**
  - Displays each question prompt.
  - Highlights your submitted answer.
  - Displays the canonical correct answer.
  - Indicates points awarded ($0$ or full weight) with colored status badges (Green for correct, Red for incorrect).

---

## 4. Quality Goal Q06: Anti-Duplicate Defense Operations

### 4.1 The 4-Tier Defensive Hierarchy
Quality Goal Q06 operates on a multi-tiered defense-in-depth model:

```
+--------------------------------------------------------------------------+
|  Tier 4: Client-Side UI Mistake-Proofing (Poka-Yoke)                     |
|  - Modal confirmation overlays on destructive actions                   |
|  - Immediate submit button disabling to prevent rapid double-clicks      |
+------------------------------------+-------------------------------------+
                                     |
                                     v
+--------------------------------------------------------------------------+
|  Tier 2: Pre-Add Input Boundary Validation                               |
|  - Whitespace trimming and empty string rejection                        |
|  - Pydantic schema validation rejecting malformed payloads (HTTP 422)    |
+------------------------------------+-------------------------------------+
                                     |
                                     v
+--------------------------------------------------------------------------+
|  Tier 3: Service-Layer Search-Before-Add (SBA) Checks                    |
|  - Case-insensitive pre-queries checking title / email / code existence  |
|  - Clean domain rejection returning HTTP 409 Conflict                    |
+------------------------------------+-------------------------------------+
                                     |
                                     v
+--------------------------------------------------------------------------+
|  Tier 1: Relational Database Storage Engine Constraints                  |
|  - SQLite UNIQUE(user_id, email)                                         |
|  - SQLite UNIQUE(session_id, roll_number)                                |
|  - SQLite UNIQUE(session_id, participant_id) on answers table            |
+--------------------------------------------------------------------------+
```

### 4.2 Duplicate Enrollment Handling (Roll Number Collision)
- **Scenario:** Student `STU-1001` joins a session. Another student attempts to join the same session typing `stu-1001` or `STU-1001`.
- **System Action:** Tier 3 executes a case-insensitive check against `participant.roll_number`. Tier 1 enforces `UNIQUE(session_id, roll_number)`.
- **User Feedback:** The prospective join is rejected with an HTTP 409 Conflict banner: *"A participant with roll number 'STU-1001' is already registered in this session."*

### 4.3 Duplicate Answer Submission Interception (HTTP 409 & Back-Button Shield)

![Duplicate Rejection Alert](../screenshots/12-duplicate-rejection.png)

- **Scenario A (Rapid Double Click):** A student double-clicks the submit button rapidly.
  - **Resolution:** Tier 4 JavaScript disables the submit button within 50ms, rendering `Processing...` and discarding the second click event.
- **Scenario B (Browser Back-Button Re-Submission):** A student submits, clicks the browser's Back button to return to `/take`, alters an answer, and clicks submit again.
  - **Resolution:** Tier 3 queries the `answers` table for existing responses by that `participant_id`. Finding existing records, it halts execution, rejects the payload with HTTP 409 Conflict, and redirects the student to their existing immutable scorecard.

### 4.4 Case-Insensitive Normalization & Evaluation Consistency
- **Short Answer Evaluation:** To prevent valid student responses from being marked incorrect due to arbitrary capitalization or accidental leading/trailing whitespace, the grading engine performs strict canonical normalization:
  $$\text{Normalized Input} = \text{input.strip().lower()}$$
  $$\text{Normalized Canonical} = \text{target.strip().lower()}$$
- **Example:** If the instructor's target answer is `Edward Deming`, student submissions of `edward deming`, `EDWARD DEMING`, or `  Edward Deming  ` are all objectively awarded full points.

---

## 5. Troubleshooting & Frequently Asked Questions (FAQ)

### 5.1 Instructor Troubleshooting

| Symptom | Probable Cause | Corrective Action |
| :--- | :--- | :--- |
| **"Quiz with this title already exists" error.** | Another quiz in your library has an identical or case-equivalent title. | Enter a distinct or section-specific title (e.g., append Section A or Term 2). |
| **Students cannot join with the session code.** | The session code was mistyped, or the session was ended. | Check the Dashboard Active Sessions card to confirm the session is still `active` and verify the 6-character code. |
| **Question shows 0 points on scorecard.** | Question was authored with 0 points or student answered incorrectly. | Verify points authored in Question Console. Points must be an integer $\ge 1$. |
| **Cannot edit questions while session is active.** | Defensive safeguard preventing assessment drift during active grading. | Wait for the session to conclude, or create a revised quiz version. |

### 5.2 Student Troubleshooting

| Symptom | Probable Cause | Corrective Action |
| :--- | :--- | :--- |
| **"Session not found or has ended" error on join.** | Code mistyped or instructor terminated room. | Verify the 6-character PIN with your instructor. Ensure room is still active. |
| **"Roll number already joined" error.** | You or another student already used that Roll Number. | Verify your roll number digits. If accidental, contact the instructor. |
| **Submit button appears frozen or says "Processing...".** | Form submission in flight. | Wait 1-2 seconds for automatic scorecard redirection. Do not reload page. |
| **Scorecard shows 0 points on a Short Answer.** | Spelling error or missing canonical keyword. | Inspect the Itemized Review card on your scorecard to compare your answer with the canonical key. |

### 5.3 Error Response & Alert Catalog

| HTTP Status | Alert Banner Message | Meaning & Remedy |
| :---: | :--- | :--- |
| **400 Bad Request** | *"Display name cannot be empty or solely whitespace."* | Input sanitization detected empty string. Provide at least 1 non-whitespace character. |
| **401 Unauthorized** | *"Invalid credentials. Please verify your email and password."* | Incorrect email or password entered on login form. |
| **404 Not Found** | *"Assessment session not found or inactive."* | Session code does not match any open session in the database. |
| **409 Conflict** | *"A student with this roll number has already joined this session."* | Q06 duplicate enrollment intercepted. Use your designated roll number. |
| **409 Conflict** | *"Participant has already submitted answers for this session."* | Q06 duplicate submission blocked. Immutable scorecard presented. |
| **422 Unprocessable** | *"Password must be at least 6 characters long."* | Pydantic validation rule violated. Comply with minimum length bounds. |

---

## 6. Administrator & Evaluator Setup Guide

### 6.1 System Prerequisites & Environment Setup

1. **Clone or Extract the Repository:**
   ```powershell
   cd "d:\AU\Notes\Semester 5\TQM\Project\BBAT104_TQM_[AU-24-5271]"
   ```
2. **Create and Activate a Virtual Environment:**
   ```powershell
   python -m venv venv
   .\venv\Scripts\Activate.ps1
   ```
3. **Install Dependencies:**
   ```powershell
   pip install -r requirements.txt
   ```

### 6.2 Database Initialization & Alembic Migrations
The relational persistence layer uses SQLite with automated Alembic version control:

```powershell
# Run all Alembic migrations to apply current schema (Users, Quizzes, Questions, Sessions, Participants, Answers)
alembic upgrade head
```

### 6.3 Database Seeding
To populate realistic TQM course data, sample quizzes, cognitive question formats, and historical session scorecards:

```powershell
# Execute the automated database seeder
python -m backend.seed
```
*Default Seeded Instructor Account:*
- **Email:** `teacher@university.edu`
- **Password:** `password123`

### 6.4 Launching the Web Application Server
Launch the production Uvicorn ASGI server with hot reloading enabled:

```powershell
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --reload
```
- **Web Application Portal:** Access `http://127.0.0.1:8000/`
- **Interactive OpenAPI Documentation:** Access `http://127.0.0.1:8000/docs`
- **Alternative ReDoc Documentation:** Access `http://127.0.0.1:8000/redoc`

### 6.5 Executing Automated Tests & Verification Harness
The project includes a comprehensive automated test suite spanning unit, database, integration, SSR web page, and authentication layers:

```powershell
# Run the complete test suite with JUnit XML test results export
pytest tests/ --junitxml=test-results/automated-results.xml -v
```

**Target Verification Criteria:**
- **Automated Tests:** $\ge 45$ required $\rightarrow$ **66 Passed (100%)**
- **Manual Test Scenarios:** $\ge 10$ required $\rightarrow$ **13 Verified (100%)**
- **Q06 Anti-Duplicate Defense Layers:** All 4 Tiers Verified.

---

*End of User Manual — Online Quiz Assessment System (BBAT104 Baseline No. 9)*
