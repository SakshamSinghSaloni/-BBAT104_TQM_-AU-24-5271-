# Master Manual Test Plan & UI Verification Specification

**Project:** Online Quiz Assessment System — Quality-Engineered Multi-Tier Anti-Duplicate Architecture  
**Course:** BBAT104 — Fundamentals of Total Quality Management (TQM)  
**Quality Goal:** **Q06 — Reduce Duplicate Entries ($D = 0$)**  
**Benchmark:** Wayground (formerly Quizizz) — Reliability & Robustness Baseline  
**Standard Compliance:** ISO/IEC/IEEE 29119 (Software Testing) & AIAG/VDA FMEA  
**Document Version:** 3.1 (`v3.1` Multi-Answer Short Answer & Diagnostic Report Sign-Off) | **Date:** 2026-12-16  

---

## 1. Executive Summary & Test Strategy

### 1.1 Objectives
While our automated testing harness (**152 automated tests** across 16 Unit, Service, Repository, Game Engine, Entitlement/Billing, Multi-Tenant SaaS, Real CBT, Diagnostics, API, and SSR Page modules) guarantees data contract stability and boundary constraints, this **Master Manual Test Plan** defines the authoritative procedure for live browser verification of:
1. **Interactive Client Experiences:** Real-time feedback banners, question-by-question stepper animations, and audio synthesizer cues.
2. **Three-Mode Governance:** Structural divergence between **Class / Unit Test Mode** (`class_test`, strict summative, randomized option order, zero retries/powerups), **Learning Mode** (`learning`, interactive, formative, streak rewards, powerups, and spaced recovery), and **Proctored Real CBT Mode** (`cbt`, KYB-gated, server UTC timer, NTA 5-state runner, live browser proctoring, and delayed official publish).
3. **Spaced Retrieval Engine:** Cooldown constraints (3-question spacing gap), deterministic option reshuffling on retries, and in-place SQL updates preserving Q06 relational integrity.
4. **Poka-Yoke Mistake-Proofing:** Client-side confirmation dialogs, double-submission locks, and destructive action intercepts.
5. **Security & Accessibility:** Strict CSP Level 3 compliance (zero inline `onclick`/`eval`), responsive layouts, and cross-browser execution.

```mermaid
flowchart LR
    A["Instructor Portal\n(Auth / Authoring)"] --> B["Live Session Engine\n(6-Char PIN / Dual Modes)"]
    B --> C["Student Gateway\n(Zero-Friction Join)"]
    C --> D{"Mode Switch"}
    D -->|Assessment Mode| E["Summative Exam\n• Proctored Batch Submit\n• Option Shuffling\n• Zero Powerups"]
    D -->|Learning Mode| F["Gamified Stepper\n• Real-Time Grading\n• Streak Flame (🔥)\n• Powerups (50:50, 2×)\n• Spaced 2nd Chance"]
    E --> G["Instructor Analytics &\nLeaderboard Monitor"]
    F --> G
```

---

## 2. Test Environment & Execution Prerequisites

| Parameter | Specification | Verification Method |
| :--- | :--- | :--- |
| **Application Host** | `http://127.0.0.1:8000` | HTTP GET `/health` & `/api/health` ($< 50\text{ ms}$) |
| **Supported Browsers** | Google Chrome 90+, Mozilla Firefox 88+, Microsoft Edge 90+, Apple Safari 14+ | Cross-browser interactive execution |
| **Database Engine** | SQLite 3 (`quiz_system.db`) / PostgreSQL (`DATABASE_URL`) | Schema verified via 13 Alembic migrations (Head: `f4a9c2e81b15`) |
| **Audio Engine** | Web Audio API (`AudioContext`) — Zero external MP3 downloads | Client audio synthesis verification |
| **Demo Session PIN** | `TQM101` (Pre-seeded in test database) | Join view entry validation |

---

## 3. Comprehensive Manual Test Suites

```mermaid
flowchart TD
    TS1["Suite 1: Auth & Identity (TC-01..03)"]
    TS2["Suite 2: Authoring & Q06 Checks (TC-04..07)"]
    TS3["Suite 3: Session Operations (TC-08..10)"]
    TS4["Suite 4: Assessment Mode (TC-11..13)"]
    TS5["Suite 5: Learning Mode Stepper (TC-14..16)"]
    TS6["Suite 6: Powerup Mechanics (TC-17..19)"]
    TS7["Suite 7: Spaced Retrieval Engine (TC-20..22)"]
    TS8["Suite 8: Analytics & Leaderboard (TC-23..24)"]
    TS9["Suite 9: Security & CSP Level 3 (TC-MAN-25..26)"]

    TS1 --> TS2 --> TS3 --> TS4
    TS3 --> TS5 --> TS6 --> TS7 --> TS8 --> TS9
```

---

### Suite 1: Authentication, Authorization & Account Settings

