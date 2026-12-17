# API Design Specification

**Project:** Online Quiz System (**QuizzUp**) — Q06: Reduce Duplicate Entries  
**Version:** 3.1 (Synchronized with Multi-Tenant SaaS, INR Billing, Real CBT, Multi-Alias Short Answer, Assessment Diagnostics & Health APIs)  
**Date:** 2026-12-16  
**Base URL:** `http://127.0.0.1:8000`  
**Authentication:** Signed HTTP-Only Session Cookie (`quiz_session`) via `itsdangerous` / FastAPI dependency  

---

## 0. Health & Observability Endpoints

### `GET /health` & `GET /api/health` — Readiness Probe
- **Purpose:** Operational health probe verifying ASGI service responsiveness.
- **Response:** `200 OK`
  ```json
  {
    "status": "healthy",
    "service": "Online Quiz System Unified Web Platform",
    "documentation": "/docs"
  }
  ```

---

## 1. Authentication, Profile & Workspace Endpoints (`/api/auth`)

### `POST /api/auth/register` — Register Teacher
- **Purpose:** Create an instructor account (`role="teacher"`, initial `login_count=0`).
- **Payload:** `{"name": "Prof. Smith", "email": "smith@univ.edu", "password": "securepassword"}`
- **Q06 Defense:** Pre-add validation trims and validates email/name; Search-Before-Add rejects duplicate email addresses (`409 Conflict`).
- **Response:** `201 Created` with `UserResponse` (`id`, `email`, `name`, `role`, `login_count`, `created_at`) + sets HTTP-only session cookie.

### `POST /api/auth/login` — Login Teacher
- **Purpose:** Authenticate teacher using native `bcrypt` verification and increment `login_count`.
- **Payload:** `{"email": "smith@univ.edu", "password": "securepassword"}`
- **Response:** `200 OK` with `UserResponse` + sets HTTP-only session cookie.
- **Error:** `401 Unauthorized` on invalid credentials.

### `POST /api/auth/logout` — Logout
- **Purpose:** Clear session cookie (`path="/"`, `httponly=True`, `samesite="lax"`). Paired with HTML `Cache-Control: no-store` middleware (`DEF-020`).
- **Response:** `200 OK` (`{"message": "Successfully logged out."}`).

### `GET /api/auth/me` — Current User
- **Purpose:** Return currently authenticated instructor profile.
- **Response:** `200 OK` with `UserResponse`.

### `PUT /api/auth/profile` — Update Profile Name
- **Purpose:** Update authenticated instructor's display name (`1–100` chars).
- **Payload:** `{"name": "Prof. Alexander Bell"}`
- **Q06 Defense:** Tier 2 validator trims whitespace and rejects blank strings (`422 Unprocessable Entity`).
- **Response:** `200 OK` with updated `UserResponse`.
- **Errors:** `401 Unauthorized` if unauthenticated; `422 Unprocessable Entity` on invalid name.

### `PUT /api/auth/change-password` — Change Password
- **Purpose:** Update authenticated instructor's password.
- **Payload:** `{"current_password": "oldPassword123", "new_password": "newSecurePassword456"}`
- **Security Defense:** Verifies `current_password` with `bcrypt` before hashing and storing the new password ($\ge 6$ chars).
- **Response:** `200 OK` with `{"message": "Password updated successfully."}`.
- **Errors:** `401 Unauthorized` if current password is incorrect; `422 Unprocessable Entity` if new password fails length bounds.

### `POST /api/auth/switch-workspace` — Switch Active Tenant Workspace
- **Purpose:** Switch the signed HTTP-only cookie (`quiz_session`) between multiple approved `InstitutionMembership` workspaces or the user's Solo workspace without re-entering credentials.
- **Response:** `200 OK` updating the bound `institution_id` context.

---

## 2. Quiz Endpoints (`/api/quizzes`)

### `POST /api/quizzes` — Create Quiz
- **Purpose:** Create a new quiz entity in `"class_test"` (default), `"learning"`, or `"cbt"` mode (legacy `"assessment"` inputs normalize automatically to `"class_test"`; `"cbt"` requires an entitled `allow_cbt_mode` plan, returning `402` otherwise).
- **Payload:**
  ```json
  {
    "title": "TQM Fundamentals",
    "description": "Course Midterm",
    "mode": "class_test",
    "creator_id": 1
  }
  ```
