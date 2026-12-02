# API Design Specification

**Project:** Online Quiz System (**QuizzUp**) — Q06: Reduce Duplicate Entries  
**Version:** 3.0 (Synchronized with Profile, Dual Assessment Modes, Game Engine & Health APIs)  
**Date:** 2026-12-02  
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

## 1. Authentication & Profile Endpoints (`/api/auth`)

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

---

## 2. Quiz Endpoints (`/api/quizzes`)

### `POST /api/quizzes` — Create Quiz
- **Purpose:** Create a new quiz entity in either `"assessment"` (default) or `"learning"` mode.
- **Payload:**
  ```json
  {
    "title": "TQM Fundamentals",
    "description": "Course Midterm",
    "mode": "assessment",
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
    "options": ["Reduce Defective Code", "Reduce Duplicate Entries", "Speed Up UI"],
    "correct_answer": "Reduce Duplicate Entries",
    "points": 1,
    "order_index": 0
  }
  ```
- **Q06 Defense:** Validates `2–6` MCQ options and inclusion of `correct_answer` (`422`); Search-Before-Add rejects canonical case-insensitive duplicate prompts within the same quiz (`409 Conflict`).
- **Response:** `201 Created` with `QuestionResponse`.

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

## 6. Living Documentation

Interactive API explorers are served directly from the running backend:
- **Swagger UI:** `http://127.0.0.1:8000/docs`
- **ReDoc:** `http://127.0.0.1:8000/redoc`