#### TC-MAN-01: Instructor Account Registration
- **Test Objective:** Verify that new instructors can register and receive a secure signed session cookie.
- **Preconditions:** Server running; user at `/auth/register`.
- **Test Steps:**
  1. Enter Full Name: `Prof. Eleanor Vance`.
  2. Enter Email: `eleanor.vance@university.edu`.
  3. Enter Password: `securePassword123` ($\ge 6$ characters).
  4. Click `Create Account`.
- **Expected Outcome:** User account created with bcrypt password hash; signed session cookie (`quiz_session`) issued; redirected to `/dashboard` displaying initial onboarding greeting `Welcome, Prof. Eleanor Vance` (DEF-010) with clean zero states (0 quizzes, 0 active sessions, 0 participants, 0 submissions) and empty state library CTAs (DEF-011).
- **Quality Tier:** Tier 2 (Boundary Validation) & Tier 1 (Storage Constraints).

#### TC-MAN-02: Duplicate Email Registration Interception
- **Test Objective:** Verify that duplicate instructor email addresses are blocked with clear feedback.
- **Preconditions:** Account with `eleanor.vance@university.edu` already exists.
- **Test Steps:**
  1. Navigate to `/auth/register`.
  2. Attempt to register with the identical email `eleanor.vance@university.edu`.
  3. Click `Create Account`.
- **Expected Outcome:** Registration is aborted; page re-renders with danger alert: `An account with email 'eleanor.vance@university.edu' already exists.` Zero duplicate rows in `users`.
- **Quality Tier:** Tier 3 (Search-Before-Add) & Tier 1 (Unique Index `ix_users_email`).

#### TC-MAN-03: Instructor Profile Accordion & Zero-Reload Settings
- **Test Objective:** Verify asynchronous profile updates and progressive disclosure accordion.
- **Preconditions:** Instructor is logged in; on `/profile`.
- **Test Steps:**
  1. Observe the 2×2 stats grid (Quizzes Authored, Active Sessions, Total Enrolled, Submissions Graded) and confirm it precisely mirrors the Dashboard's Single Source of Truth metrics (`0 / 0 / 0 / 0` for a new instructor - DEF-012).
  2. Verify edit forms are cleanly collapsed by default.
  3. Click `✏️ Update Profile & Security` (accordion toggles open smoothly).
  4. Change Display Name to `Dr. Eleanor Vance` and click `Save Changes`.
  5. Attempt to change password with mismatched confirmations.
- **Expected Outcome:** Teaching Activity metrics strictly mirror the instructor's dashboard metrics with zero cross-tenant leakage (DEF-012); Name updates via AJAX without page reload; avatar circle and navbar pill update immediately to `Dr. Eleanor Vance`; mismatched passwords display inline red danger alert.
- **Quality Tier:** Tier 4 (UI Poka-Yoke) & Tier 2 (Input Validation).

---

### Suite 2: Quiz Authoring & Assessment Mode Configuration

#### TC-MAN-04: Quiz Authoring with Assessment Mode Selector
- **Test Objective:** Verify quiz creation with explicit mode selection.
- **Preconditions:** Instructor is authenticated; on `/quizzes`.
- **Test Steps:**
  1. Enter Quiz Title: `Statistical Process Control Mastery`.
  2. Enter Description: `Midterm examination on Shewhart control charts and Pareto analysis.`
  3. Under **Assessment Mode**, select radio button `📋 Assessment Mode (Standard Summative)`.
  4. Click `+ Add Quiz`.
- **Expected Outcome:** Quiz is created; appears in Existing Quizzes table with badge `📋 Assessment` and `0 questions`.
- **Quality Tier:** Tier 2 (Pre-Add Validation).

#### TC-MAN-05: Learning Mode Quiz Creation & Duplicate Title Detection
- **Test Objective:** Verify Learning Mode creation and case-insensitive duplicate prevention.
- **Preconditions:** Quiz `Statistical Process Control Mastery` exists.
- **Test Steps:**
  1. In the Create Quiz form, enter title with extra internal/boundary whitespace gaps and alternate casing: `   statiStical    pRocess    coNtrol     masTery   `.
  2. Select radio button `🎓 Learning Mode (Formative & Gamified)`.
  3. Click `+ Add Quiz`.
- **Expected Outcome:** Operation blocked by Canonical Ingress & Search-Before-Add (Q06 / DEF-013); danger alert displayed: `A quiz with title 'Statistical Process Control Mastery' already exists... Duplicate quizzes are not allowed.` Zero duplicate rows in database.
- **Quality Tier:** Tier 2 (Canonical Ingress Normalization), Tier 3 (Search-Before-Add), & Tier 1 (`uq_institution_quiz_title_ci` / `func.lower(title)` tenant unique index, evolved from `v2.0` `COLLATE NOCASE`).