- **Q06 Defense:** Collapses multi-whitespace via `" ".join(v.split())`, rejects whitespace-only titles (`422`), and rejects case-insensitive duplicate titles (`409 Conflict`).
- **Response:** `201 Created` with `QuizResponse` (`id`, `title`, `description`, `mode`, `creator_id`, `question_count`, `created_at`, `updated_at`).

### `GET /api/quizzes` — List Quizzes
- **Purpose:** Retrieve all quizzes with `mode`, `creator_id`, and `question_count`.
- **Response:** `200 OK` array of `QuizResponse`. *(Web SSR routes scope listings strictly by `current_user.id`.)*

### `GET /api/quizzes/{quiz_id}` — Get Quiz Details
- **Response:** `200 OK` with `QuizResponse`. `404 Not Found` if missing.

### `PUT /api/quizzes/{quiz_id}` — Update Quiz
- **Payload:** `{"title": "Updated Title", "description": "Optional", "mode": "learning"}`
- **Q06 Defense:** Canonicalizes title whitespace and rejects colliding titles (`409 Conflict`).

### `DELETE /api/quizzes/{quiz_id}` — Delete Quiz
- **Purpose:** Cascade deletes quiz, child questions, sessions, participants, and submissions (`ON DELETE CASCADE`).
- **Response:** `200 OK`

---

## 3. Question Endpoints (`/api/quizzes/{quiz_id}/questions` & `/api/questions`)

### `POST /api/quizzes/{quiz_id}/questions` — Add Question
- **Payload:**
  ```json
  {
    "question_text": "What is the primary goal of Q06?",
    "question_type": "mcq",
    "topic": "Quality Goals (Q06)",
    "options": ["Reduce Defective Code", "Reduce Duplicate Entries", "Speed Up UI"],
    "correct_answer": "Reduce Duplicate Entries",
    "accepted_answers": null,
    "points": 1,
    "order_index": 0
  }
  ```
- **Q06 & Schema Guards:** Validates `2–6` MCQ options and inclusion of `correct_answer` (`422`), normalizes optional `topic` (up to `100` chars) and `accepted_answers` aliases (up to `10` normalized unique variants on `short_answer`), and Search-Before-Add rejects canonical case-insensitive duplicate prompts within the same quiz (`409 Conflict`).
- **Response:** `201 Created` with `QuestionResponse` (including `topic` and `accepted_answers`).

### `GET /api/quizzes/{quiz_id}/questions` — List Questions
- **Response:** `200 OK` array of `QuestionResponse`.

### `GET /api/questions/{question_id}` — Get Question
- **Response:** `200 OK` with `QuestionResponse` (`404` if missing).

### `PUT /api/questions/{question_id}` — Update Question
- **Response:** `200 OK` with updated `QuestionResponse` (`409` on duplicate text or invalid MCQ key).

### `DELETE /api/questions/{question_id}` — Delete Question
- **Response:** `200 OK`

---

## 4. Session & Analytics Endpoints (`/api/sessions`)

### `POST /api/sessions` — Launch Session *(Authenticated)*
- **Purpose:** Instructor initiates a live assessment session.
- **Payload:** `{"quiz_id": 1}`
- **Response:** `201 Created` with generated 6-character collision-free `session_code` (omitting ambiguous `0, O, 1, I`).

### `GET /api/sessions` — List Sessions *(Authenticated)*
- **Purpose:** List live and past sessions (`participant_count`, `quiz_title`, `mode`, `status`).
- **Response:** `200 OK`

### `GET /api/sessions/{session_id}` — Session Metadata
- **Response:** `200 OK` with `SessionResponse`.

### `POST /api/sessions/{session_id}/end` — End Session *(Authenticated)*
- **Purpose:** Transition session to `status="ended"` and record `ended_at`. Blocks subsequent joins and submissions (`HTTP 400`).
- **Response:** `200 OK` with updated `SessionResponse`.

### `GET /api/sessions/{session_id}/results` — Live Session Analytics *(Authenticated)*
- **Purpose:** Aggregated analytics consumed both on SSR page load and by the 4-second client background polling monitor (`DEF-015`).
- **Response:** `200 OK` returning `session_code`, `status`, `quiz_mode`, `total_participants`, `total_submissions`, `max_score`, `average_score`, `highest_score`, `leaderboard` (including `peak_streak`, `powerups_used`, `retries`), and `question_stats`.

