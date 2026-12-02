# Database Design

**Project:** Online Quiz System — Q06: Reduce Duplicate Entries  
**Version:** 3.0 (Synchronized with Dual Modes, Creator Isolation, Login Onboarding & NOCASE Collations)  
**Date:** 2026-12-02  
**Persistence Engine:** SQLAlchemy 2.0 ORM (PostgreSQL Production / SQLite Development & Test)  
**Migrations:** Alembic (`alembic/versions/` — 4 revisions applied)  

---

## 1. Entity-Relationship Diagram

```mermaid
erDiagram
    USER {
        integer id PK "Auto-increment"
        string email "NOT NULL, UNIQUE"
        string password_hash "NOT NULL, bcrypt"
        string name "NOT NULL"
        string role "NOT NULL, default 'teacher'"
        integer login_count "NOT NULL, default 0"
        string created_at "NOT NULL, ISO 8601"
    }

    QUIZ {
        integer id PK "Auto-increment"
        string title "NOT NULL, UNIQUE, COLLATE NOCASE"
        string description "Nullable"
        string mode "NOT NULL, default 'assessment'"
        integer creator_id FK "Nullable -> User.id (ON DELETE SET NULL)"
        string created_at "NOT NULL, ISO 8601"
        string updated_at "NOT NULL, ISO 8601"
    }

    QUESTION {
        integer id PK "Auto-increment"
        integer quiz_id FK "NOT NULL -> Quiz.id"
        string question_text "NOT NULL, COLLATE NOCASE"
        string question_type "NOT NULL, default 'mcq'"
        string options_json "JSON array for MCQ/T-F options"
        string correct_answer "NOT NULL"
        integer points "NOT NULL, default 1"
        integer order_index "NOT NULL, default 0"
        string created_at "NOT NULL, ISO 8601"
    }

    SESSION {
        integer id PK "Auto-increment"
        integer quiz_id FK "NOT NULL -> Quiz.id"
        string session_code "NOT NULL, UNIQUE"
        string status "NOT NULL: active/ended"
        string started_at "NOT NULL, ISO 8601"
        string ended_at "Nullable"
    }

    PARTICIPANT {
        integer id PK "Auto-increment"
        integer session_id FK "NOT NULL -> Session.id"
        string student_name "NOT NULL"
        string student_identifier "NOT NULL"
        string joined_at "NOT NULL, ISO 8601"
        string game_state_json "Nullable JSON (Learning Mode)"
    }

    SUBMISSION {
        integer id PK "Auto-increment"
        integer participant_id FK "NOT NULL -> Participant.id"
        integer question_id FK "NOT NULL -> Question.id"
        string answer_text "NOT NULL"
        integer is_correct "0 or 1, Nullable"
        integer points_awarded "NOT NULL, default 0"
        string submitted_at "NOT NULL, ISO 8601"
    }

    USER ||--o{ QUIZ : "authors"
    QUIZ ||--o{ QUESTION : "contains"
    QUIZ ||--o{ SESSION : "has sessions"
    SESSION ||--o{ PARTICIPANT : "joined by"
    PARTICIPANT ||--o{ SUBMISSION : "submits"
    QUESTION ||--o{ SUBMISSION : "answered in"
```

---

## 2. Table Definitions (`backend/db_models.py`)

### 2.1 `users` (Instructor Authentication & Identity)

| Column | Type | Constraints | Notes |
|--------|------|-------------|-------|
| `id` | INTEGER | PRIMARY KEY AUTOINCREMENT | Unique user identifier |
| `email` | VARCHAR(255) | NOT NULL, UNIQUE, INDEX | Login email address |
| `password_hash` | VARCHAR(255) | NOT NULL | One-way salted hash (`bcrypt`) |
| `name` | VARCHAR(200) | NOT NULL | Display name of the instructor |
| `role` | VARCHAR(20) | NOT NULL, DEFAULT `'teacher'` | Account role (`'teacher'`) |
| `login_count` | INTEGER | NOT NULL, DEFAULT `0` (`server_default='0'`) | Tracks credential logins for onboarding vs. returning greeting (`DEF-010`) |
| `created_at` | VARCHAR(50) | NOT NULL | ISO 8601 UTC timestamp |

**Index:** `ix_users_email` (UNIQUE).

---

### 2.2 `quizzes`