#### TC-MAN-06: Question Authoring across Types (MCQ, True/False, Short Answer)
- **Test Objective:** Verify multi-type question authoring and MCQ option consistency.
- **Preconditions:** Instructor is on `/quizzes/{id}/questions`.
- **Test Steps:**
  1. Author MCQ: Prompt `Which control chart monitors subgroup means?`, Options `[X-bar, R, p, c]`, Correct Answer `X-bar`, Points `2`.
  2. Author True/False: Prompt `Common cause variation is inherent to a stable process.`, Correct Answer `True`, Points `1`.
  3. Author Short Answer: Prompt `Name the statistical distribution underlying p-charts.`, Correct Answer `Binomial`, Points `2`.
- **Expected Outcome:** Dynamic form fields switch smoothly based on dropdown; all 3 questions appear in question catalog with type badges, points, and green-highlighted answer keys.
- **Quality Tier:** Tier 2 (MCQ Consistency Validation) & Tier 1 (Composite `uq_quiz_question_text`).

#### TC-MAN-07: Safe Deletion with Poka-Yoke Modal Confirmation
- **Test Objective:** Prevent accidental deletion of quizzes or questions via confirmation modals.
- **Preconditions:** Instructor is on `/quizzes` or `/quizzes/{id}/questions`.
- **Test Steps:**
  1. Click `Delete` button on a quiz.
  2. Verify confirmation modal dialog appears with title `Delete Quiz` and warning message.
  3. Click `Cancel`. Verify quiz remains in table.
  4. Click `Delete` again, then click `Confirm`.
- **Expected Outcome:** Modal executes request; quiz and associated questions/sessions are removed via cascading deletion (`ON DELETE CASCADE`) without relational orphaned rows.
- **Quality Tier:** Tier 4 (Poka-Yoke Confirmation Dialogs).

---

### Suite 3: Live Session Management & Student Participation

#### TC-MAN-08: Launching Live Assessment Session
- **Test Objective:** Verify generation of unique 6-character session PIN.
- **Preconditions:** Instructor is logged in; on `/quizzes`.
- **Test Steps:**
  1. Click `Launch Session` on a quiz.
- **Expected Outcome:** System generates collision-free 6-character code (e.g., `K9X2P1`); redirects to `/sessions/{id}/results` showing status `Active`.
- **Quality Tier:** Tier 1 (`ix_sessions_session_code` UNIQUE).

#### TC-MAN-09: Student Zero-Friction Join & Session Lifecycle Eviction
- **Test Objective:** Verify student participant registration without account creation and prompt eviction upon session termination.
- **Preconditions:** Active session PIN exists.
- **Test Steps:**
  1. In a private/incognito browser, navigate to `/join`.
  2. Enter Session Code: (e.g., `K9X2P1`).
  3. Enter Student Name: `Marcus Vance`.
  4. Enter Roll Number: `ME-2024-001`.
  5. Click `Enter Assessment Room`.
  6. From instructor dashboard, click `End Live Session`.
  7. On the student `/take` page, refresh the browser or attempt to click `Submit`.
- **Expected Outcome:** 
  - Initially registered as participant; redirected to `/session/{code}/take?participant_id={id}` displaying questions without leaking answers.
  - Upon instructor ending the session, refreshing `/take` or attempting submission immediately evicts the student to `/join?ended={code}` with a clear warning: `Session 'K9X2P1' has concluded and is no longer accepting responses.`
- **Quality Tier:** Tier 2 (Participant Sanitization) & Tier 3 (Session State Lifecycle Enforcement).

#### TC-MAN-10: Duplicate Student Enrollment Interception
- **Test Objective:** Verify that the same student roll number cannot join the same session twice, while preserving student name on form collision.
- **Preconditions:** Student `ME-2024-001` has joined session `K9X2P1`.
- **Test Steps:**
  1. Open another browser tab at `/join`.
  2. Re-enter PIN `K9X2P1`, Name `Marcus Vance`, and Roll Number `ME-2024-001`.
  3. Click `Enter Assessment Room`.
- **Expected Outcome:** Entry blocked; error alert displayed: `Student ID 'ME-2024-001' has already joined session 'K9X2P1'`. Name field retains `Marcus Vance` (sticky form UX) while Roll Number is cleared and focused (`autofocus`) for instant correction.
- **Quality Tier:** Tier 1 (Composite `uq_session_participant UNIQUE(session_id, student_identifier)`) & Tier 2 (Poka-Yoke SSR Sticky Form).

---

### Suite 4: Assessment Mode (Strict Summative Proctored Exam)

#### TC-MAN-11: Deterministic Option Shuffling Verification
- **Test Objective:** Verify that option orders are shuffled per participant to prevent copying, but remain reproducible.
- **Preconditions:** Assessment Mode session active; two students (`Student A` and `Student B`) joined.
- **Test Steps:**
  1. Open Student A view on Screen 1; observe the option sequence for Question 1.
  2. Open Student B view on Screen 2; observe the option sequence for Question 1.
  3. Refresh Student A view; observe the option sequence for Question 1.
