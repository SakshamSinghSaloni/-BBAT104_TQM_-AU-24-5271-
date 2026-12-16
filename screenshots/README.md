# Application Screenshots & Visual Evidence Catalog

This directory contains high-resolution (`1280px` desktop width: `1280×800` viewport captures for `01`–`18` and `1280×1811` full-page capture for `19`) UI screenshots captured from live runs of **QuizzUp (`v3.1`)**. They serve as empirical visual evidence for **Quality Goal Q06 (Reduce Duplicate Entries)**, Review 1–4 evaluation rubrics, and the user manual.

> [!NOTE]
> **Kaizen Visual Archive (`legacy-web/`):** Earlier pre-theme `QuizSystem` screenshots captured on 2026-11-27 are preserved inside [`screenshots/legacy-web/`](legacy-web/) for Before/After PDCA comparison (showing contrast improvements, modal jargon removal, and sticky `/join` error recovery).

---

## Core Platform Gallery (`01` – `12`)

| # | Filename | Dimensions | Workflow / Component | Description & Verification Evidence |
|---|---|---|---|---|
| 01 | `01-landing-page.png` | 1280×800 | Dual-Portal Landing (`/`) | `QuizzUp` Deep Purple/Cyan landing portal with Student, Teacher, and CBT Check-In navigation. |
| 02 | `02-instructor-login.png` | 1280×800 | Authentication (`/auth/login`) | Instructor login interface with email/password validation and signed HTTP-only cookie issuance. |
| 03 | `03-dashboard.png` | 1280×800 | Instructor Dashboard (`/dashboard`) | Tenant-scoped KPI summary cards, mode badges (`Class Test`, `Learning`, `Real CBT`), and active session controls. |
| 04 | `04-quiz-library.png` | 1280×800 | Quiz Management (`/quizzes`) | Plan-entitled Solo Educator view (`class_test`, `learning`; Real CBT hidden unless `allow_cbt_mode=True`) with Q06 canonical duplicate title guards. |
| 05 | `05-question-editor.png` | 1280×800 | Question Authoring (`/quizzes/{id}/questions`) | MCQ, True/False, and Short Answer authoring suite with option validation and delete confirmation guards. |
| 06 | `06-session-launch.png` | 1280×800 | Session Launch & Admin (`/sessions/{id}/results`) | Live session dashboard with hero 6-character PIN badge and auto-polling participant monitor. |
| 07 | `07-student-join.png` | 1280×800 | Student Join (`/join`) | Zero-login PIN portal with Roll Number confirmation prompt and Q06 unique enrollment checks. |
| 08 | `08-take-quiz.png` | 1280×800 | Assessment Engine (`/session/{code}/take`) | Student assessment screen with deterministically shuffled options and skip-tolerant submission. |
| 09 | `09-poka-yoke-modal.png` | 1280×800 | Mistake-Proofing (`/session/{code}/take`) | Clean submission confirmation modal preventing accidental premature assessment submission. |
| 10 | `10-scorecard.png` | 1280×800 | Student Scorecard (`/session/{code}/results`) | Post-submission results displaying score, percentage accuracy, and itemized answer breakdown. |
| 11 | `11-leaderboard.png` | 1280×800 | Session Analytics (`/sessions/{id}/results`) | Instructor live leaderboard and item-wise accuracy bars. |
| 12 | `12-duplicate-rejection.png` | 1280×800 | Q06 Collision Defense (`/join`) | HTTP 409 duplicate enrollment alert banner paired with sticky form recovery preserving `student_name` while focusing Roll No. (`DEF-014`). |

---

## `v3.0`–`v3.1` Multi-Tenant SaaS, Real CBT & Diagnostics Gallery (`13` – `19`)

| # | Filename | Dimensions | Workflow / Component | Description & Verification Evidence |
|---|---|---|---|---|
| 13 | `13-onboarding-tabs.png` | 1280×800 | Multi-Path Registration (`/auth/register`) | CSP-compliant 3-tab onboarding (`Solo Educator`, `Register Institution`, `Join Institution`). |
| 14 | `14-super-admin-console.png` | 1280×800 | Super Admin Control Plane (`/super-admin`) | Platform governance table showing KYB verification status, subscription plans, and Real CBT eligibility gating. |
| 15 | `15-cbt-controller-roster.png` | 1280×800 | Exam Controller CBT Roster (`/controller/sessions/{id}`) | Paper-locked CBT session (`CBT101`), Q06 CSV dry-run import, and verified candidate Admit Codes (`ADM-CBT101-*`). |
| 16 | `16-cbt-5state-runner.png` | 1280×800 | NTA 5-State CBT Console (`/cbt/{code}/take`) | Live UTC server countdown, `Synced with server` autosave indicator, and 5-state NTA question palette (`Answered`, `Answered & Marked`, `Not Answered`, `Not Visited`). |
| 17 | `17-proctor-telemetry.png` | 1280×800 | Live Proctoring Console (`/proctor/sessions/{id}`) | Real-time candidate connection states (`ONLINE`, `SUBMITTED`, `NOT_STARTED`), anomaly flags (`copy_attempt`), and moderation actions. |
| 18 | `18-cbt-published-scorecard.png` | 1280×800 | Official Published Scorecard (`/cbt/{code}/result`) | Unlocked official CBT scorecard released by Exam Controller showing net marks with negative-marking deductions (`-0.25x`). |
| 19 | `19-diagnostic-report.png` | 1280×1811 | Assessment Diagnostic Report (`/sessions/{id}/diagnostics`) | Multi-level Pareto diagnostics (`<50%`/`50–74%`/`>=75%`) across Question Types, Topic Tags (`General` fallback), clickable cross-filter Student Matrix & CSV/PDF exports. |

---

## Automated Capture Script

All 19 screenshots are programmatically captured (`1280×800` viewport; `19-diagnostic-report.png` full-page at `1280×1811`) against an isolated temporary SQLite database without altering `backend/quiz_system.db`:

```powershell
.\venv\Scripts\python.exe scripts/capture_screenshots.py
```