| Column | Type | Constraints | Notes |
|--------|------|-------------|-------|
| `id` | INTEGER | PRIMARY KEY AUTOINCREMENT | Unique quiz identifier |
| `title` | VARCHAR(200) | NOT NULL, UNIQUE, INDEX, `COLLATE NOCASE` | Globally unique case-insensitive quiz title preventing duplicate quiz entries (Q06 / `DEF-013`) |
| `description` | TEXT | NULLABLE | Optional quiz instructions/description |
| `mode` | VARCHAR(20) | NOT NULL, DEFAULT `'assessment'` | Operational delivery mode: `'assessment'` (summative) or `'learning'` (gamified interactive) |
| `creator_id` | INTEGER | NULLABLE, FK $\rightarrow$ `users(id)` `ON DELETE SET NULL`, INDEX | Owning instructor account for multi-instructor data isolation (`DEF-011`) |
| `created_at` | VARCHAR(50) | NOT NULL | ISO 8601 UTC timestamp |
| `updated_at` | VARCHAR(50) | NOT NULL | ISO 8601 UTC timestamp, updated on modification |

**Indices & FKs:** `ix_quizzes_title` (UNIQUE), `ix_quizzes_creator_id`, `fk_quizzes_creator_id_users`.

---

### 2.3 `questions`

| Column | Type | Constraints | Notes |
|--------|------|-------------|-------|
| `id` | INTEGER | PRIMARY KEY AUTOINCREMENT | Unique question identifier |
| `quiz_id` | INTEGER | NOT NULL, FK $\rightarrow$ `quizzes(id)` `ON DELETE CASCADE`, INDEX | Parent quiz reference |
| `question_text` | TEXT | NOT NULL, `COLLATE NOCASE` | Prompt of the assessment item (case-insensitive collation `DEF-013`) |
| `question_type` | VARCHAR(50) | NOT NULL, DEFAULT `'mcq'` | `'mcq'`, `'true_false'`, or `'short_answer'` |
| `options_json` | TEXT | NULLABLE | JSON array string, e.g. `["Option A", "Option B"]` |
| `correct_answer` | VARCHAR(500) | NOT NULL | Canonical answer string evaluated by `GradingService` |
| `points` | INTEGER | NOT NULL, DEFAULT `1` | Point weight awarded for correct response |
| `order_index` | INTEGER | NOT NULL, DEFAULT `0` | Display sequence in quiz |
| `created_at` | VARCHAR(50) | NOT NULL | ISO 8601 UTC timestamp |

**Index:** `ix_questions_quiz_id`  
**Composite Unique Constraint:** `uq_quiz_question_text` on `(quiz_id, question_text)` — prevents inserting duplicate question prompts into the same quiz (Q06).

---

### 2.4 `sessions`

| Column | Type | Constraints | Notes |
|--------|------|-------------|-------|
| `id` | INTEGER | PRIMARY KEY AUTOINCREMENT | Unique session identifier |
| `quiz_id` | INTEGER | NOT NULL, FK $\rightarrow$ `quizzes(id)` `ON DELETE CASCADE`, INDEX | Target quiz being administered |
| `session_code` | VARCHAR(50) | NOT NULL, UNIQUE, INDEX | Unique 6-character join code (e.g. `TQM101`, omits `0, O, 1, I`) |
| `status` | VARCHAR(20) | NOT NULL, DEFAULT `'active'` | `'active'` or `'ended'` |
| `started_at` | VARCHAR(50) | NOT NULL | ISO 8601 UTC timestamp |
| `ended_at` | VARCHAR(50) | NULLABLE | Timestamp when session was terminated |

**Indices:** `ix_sessions_quiz_id`, `ix_sessions_session_code` (UNIQUE).

---

### 2.5 `participants`

| Column | Type | Constraints | Notes |
|--------|------|-------------|-------|
| `id` | INTEGER | PRIMARY KEY AUTOINCREMENT | Unique participant record |
| `session_id` | INTEGER | NOT NULL, FK $\rightarrow$ `sessions(id)` `ON DELETE CASCADE`, INDEX | Associated assessment session |
| `student_name` | VARCHAR(200) | NOT NULL | Student's full name |
| `student_identifier` | VARCHAR(100) | NOT NULL | Uppercased roll number / Student ID |
| `joined_at` | VARCHAR(50) | NOT NULL | ISO 8601 UTC timestamp |
| `game_state_json` | TEXT | NULLABLE, DEFAULT `None` | Serialized Learning Mode state (`streak`, `peak_streak`, `total_powerups_awarded`, `powerups_used_count`, `retries_count`, `inventory`, `history_awarded`, `missed_questions`, `active_effects`, `questions_answered_count`). Remains `NULL` in Assessment Mode. |

> [!NOTE]
> **Design Rationale (`game_state_json`):** Ephemeral per-session game state is stored in JSON rather than extra child tables so transient learning mechanics do not bloat relational joins, while the authoritative Q06 constraint remains strictly enforced at the DB level on `submissions(participant_id, question_id)`.

**Index:** `ix_participants_session_id`  
**Composite Unique Constraint:** `uq_session_participant` on `(session_id, student_identifier)` — guarantees a student cannot join the same session twice (Q06).

---

### 2.6 `submissions`