- **Expected Outcome:** Student A and Student B receive distinct randomized option permutations; Student A's order remains identical across page refreshes (seeded deterministically by `participant_id` + `question_id`).
- **Quality Tier:** Tier 3 (Deterministic Option Randomization).

#### TC-MAN-12: Proctored Batch Submission & Optional Question Answering
- **Test Objective:** Verify batch answer submission, double-submission locking, and optional question answering (skipping questions without submission blockage).
- **Preconditions:** Student is on `/session/{code}/take` in Assessment Mode.
- **Test Steps:**
  1. Answer Question 1; leave Question 2 and Question 3 completely unattempted.
  2. Click `Submit Quiz Answers →`.
  3. On the modal prompt, click `Confirm`.
- **Expected Outcome:** Form submits successfully without client-side `required` blocking; submit button disables (`Processing...`); answers are evaluated; unattempted questions are cleanly scored as 0 pts ("No answer provided."); student is redirected to `/session/{code}/results` displaying final scorecard and review.
- **Quality Tier:** Tier 4 (Poka-Yoke Double-Submission Lock & Assessment Ergonomics).

#### TC-MAN-13: Strict Prohibition of Powerups in Assessment Mode
- **Test Objective:** Verify that powerups and retries are completely disabled and blocked in Assessment Mode.
- **Preconditions:** Student is in an Assessment Mode session.
- **Test Steps:**
  1. Verify the absence of the gamified Powerup Dock and Streak Flame counter.
  2. Attempt to dispatch an asynchronous `POST /session/{code}/powerup` via browser developer console.
- **Expected Outcome:** Server returns HTTP 403 Forbidden: `Powerups are only available in Learning Mode.`
- **Quality Tier:** Tier 3 (Mode Governance Enforcement).

---

### Suite 5: Learning Mode & Gamified Interactive Stepper

#### TC-MAN-14: Sequential Question Stepper & Real-Time Feedback
- **Test Objective:** Verify single-question stepping and instant grading banners.
- **Preconditions:** Student joined an active Learning Mode session.
- **Test Steps:**
  1. Observe Question 1 is visible, future questions are hidden, and progress bar is at 0%.
  2. Select an option and click `Submit Answer & Check →`.
- **Expected Outcome:**
  - If Correct: Green celebration banner appears (`✓ Correct! Well done (+2 pts)`), inputs lock, success audio tone plays, and `Next Question →` button appears.
  - If Incorrect: Coral alert banner appears (`✕ Incorrect`).
  - Clicking `Next Question →` advances progress bar and reveals Question 2 smoothly.
- **Quality Tier:** Tier 4 (Progressive Disclosure Stepper).

#### TC-MAN-15: Streak Flame Counter (🔥) Progression & Drop
- **Test Objective:** Verify streak incrementation and streak reset upon missed questions.
- **Preconditions:** Student is in Learning Mode.
- **Test Steps:**
  1. Answer Question 1 correctly: observe flame counter `🔥 Streak: 1 / 3` with bounce animation.
  2. Answer Question 2 correctly: observe flame counter `🔥 Streak: 2 / 3`.
  3. Answer Question 3 incorrectly: observe flame counter immediately drops to `🔥 Streak: 0 / 3`.
- **Expected Outcome:** Streak accurately tracks consecutive correct answers; resets to zero on any missed question without penalty to overall score.
- **Quality Tier:** Tier 3 (Game State Engine).

#### TC-MAN-16: Web Audio Synthesizer & Mute Toggle
- **Test Objective:** Verify native Web Audio synthesis and volume controls.
- **Preconditions:** Student is in Learning Mode.
- **Test Steps:**
  1. Click `🔊 Sound ON` in the top dock. Verify button text toggles to `🔇 Sound OFF`.
  2. Submit a correct answer. Verify zero sound is emitted.
  3. Click `🔇 Sound OFF` to re-enable sound.
  4. Submit a correct answer. Verify ascending major chord chimes.
- **Expected Outcome:** Audio state persists across questions via `localStorage`; audio synthesizes cleanly using native `AudioContext` with zero external media files.
- **Quality Tier:** Accessibility & Browser API Governance.

---

### Suite 6: Powerup Inventory & Tactical Distractor Elimination

#### TC-MAN-17: Streak-Rewarded Powerup Drop (Threshold = 3 & Distinct Non-Repeating Drops)
- **Test Objective:** Verify that 3 consecutive correct answers unlock a powerup badge and subsequent streaks award distinct, unearned powerups (drawing without replacement).
- **Preconditions:** Student is in Learning Mode with 0 powerups.
- **Test Steps:**
  1. Answer 3 consecutive questions correctly (`Streak: 1 → 2 → 3`).
  2. Note the unlocked powerup (e.g. `⚡ Double Surge`).
  3. Activate/spend that powerup so inventory is empty.
  4. Answer another 3 consecutive questions correctly (`Streak: 1 → 2 → 3`).