### `GET /api/sessions/{session_id}/diagnostics` — Classroom & Learning Assessment Diagnostic Report *(Authenticated)*
- **Purpose:** Computes multi-level diagnostic insights (`< 50%` Struggling, `50–74%` Developing, `>= 75%` Proficient) across Student, Topic (Pareto worst-first, untagged defaulting to `"General"`), and Question-Type (`MCQ`, `True / False`, `Short Answer`) breakdowns.
- **Query Params:** Optional `fmt=csv` (RFC-4180 multi-section CSV attachment) or `fmt=pdf` (block-paginated printable PDF attachment). Returns `400` on unsupported formats; `403` for cross-tenant requests.
- **Response:** `200 OK` JSON (`summary`, `question_type_diagnostics`, `topic_diagnostics`, `student_diagnostics`) or binary file attachment.

---

## 5. Student Assessment & Learning Mode Endpoints (`/api/sessions`)

### `POST /api/sessions/{session_code}/join` — Join Session
- **Purpose:** Ephemeral student enrollment (uppercases `student_identifier`).
- **Payload:** `{"student_name": "Alex Morgan", "student_identifier": "STU-1001"}`
- **Q06 Defense:** Rejects ended sessions (`400 Bad Request`) and duplicate roll numbers within the same session (`409 Conflict`).
- **Response:** `201 Created` with `ParticipantResponse`.

### `GET /api/sessions/{session_code}/questions` — Fetch Questions
- **Purpose:** Retrieve test items for an active session while strictly omitting `correct_answer` to prevent network-tab inspection.
- **Response:** `200 OK` array of sanitized question objects.

### `POST /api/sessions/{session_code}/submit` — Submit Assessment Batch
- **Purpose:** Grade all Assessment Mode responses in a single transaction (supports unanswered/skipped items per `DEF-017` scored at `0` pts).
- **Payload:**
  ```json
  {
    "participant_id": 1,
    "answers": [
      {"question_id": 1, "answer_text": "Reduce Duplicate Entries"}
    ]
  }
  ```
- **Q06 Defense:** Blocks closed sessions (`400`) and rejects repeat submissions from the same participant (`409 Conflict`).
- **Response:** `200 OK` with `StudentQuizResult` (`total_score`, `max_score`, `percentage`, itemized `details`).

### `POST /api/sessions/{session_code}/answer` — Real-Time Answer Evaluation *(Learning Mode)*
- **Purpose:** Grade an individual question interactively in Learning Mode, update consecutive streak counter, award non-repeating powerups at every 3-streak (up to `MAX_POWERUPS = 3`), or update an existing `Submission` row on a Spaced Second Chance retry (`is_retry=true`).
- **Payload:** `{"participant_id": 1, "question_id": 1, "answer_text": "...", "question_index": 0, "is_retry": false}`
- **Q06 Defense:** Retries execute SQL `UPDATE` on the existing `Submission` row (`uq_participant_question` stays intact with zero duplicate inserts).
- **Response:** `200 OK` JSON with correctness, points awarded, updated streak, unlocked powerup, and refreshed `game_state`.

### `POST /api/sessions/{session_code}/powerup` — Activate Powerup *(Learning Mode)*
- **Purpose:** Consume and activate `fifty_fifty`, `double_surge`, or `second_chance` from participant inventory.
- **Payload:** `{"participant_id": 1, "powerup": "fifty_fifty", "current_question_id": 1, "current_question_index": 0, "is_final_round": false}`
- **Guardrails:** Strictly rejected with `403 Forbidden` if quiz `mode != "learning"`; `second_chance` requires $\ge 3$ question cooldown gap (unless `is_final_round=true`), otherwise returns `400 Bad Request`.
- **Response:** `200 OK` JSON with effect payload (e.g., `eliminated_options`, `multiplier: 2`, or `retry_question` with `attempt=2` reshuffled options).

### `GET /api/sessions/{session_code}/game-status` — Fetch Learning Mode State
- **Purpose:** Retrieve current `streak`, `peak_streak`, `inventory`, `missed_questions_count`, `eligible_second_chance`, and active multipliers for a participant.
- **Response:** `200 OK` JSON game state summary.

*(Note: Web AJAX bridge endpoints are also served under `/session/{session_code}/answer`, `/session/{session_code}/powerup`, and `/session/{session_code}/game-status` via `frontend/routes/student_routes.py`.)*

---