| Column | Type | Constraints | Notes |
|--------|------|-------------|-------|
| `id` | INTEGER | PRIMARY KEY AUTOINCREMENT | Unique submission record |
| `participant_id` | INTEGER | NOT NULL, FK $\rightarrow$ `participants(id)` `ON DELETE CASCADE`, INDEX | Associated student participant |
| `question_id` | INTEGER | NOT NULL, FK $\rightarrow$ `questions(id)` `ON DELETE CASCADE`, INDEX | Target question |
| `answer_text` | TEXT | NOT NULL | Student's submitted response |
| `is_correct` | INTEGER | NULLABLE | `0` = incorrect, `1` = correct |
| `points_awarded` | INTEGER | NOT NULL, DEFAULT `0` | Points earned (supports Double Surge 2× in Learning Mode) |
| `submitted_at` | VARCHAR(50) | NOT NULL | ISO 8601 UTC timestamp |

**Indices:** `ix_submissions_participant_id`, `ix_submissions_question_id`  
**Composite Unique Constraint:** `uq_participant_question` on `(participant_id, question_id)` — strictly prevents duplicate submissions for the same question by the same participant (Q06). Learning Mode *Second Chance* retries perform an in-place SQL `UPDATE` on the existing row rather than inserting a duplicate row.

---

## 3. Relational Cascading Rules

| Parent Record Deleted | Cascade Effect on Dependents |
|----------------------|------------------------------|
| **User** | Referenced `quizzes.creator_id` set to `NULL` (`ON DELETE SET NULL`) so historical quiz records remain intact |
| **Quiz** | Cascades delete to all child `questions` and child `sessions` (and downstream `participants` / `submissions`) |
| **Session** | Cascades delete to all child `participants` and their `submissions` |
| **Question** | Cascades delete to all child `submissions` referencing that question |
| **Participant** | Cascades delete to all child `submissions` by that participant |

*Implementation:* Configured at both ORM level (`cascade="all, delete-orphan"`) and DDL level (`ondelete="CASCADE"` / `ondelete="SET NULL"`). In SQLite environments, `PRAGMA foreign_keys = ON` and WAL journaling mode are automatically activated on connection via SQLAlchemy event hooks (`backend/database.py`).

---

## 4. Q06 Anti-Duplicate Defense Architecture

| Tier | Quality Defense Layer | Database / Persist Implementation |
|------|-----------------------|-----------------------------------|
| **Tier 1 (Storage)** | Primary, Unique & Collation Keys | `ix_quizzes_title` (`COLLATE NOCASE`), `ix_users_email`, `ix_sessions_session_code`, `uq_quiz_question_text` (`COLLATE NOCASE`), `uq_session_participant`, `uq_participant_question`. |
| **Tier 2 (Schema/Validation)** | Pydantic Models | Multi-whitespace collapsing (`" ".join(v.split())`), trimmed non-empty strings, bounds validation, MCQ option inclusion checks in `backend/models.py`. |
| **Tier 3 (Service Layer)** | Search-Before-Add | Explicit canonical pre-insert queries (`find_by_title`, `find_duplicate_in_quiz`, `get_by_email`, `get_participant_by_session_and_identifier`) raising HTTP `409 Conflict` prior to `INSERT`. |
| **Tier 4 (Presentation)** | Poka-Yoke Dialogs & Locks | Modal confirmation dialogs (`_confirm_modal.html`) and double-submit button disabling in `frontend/static/js/app.js`. |

---

## 5. Migration Management with Alembic

Database schema evolution is tracked under `alembic/versions/` across **4 sequential revisions**:

| Revision ID | File | Schema Changes Applied |
| :--- | :--- | :--- |
| `5280994aae39` | `5280994aae39_initial_schema_with_users.py` | Initial creation of `users`, `quizzes`, `questions`, `sessions`, `participants`, `submissions` and core Q06 unique constraints. |
| `2cb33e28f368` | `2cb33e28f368_add_quiz_mode_and_game_state.py` | Added `quizzes.mode` (`VARCHAR(20)`, default `'assessment'`) and `participants.game_state_json` (`TEXT`). |
| `fdc637787403` | `fdc637787403_add_login_count_and_creator_id.py` | Added `users.login_count` (`INTEGER`, default `0`) and `quizzes.creator_id` FK (`ON DELETE SET NULL`) + index (`DEF-010`, `DEF-011`). |
| `c4fb143acc99` | `c4fb143acc99_add_nocase_collation_to_titles.py` | Applied `COLLATE NOCASE` to `quizzes.title` and `questions.question_text` (`DEF-013`). |

- **Configuration:** `alembic.ini` / `alembic/env.py` configured with `render_as_batch=True` to support SQLite constraint and column alterations cleanly.
- **Execution Command:** `alembic upgrade head`