- **Expected Outcome:**
  - On first streak: Celebratory sparkling chime plays; unlock banner displays `🎉 Streak Reward! Unlocked [Powerup]! Added to inventory.`; inventory increments.
  - On second streak: Drop engine guarantees a distinct, unearned powerup (e.g., `🎯 50:50` or `🛡️ Second Chance`), never repeating the spent powerup.
  - Across three 3-streaks, all 3 core powerups are awarded without duplicate drops until the 3-powerup hard cap is reached.
- **Quality Tier:** Tier 3 (Reward Engine & Novelty Preservation).

#### TC-MAN-18: 50:50 Distractor Elimination
- **Test Objective:** Verify that 50:50 strikes through exactly two incorrect options on MCQs.
- **Preconditions:** Student holds `🎯 50:50 (1)` and is on a 4-option MCQ question.
- **Test Steps:**
  1. Click `🎯 50:50 (1)` button in the dock.
- **Expected Outcome:**
  - Audio chime plays.
  - Exactly two incorrect choices receive class `.eliminated` (opacity reduced, struck-through, radio inputs disabled).
  - The canonical correct option remains fully enabled and selectable.
  - Inventory count decrements to `(0)` and button disables.
- **Quality Tier:** Tier 3 (Randomized Distractor Elimination).

#### TC-MAN-19: Double Surge 2× Multiplier
- **Test Objective:** Verify that Double Surge doubles points awarded on the active question.
- **Preconditions:** Student holds `⚡ Double Surge (1)`. Current question is worth 2 points.
- **Test Steps:**
  1. Click `⚡ Double Surge (1)` in the dock.
  2. Observe amber pulse glow on the button and badge `⚡ 2× DOUBLE SURGE ACTIVE` on the question card.
  3. Select the correct answer and click `Submit Answer & Check →`.
- **Expected Outcome:** Ascending power audio sweep plays; feedback banner displays `✓ Correct! (+4 pts)` (2 pts doubled to 4 pts); multiplier clears after evaluation.
- **Quality Tier:** Tier 3 (Point Multiplier Engine).

---

### Suite 7: Spaced Retrieval Second Chance & Error Recovery

#### TC-MAN-20: Second Chance 3-Question Cooldown Gap Enforcement
- **Test Objective:** Verify that Second Chance cannot be used immediately after missing a question and requires a 3-question cognitive spacing gap.
- **Preconditions:** Student has missed Question 0 (`index = 0`) and holds `🛡️ Second Chance (1)`.
- **Test Steps:**
  1. At Question 1 (`gap = 1`): Observe Second Chance button is disabled with tooltip *"Second Chance on cooldown: unlocks 3 questions after a missed answer."*
  2. Answer Question 1 and Question 2. At Question 2 (`gap = 2`): verify button remains disabled.
  3. Advance to Question 3 (`gap = 3 - 0 = 3`): Observe Second Chance button unlocks, glows green, and displays pulsating animation (`Ready!`).
- **Expected Outcome:** Cooldown strictly prevents immediate rote retries, enforcing spaced retrieval principles.
- **Quality Tier:** Tier 3 (Spaced Retrieval Cooldown Algorithm).

#### TC-MAN-21: Second Chance Modal, Option Reshuffling & Single-Submission Update (Q06)
- **Test Objective:** Verify Second Chance modal retry, option reshuffling, and in-place database update.
- **Preconditions:** Second Chance button is in `Ready!` state.
- **Test Steps:**
  1. Click `🛡️ Second Chance`.
  2. In the modal, verify Question 0 prompt is displayed with newly reshuffled option order (`attempt=2`).
  3. Select the correct answer and click `Submit Redemption Answer`.
- **Expected Outcome:**
  - Modal displays `✓ Redeemed! Correct answer. Points restored (+2 pts).`
  - Modal closes automatically after 1.8 seconds.
  - Scorecard updates with redeemed points.
  - **Relational Integrity Check:** Exactly one row exists in `submissions` for `(participant_id, question_id)` with `is_correct = 1` (zero duplicate rows created).
- **Quality Tier:** Tier 1 (Composite Uniqueness Constraint) & Tier 3 (In-Place SQL Update).

#### TC-MAN-22: Final Redemption Round at Quiz Completion
- **Test Objective:** Verify that students holding an unused Second Chance at quiz completion can redeem remaining missed questions.
- **Preconditions:** Student finishes all questions in a short quiz, holds `Second Chance (1)`, and missed Question 4 (which could not meet the 3-question cooldown during normal progression).
- **Test Steps:**
  1. On the Quiz Completed screen, observe the card: `🛡️ Final Redemption Round Available!`.
  2. Click `Use Second Chance Now →`.
- **Expected Outcome:** Second Chance modal opens bypassing the in-quiz cooldown; student redeems missed question; final scorecard reflects restored score before navigating to leaderboard.
- **Quality Tier:** Tier 4 (Fallback Redemption Workflow).

---

### Suite 8: Analytics, Leaderboard & Item Accuracy