## 6. Multi-Tenant Institution & RBAC Endpoints (`/api/institutions`)
- `POST /api/institutions/register` — Atomically create an `Institution` (with Q06 canonical name dedupe `409`), initial trial `Subscription`, and `institution_admin` membership.
- `POST /api/institutions/join-by-code` — Submit a join request using the tenant's Join Code (pending admin approval).
- `GET /api/institutions/invites/preview` & `POST /api/institutions/invites/accept` — Preview/accept tokenized staff invites without privilege escalation.
- `GET /api/institutions/current`, `GET /api/institutions/current/members`, `GET /api/institutions/current/pending-count`, `POST /api/institutions/current/invites`, `PUT /api/institutions/current/members/{membership_id}`, `DELETE /api/institutions/current/members/{membership_id}`, `POST /api/institutions/current/join-code/rotate` — Tenant member management, live pending badge count, member removal, and invite token rotation.
- `GET /api/institutions/current/subscription` & `POST /api/institutions/current/subscription/upgrade` — Plan quota status and upgrade actions.

---

## 7. INR Billing Plans, Quotas & Super Admin Endpoints (`/api/billing` & `/api/super-admin`)
- `GET /api/billing/plans` — Public/tenant catalog of `SubscriptionPlan` limits in INR (`free_trial`, `solo`, `starter`, `institutional_pro`, `enterprise`) with `currency`, `price_monthly_minor`, and localized `formatted_price` (`₹0`–`₹19,999`).
- **Entitlement Enforcement:** Non-CBT tiers (`free_trial`, `solo`, `starter`) block `POST/PUT /api/quizzes` with `mode="cbt"`, `/api/controller/cbt/*`, and `/api/proctor/*` (`HTTP 402 Payment Required`).
- `POST /api/billing/webhooks/payment` — Idempotent webhook handler guarded by `UNIQUE(audit_logs.idempotency_key)` preventing duplicate plan upgrades.
- `GET /api/super-admin/institutions`, `POST /api/super-admin/institutions/{institution_id}/verify`, `/status`, `/allocate-plan`, `GET /api/super-admin/audit-logs` — Out-of-band `super_admin` KYB verification (required for Real CBT), tenant suspension, plan overrides, and audit inspection.

---

## 8. Scheduled Real CBT, Proctoring & Controller Endpoints (`backend/api/cbt.py`)
- **Controller Scheduling & Roster:** `POST /api/controller/cbt/schedule`, `GET /api/controller/cbt/sessions`, `GET /api/controller/cbt/sessions/{session_id}`, `POST /api/controller/cbt/sessions/{session_id}/roster/import` (Q06 CSV dry-run duplicate check + atomic commit), `PUT /api/controller/cbt/sessions/{session_id}/registrations/{registration_id}`.
- **Candidate Check-In & 5-State CBT Runner:** `POST /api/cbt/sessions/{session_code}/register`, `GET /api/cbt/admit-cards/{admit_code}`, `POST /api/cbt/sessions/{session_code}/checkin`, `POST /api/cbt/sessions/{session_code}/start`, `GET /api/cbt/sessions/{session_code}/state`, `PUT /api/cbt/sessions/{session_code}/response` (`UPSERT` 5-state draft), `POST /api/cbt/sessions/{session_code}/heartbeat`, `POST /api/cbt/sessions/{session_code}/submit`, `GET /api/cbt/sessions/{session_code}/receipt`, `POST /api/cbt/sessions/{session_code}/telemetry`, `GET /api/cbt/sessions/{session_code}/result` (returns `403` until `results_published=True`).
- **Live Proctor Console & Official Release:** `GET /api/proctor/sessions/{session_id}`, `POST /api/proctor/sessions/{session_id}/participants/{participant_id}/warn`, `/extend-time`, `/force-submit` (mandatory `AuditLog` reason), `GET /api/controller/cbt/sessions/{session_id}/analytics`, `GET /api/controller/cbt/sessions/{session_id}/diagnostics` (JSON + `?fmt=csv|pdf` Student/Topic/Question-Type CBT diagnostic breakdown guarded by CBT plan entitlement `402` & role `403`), `POST /api/controller/cbt/sessions/{session_id}/publish`, `GET /api/controller/cbt/sessions/{session_id}/export` (`csv` or `pdf`).

---

## 9. Living Documentation

Interactive API explorers are served directly from the running backend:
- **Swagger UI:** `http://127.0.0.1:8000/docs`
- **ReDoc:** `http://127.0.0.1:8000/redoc`
