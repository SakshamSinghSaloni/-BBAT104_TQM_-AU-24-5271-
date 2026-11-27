# Application Screenshots & Visual Evidence Catalog

This directory contains high-resolution (1280×800) UI screenshots captured from live runs of the Online Quiz Assessment System. They serve as empirical visual evidence for **Quality Goal Q06 (Reduce Duplicate Entries)**, course evaluation rubrics, and the user manual.

---

## Screenshot Inventory

| # | Filename | Dimensions | Workflow / Component | Description & Verification Evidence |
|---|---|---|---|---|
| 01 | `01-landing-page.png` | 1280×800 | Dual-Portal Landing (`/`) | Public landing page displaying dual entry routes: Instructor Portal (secure login) and Student Portal (PIN join). Highlights Q06 4-tier defense architecture. |
| 02 | `02-instructor-login.png` | 1280×800 | Authentication (`/auth/login`) | Instructor login interface with email/password validation, CSRF/session security, and error handling. |
| 03 | `03-dashboard.png` | 1280×800 | Instructor Dashboard (`/dashboard`) | Instructor management hub featuring real-time metric cards (Total Quizzes, Questions, Active Sessions, Total Participants) and quick-action toolbars. |
| 04 | `04-quiz-library.png` | 1280×800 | Quiz Management (`/quizzes`) | Quiz library view displaying created assessments, question counts, active session controls, and Search-Before-Add title collision safeguards. |
| 05 | `05-question-editor.png` | 1280×800 | Question Authoring (`/quizzes/{id}/questions`) | Full question authoring interface supporting Multiple Choice (MCQ), True/False, and Short Answer question types with dynamic option builders and validation. |
| 06 | `06-session-launch.png` | 1280×800 | Session Launch & Admin (`/sessions/{id}/results`) | Active test session dashboard displaying the generated 6-character room PIN, real-time participant monitor, and live session status indicators. |
| 07 | `07-student-join.png` | 1280×800 | Student Join (`/join`) | Zero-friction student join portal requiring only PIN, Name, and Roll Number. Pre-validates session status and enforces unique enrollment. |
| 08 | `08-take-quiz.png` | 1280×800 | Assessment Engine (`/session/{code}/take`) | Student assessment interface presenting sequential questions, clear response radios/inputs, and progress tracking. |
| 09 | `09-poka-yoke-modal.png` | 1280×800 | Mistake-Proofing (`/session/{code}/take`) | Tier 4 Poka-Yoke confirmation modal preventing accidental or unconfirmed final submission. |
| 10 | `10-scorecard.png` | 1280×800 | Student Scorecard (`/session/{code}/results`) | Instant post-submission results showing final score, percentage, question-by-question review, and correct answer breakdowns. |
| 11 | `11-leaderboard.png` | 1280×800 | Session Analytics (`/sessions/{id}/results`) | Instructor analytics suite displaying live participant leaderboards, submission timestamps, and item-wise accuracy metrics. |
| 12 | `12-duplicate-rejection.png` | 1280×800 | Q06 Collision Defense | Visual evidence of Tier 2 & Tier 3 duplicate rejection (HTTP 409 Conflict alert banner) when attempting a duplicate submission or duplicate participant join. |

---

## Automated Capture Script

All screenshots were programmatically captured at standardized viewport dimensions (`1280×800`) using Playwright against an active local server instance.

```bash
# To regenerate all screenshots:
python scripts/capture_screenshots.py
```