#### TC-MAN-23: Instructor Real-Time Leaderboard & Learning Analytics
- **Test Objective:** Verify that instructor session analytics display learning metrics conditionally.
- **Preconditions:** Instructor is viewing `/sessions/{id}/results` for an active Learning Mode session.
- **Test Steps:**
  1. Inspect the session header badge: verify `🎓 Learning` badge.
  2. Inspect the leaderboard table columns.
- **Expected Outcome:** Table dynamically renders additional columns: **Peak Streak (🔥)**, **Powerups Used**, and **Retries**. Submitted students display ranked scores and percentage accuracy.
- **Quality Tier:** Tier 3 (Analytics Aggregation).

#### TC-MAN-24: Student Scorecard & Gamification Summary
- **Test Objective:** Verify comprehensive scorecard breakdown upon test conclusion.
- **Preconditions:** Student has completed assessment and is on `/session/{code}/results`.
- **Test Steps:**
  1. Verify Total Score / Max Score and Accuracy Rate cards.
  2. In Learning Mode: verify Peak Streak (🔥) and Powerups Used stat cards.
  3. Inspect question-by-question review: verify submitted answer vs correct answer highlighting.
- **Expected Outcome:** High-contrast scorecard displays comprehensive evaluation metrics with zero page reload glitches.
- **Quality Tier:** Tier 4 (Scorecard UX).

---

### Suite 9: Security, Cross-Browser & Standards Compliance

#### TC-MAN-25: Content Security Policy (CSP Level 3) Compliance
- **Test Objective:** Verify that zero inline event handlers or `eval` scripts exist.
- **Preconditions:** Open browser Developer Tools (`F12`), switch to Console tab.
- **Test Steps:**
  1. Navigate through all student and instructor pages.
  2. Interact with buttons, modals, and powerups.
  3. Inspect console for any CSP violation warnings.
- **Expected Outcome:** Zero CSP violations. All event listeners are bound cleanly via DOM event delegation and `data-*` attributes.
- **Quality Tier:** Tier 4 (CSP Level 3 Compliance).

#### TC-MAN-26: Viewport Responsiveness & Mobile Ergonomics
- **Test Objective:** Verify UI usability across Mobile (375px), Tablet (768px), and Desktop (1280px).
- **Preconditions:** Toggle Device Toolbar in Chrome DevTools (`Ctrl+Shift+M`).
- **Test Steps:**
  1. Test Mobile (iPhone SE / Pixel 7): verify powerup dock wraps gracefully, MCQ cards are touch-friendly ($\ge 44\text{px}$ touch target), and tables scroll horizontally without breaking container margins.
  2. Test Tablet (iPad Mini): verify 2-column grids align neatly.
- **Expected Outcome:** Seamless responsiveness with zero text overflow or unclickable controls.
- **Quality Tier:** UI/UX Accessibility & Responsive Design.

---

### Suite 10: Multi-Tenant SaaS Onboarding, Roll Confirmation & KYB Governance (`v3.0`)

#### TC-MAN-27: Multi-Path Registration Switcher & Institution Provisioning
- **Test Objective:** Verify tab switching (`Solo Educator`, `Register Institution`, `Join Institution`) and atomic tenant provisioning on `/auth/register`.
- **Test Steps:** Switch across all 3 onboarding tabs, register `QA Tech University` (`university`, `qatech.edu`), and verify `/institution/billing`.
- **Expected Outcome:** Zero inline JS errors; user redirected to `/dashboard?registered=true`; billing portal displays `Free Trial (trialing)`, KYB `pending`, and live quota meters (`1/3` seats, `0/25` quizzes).
- **Quality Tier:** Tier 1 (`canonical_name` unique) & Tier 4 (Tab DOM switcher).

#### TC-MAN-28: Frictionless `/join` Poka-Yoke Roll Number Confirmation Modal
- **Test Objective:** Verify `#confirmModal` intercepts Learning/Class Test joins, highlights Roll No., and supports Cancel vs Confirm.
- **Test Steps:** Enter session code, name, and Roll No. `RN-101` on `/join`; click Join Quiz -> Cancel (`Edit Roll No.`) -> re-submit -> Confirm (`Confirm & Enter Room`).
- **Expected Outcome:** Cancel returns focus cleanly without submitting; Confirm routes student directly into `/session/{code}/take`.
- **Quality Tier:** Tier 4 (Poka-Yoke Mistake-Proofing).

#### TC-MAN-29: Super Admin KYB Verification & Plan Allocation
- **Test Objective:** Verify out-of-band Super Admin workflow unlocking Real CBT eligibility on `/super-admin`.
- **Test Steps:** Sign in as `super_admin`, verify `QA Tech University` KYB (`verified`), and allocate `institutional_pro` (`active`).
- **Expected Outcome:** Audit trail logs events; `CBT Eligible: YES` activates for the institution.
- **Quality Tier:** Tier 3 (Two-Key CBT Gate) & RBAC.

---

### Suite 11: Real CBT Scheduling, 5-State Runner, Live Proctoring & Official Publish (`v3.0`)

#### TC-MAN-30: Controller Scheduling, Paper Lock & CSV Q06 Upload
- **Test Objective:** Verify Real CBT scheduling locks quiz paper (`409` / error flash) and `.csv` roster import issues unique Admit Codes.
- **Test Steps:** Schedule a `cbt` quiz on `/controller/cbt`; upload `qa_roster.csv` on `/controller/sessions/{id}`; run dry-run preview then commit; try adding a question at `/quizzes/{id}/questions`.
- **Expected Outcome:** Dry-run reports `2 valid row(s), 0 error(s)`; Admit Codes (`ADM-...`) issued; adding a question to locked CBT quiz displays danger alert.
- **Quality Tier:** Tier 1 & Tier 3 (Paper Lock & Q06 CSV validation).

#### TC-MAN-31: CBT Check-In & NTA 5-State Palette + Reload Resume
- **Test Objective:** Verify verified Admit Code check-in, live countdown, all 5 NTA palette states, and disconnect reload persistence.
- **Test Steps:** Check in at `/cbt/checkin`, enter `/cbt/{code}/take`, answer Q1 (`Save & Next` -> Green), answer Q2 (`Mark for Review & Next` -> Purple+Check), trigger full page reload, then submit via `#cbtSubmitModal`.
- **Expected Outcome:** Timer continues counting down without resetting; Q1 & Q2 states/answers persist identically; `/cbt/{code}/submitted` conceals marks (`Withheld Pending Exam Controller Verification`).
- **Quality Tier:** Tier 1 (`uq_cbt_participant_question`) & `NFR-11` Resilience.

#### TC-MAN-32: Live Proctor Telemetry Room & Integrity Monitor
- **Test Objective:** Verify Proctor console displays live candidate connection statuses, heartbeat ages, and recorded integrity anomalies (`tab_blur`, etc.).
- **Test Steps:** Open `/proctor` -> `/proctor/sessions/{id}` and inspect candidate telemetry rows.
- **Expected Outcome:** Candidate statuses (`submitted`, `not_started`, `online`), anomaly counts, and event timestamps render cleanly without CSP or console errors.
- **Quality Tier:** `FR-PROCTOR-01` & `FR-PROCTOR-02`.

#### TC-MAN-33: Exam Controller Result Verification, Official Publish & CSV/PDF Exports
- **Test Objective:** Verify Controller gradebook inspection, negative marking math, official publish unlock, and downloadable CSV/PDF exports.
- **Test Steps:** On `/controller/sessions/{id}`, inspect gradebook (`+4 - 1 = 3 / 8`), click **Publish Official Results**, and download CSV & PDF exports.
- **Expected Outcome:** `Official Results Published` badge activates; both CSV (`text/csv`) and PDF (`application/pdf`) download cleanly (`HTTP 200`).
- **Quality Tier:** `FR-CTRL-01` & `FR-CTRL-02`.

#### TC-MAN-34: Unlocked Official CBT Candidate Scorecard & Contrast Audit
- **Test Objective:** Verify published candidate scorecard unlocks marks (`3 / 8`), negative deduction badge (`WRONG: 1`), and answer breakdown cleanly on desktop & 375px mobile.
- **Test Steps:** Open `/cbt/{code}/result?admit_code={admit_code}` at `1280x800` and `375x812`.
- **Expected Outcome:** Navbar white-on-purple CTA, semantic status pills (green/red/purple/amber), negative mark math, and mobile stacking render cleanly with zero console/CSP errors.
- **Quality Tier:** `FR-CTRL-02` & CSP Level 3 Compliance.

---

### Suite 12: Multi-Answer Short Answer & Assessment Diagnostic Reports (`v3.1`)

#### TC-MAN-35: Multi-Answer Short Answer Authoring, Chips & Grading
- **Test Objective:** Verify adding alternate accepted answers (`Fishbone`, `Cause and Effect`) on a `short_answer` question and grading candidate responses against any alias.
- **Test Steps:** On `/quizzes/{id}/questions`, select `short_answer`, enter `Ishikawa`, add variants `Fishbone` and `Cause and Effect` via `+ Add Variant`, submit a student attempt entering `  fishbone  `, and check official evaluation.
- **Expected Outcome:** Alternate pills display below the primary answer, `fishbone` grades as correct (full points, matching `GradingService` case/whitespace normalization), and up to `10` canonical aliases are enforced cleanly.
- **Quality Tier:** `FR-05`, `FR-12` & `NFR-03`.

#### TC-MAN-36: Question Topic Tagging, Assessment Diagnostic Report & Cross-Filter Exports
- **Test Objective:** Verify optional `topic` tagging (`General` fallback), Student/Topic/Question-Type diagnostic aggregation (`<50%`/`50–74%`/`>=75%`), clickable dimension cross-filters, and CSV/PDF downloads across both Live Sessions and Real CBT.
- **Test Steps:** Author questions with Topic tags (plus 1 untagged), collect mixed submissions, open `/sessions/{id}/diagnostics` and `/controller/sessions/{id}/diagnostics`, click a red struggle count badge on a Topic/Question Type row, click `Clear Topic / Type Filter`, and download both `CSV` and `PDF` reports.
- **Expected Outcome:** Summary tables sort worst-first (Pareto order), clicking a red badge scrolls to and filters the Student Matrix with active filter banner, separated Weak Question Types & Weak Topics columns align cleanly, and the exported PDF paginates without splitting any student record mid-block.
- **Quality Tier:** `FR-14`, `FR-CTRL-02` & CSP Level 3 Compliance.

---

## 4. Defect Severity & Escalation Matrix

Any defect discovered during manual test execution must be classified according to the following AIAG/VDA FMEA severity criteria:

| Severity Level | Classification | Impact Definition | Action Required |
| :--- | :--- | :--- | :--- |
| **S1 — Blocker** | Critical Data / Relational Breach | Duplicate database row created; quiz submission crash; security vulnerability. | Immediate deployment halt; P0 hotfix within 2 hours. |
| **S2 — Major** | Functional Workflow Defect | Powerup fails to eliminate distractors; cooldown calculation error; incorrect grading. | Blocking release candidate; fix before next build. |
| **S3 — Minor** | Visual / Non-Blocking Defect | Audio chime missing; flame animation stutter; minor spacing misalignment. | Log in Defect Register; resolve in scheduled sprint. |
| **S4 — Trivial** | Cosmetic Improvement | Minor wording suggestion; badge color nuance. | Backlog enhancement. |

---

## 5. Manual Test Execution Sign-Off Log

| Suite # | Suite Title | Test Cases | Execution Status | Defect Count | Sign-off Date |
| :---: | :--- | :---: | :---: | :---: | :---: |
| **Suite 1** | Authentication & Account Lifecycle | TC-MAN-01 to TC-MAN-03 | **100% PASS** | 0 | 2026-11-29 |
| **Suite 2** | Quiz Authoring & Q06 Defenses | TC-MAN-04 to TC-MAN-07 | **100% PASS** | 0 | 2026-11-29 |
| **Suite 3** | Live Session Management | TC-MAN-08 to TC-MAN-10 | **100% PASS** | 0 | 2026-11-29 |
| **Suite 4** | Assessment Mode (Proctored Flow) | TC-MAN-11 to TC-MAN-13 | **100% PASS** | 0 | 2026-11-29 |
| **Suite 5** | Learning Mode Interactive Stepper | TC-MAN-14 to TC-MAN-16 | **100% PASS** | 0 | 2026-11-29 |
| **Suite 6** | Powerup Inventory Mechanics | TC-MAN-17 to TC-MAN-19 | **100% PASS** | 0 | 2026-11-29 |
| **Suite 7** | Spaced Retrieval Second Chance | TC-MAN-20 to TC-MAN-22 | **100% PASS** | 0 | 2026-11-29 |
| **Suite 8** | Analytics & Leaderboards | TC-MAN-23 to TC-MAN-24 | **100% PASS** | 0 | 2026-11-29 |
| **Suite 9** | Security & Responsiveness | TC-MAN-25 to TC-MAN-26 | **100% PASS** | 0 | 2026-11-29 |
| **Suite 10** | Multi-Tenant SaaS, `/join` Modal & KYB | TC-MAN-27 to TC-MAN-29 | **100% PASS** | 0 | 2026-12-03 |
| **Suite 11** | Real CBT Runner, Proctor & Official Publish | TC-MAN-30 to TC-MAN-34 | **100% PASS** | 0* | 2026-12-03 |
| **Suite 12** | Multi-Answer Short Answer & Diagnostic Reports | TC-MAN-35 to TC-MAN-36 | **100% PASS** | 0 | 2026-12-16 |
| **TOTAL** | **Full `v3.1` Platform Verification** | **36 Test Cases** | **100% PASS** | **0** | **VERIFIED (2026-12-16)** |

> \*Two CSS visual polish gaps identified during live `v3.0` screenshot review (`.nav-links a.btn-primary` contrast and missing `.badge-danger` definition) were fixed in `frontend/static/css/style.css` and re-verified clean on hard reload.

---

## 6. How to Execute This Manual Test Plan

1. **Start the Production Web Server:**
   ```powershell
   .\venv\Scripts\activate
   python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --reload
   ```
2. **Access Web Interfaces:**
   - **Landing Portal:** `http://127.0.0.1:8000/`
   - **Instructor Login:** `http://127.0.0.1:8000/auth/login`
   - **Student Join Room:** `http://127.0.0.1:8000/join`
   - **Interactive API Swagger Docs:** `http://127.0.0.1:8000/docs`
3. **Automated Verification Cross-Check:**
   ```powershell
   pytest tests/ --junitxml=test-results/automated-results.xml -v
   ```
