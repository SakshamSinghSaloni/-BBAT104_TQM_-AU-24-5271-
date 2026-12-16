# Database Design

**Project:** Online Quiz System — Q06: Reduce Duplicate Entries  
**Version:** 3.1 (16 ORM Tables, 13 Alembic Migrations, Multi-Tenant SaaS, INR Billing, Multi-Answer Short Answer, Diagnostic Topic Tags & PostgreSQL `func.lower()` Parity)  
**Date:** 2026-12-16  
**Persistence Engine:** SQLAlchemy 2.0 ORM (PostgreSQL Production / SQLite Development & Test)  
**Migrations:** Alembic (`alembic/versions/` — 13 revisions applied; head `f4a9c2e81b15`, zero `COLLATE NOCASE`)  

---

## 1. Entity-Relationship Diagram

```mermaid
erDiagram
    INSTITUTION {
        integer id PK "Auto-increment"
        string name "NOT NULL"
        string canonical_name "NOT NULL, UNIQUE"
        string slug "NOT NULL, UNIQUE"
        string official_domain "Nullable, UNIQUE"
        string inst_type "NOT NULL, default 'school'"
        string join_code "Nullable, UNIQUE"
        string verification_status "NOT NULL, default 'pending'"
    }

    USER {
        integer id PK "Auto-increment"
        string email "NOT NULL, UNIQUE"
        string password_hash "NOT NULL, bcrypt"
        string name "NOT NULL"
        string role "NOT NULL, default 'teacher'"
        string platform_role "NOT NULL, default 'user'"
        integer login_count "NOT NULL, default 0"
        string created_at "NOT NULL, ISO 8601"
    }

    INSTITUTION_MEMBERSHIP {
        integer id PK "Auto-increment"
        integer user_id FK "NOT NULL -> User.id"
        integer institution_id FK "NOT NULL -> Institution.id"
        string role "NOT NULL, default 'instructor'"
        string status "NOT NULL, default 'active'"
    }

    INSTITUTION_INVITE {
        integer id PK "Auto-increment"
        integer institution_id FK "NOT NULL -> Institution.id"
        string email "NOT NULL"
        string intended_role "NOT NULL, default 'instructor'"
        string token_hash "NOT NULL, UNIQUE"
        string expires_at "NOT NULL, ISO 8601"
    }

    SUBSCRIPTION_PLAN {
        integer id PK "Auto-increment"
        string code "NOT NULL, UNIQUE"
        string name "NOT NULL"
        string currency "NOT NULL, default 'INR'"
        integer price_monthly_cents "NOT NULL, default 0"
        boolean allow_cbt_mode "NOT NULL, default False"
        boolean allow_proctoring "NOT NULL, default False"
    }

    SUBSCRIPTION {
        integer id PK "Auto-increment"
        integer institution_id FK "UNIQUE -> Institution.id"
        integer plan_id FK "NOT NULL -> SubscriptionPlan.id"
        string status "NOT NULL, default 'trialing'"
    }

    AUDIT_LOG {
        integer id PK "Auto-increment"
        integer actor_user_id FK "Nullable -> User.id"
        integer institution_id FK "Nullable -> Institution.id"
        string action "NOT NULL"
        string idempotency_key "Nullable, UNIQUE"
    }

    QUIZ {
        integer id PK "Auto-increment"
        string title "NOT NULL, func.lower() UNIQUE per institution"
        string description "Nullable"
        string mode "NOT NULL, default 'class_test'"
        integer institution_id FK "Nullable -> Institution.id (CASCADE)"
        integer creator_id FK "Nullable -> User.id (SET NULL)"
        string created_at "NOT NULL, ISO 8601"
        string updated_at "NOT NULL, ISO 8601"
    }

    QUESTION {
        integer id PK "Auto-increment"
        integer quiz_id FK "NOT NULL -> Quiz.id"
        string question_text "NOT NULL, func.lower() UNIQUE per quiz"
        string question_type "NOT NULL, default 'mcq'"
        string topic "Nullable concept tag for diagnostic grouping"
        string options_json "JSON array for MCQ/T-F options"
        string correct_answer "NOT NULL"
        string accepted_answers_json "Nullable JSON aliases for short_answer"
        integer points "NOT NULL, default 1"
        integer order_index "NOT NULL, default 0"
        string created_at "NOT NULL, ISO 8601"
    }

    SESSION {
        integer id PK "Auto-increment"
        integer quiz_id FK "NOT NULL -> Quiz.id"
        string session_code "NOT NULL, UNIQUE"
        string status "NOT NULL: active/scheduled/ended"
        string started_at "NOT NULL, ISO 8601"
        string ended_at "Nullable"
    }

    CBT_EXAM_CONFIG {
        integer id PK "Auto-increment"
        integer session_id FK "UNIQUE -> Session.id"
        integer duration_minutes "NOT NULL, default 60"
        float negative_marking_ratio "NOT NULL, default 0.0"
        boolean paper_locked "NOT NULL, default True"
        boolean results_published "NOT NULL, default False"
    }

    CBT_REGISTRATION {
        integer id PK "Auto-increment"
        integer session_id FK "NOT NULL -> Session.id"
        integer institution_id FK "NOT NULL -> Institution.id"
        integer user_id FK "NOT NULL -> User.id"
        string roll_number "NOT NULL"
        string admit_code "NOT NULL, UNIQUE"
    }

    PARTICIPANT {
        integer id PK "Auto-increment"
        integer session_id FK "NOT NULL -> Session.id"
        integer user_id FK "Nullable -> User.id (SET NULL)"
        string student_name "NOT NULL"
        string student_identifier "NOT NULL"
        string joined_at "NOT NULL, ISO 8601"
        string game_state_json "Nullable JSON (Learning Mode)"
        string server_deadline_utc "Nullable ISO 8601 (Real CBT)"
        string attempt_status "NOT NULL, default 'active'"
        integer time_extension_minutes "NOT NULL, default 0"
    }

    SUBMISSION {
        integer id PK "Auto-increment"
        integer participant_id FK "NOT NULL -> Participant.id"
        integer question_id FK "NOT NULL -> Question.id"
        string answer_text "NOT NULL"
        integer is_correct "0 or 1, Nullable"
        float points_awarded "NOT NULL, default 0.0"
        string submitted_at "NOT NULL, ISO 8601"
    }

    CBT_RESPONSE {
        integer id PK "Auto-increment"
        integer participant_id FK "NOT NULL -> Participant.id"
        integer question_id FK "NOT NULL -> Question.id"
        string selected_answer "Nullable"
        string palette_state "NOT NULL, default 'not_visited'"
        integer time_spent_sec "NOT NULL, default 0"
    }

    PROCTOR_EVENT {
        integer id PK "Auto-increment"
        integer session_id FK "NOT NULL -> Session.id"
        integer participant_id FK "NOT NULL -> Participant.id"
        string event_type "NOT NULL"
        string occurred_at "NOT NULL, ISO 8601"
    }

    INSTITUTION ||--o{ INSTITUTION_MEMBERSHIP : "has members"
    INSTITUTION ||--o{ INSTITUTION_INVITE : "issues invites"
    INSTITUTION ||--|| SUBSCRIPTION : "subscribes"
    SUBSCRIPTION_PLAN ||--o{ SUBSCRIPTION : "defines limits"
    INSTITUTION ||--o{ QUIZ : "owns"
    INSTITUTION ||--o{ AUDIT_LOG : "scoped audit"
    USER ||--o{ INSTITUTION_MEMBERSHIP : "belongs to"
    USER ||--o{ QUIZ : "authors"
    USER ||--o{ CBT_REGISTRATION : "registered as"
    QUIZ ||--o{ QUESTION : "contains"
    QUIZ ||--o{ SESSION : "has sessions"
    SESSION ||--o| CBT_EXAM_CONFIG : "configured by"
    SESSION ||--o{ CBT_REGISTRATION : "rosters"
    SESSION ||--o{ PARTICIPANT : "joined by"
    SESSION ||--o{ PROCTOR_EVENT : "monitors"
    PARTICIPANT ||--o{ SUBMISSION : "submits"
    PARTICIPANT ||--o{ CBT_RESPONSE : "autosaves"
    PARTICIPANT ||--o{ PROCTOR_EVENT : "emits"
    QUESTION ||--o{ SUBMISSION : "answered in"
    QUESTION ||--o{ CBT_RESPONSE : "drafted in"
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
| `role` | VARCHAR(20) | NOT NULL, DEFAULT `'teacher'` | Account role (`'teacher'`, `'cbt_candidate'`, etc.) |
| `platform_role` | VARCHAR(20) | NOT NULL, DEFAULT `'user'` (`server_default='user'`) | Global platform role (`'user'` or `'super_admin'`) |
| `login_count` | INTEGER | NOT NULL, DEFAULT `0` (`server_default='0'`) | Tracks credential logins for onboarding vs. returning greeting (`DEF-010`) |
| `created_at` | VARCHAR(50) | NOT NULL | ISO 8601 UTC timestamp |

**Index:** `ix_users_email` (UNIQUE).

---

### 2.2 `quizzes`

| Column | Type | Constraints | Notes |
|--------|------|-------------|-------|
| `id` | INTEGER | PRIMARY KEY AUTOINCREMENT | Unique quiz identifier |
| `title` | VARCHAR(200) | NOT NULL, INDEX, tenant `func.lower()` UNIQUE | Tenant-scoped case-insensitive quiz title preventing duplicate quiz entries (Q06 / `DEF-013` / PG Parity) |
| `description` | TEXT | NULLABLE | Optional quiz instructions/description |
| `mode` | VARCHAR(20) | NOT NULL, DEFAULT `'class_test'` | Operational delivery mode: `'learning'`, `'class_test'` (legacy `'assessment'` aliases here), or `'cbt'` |
| `institution_id` | INTEGER | NULLABLE, FK $\rightarrow$ `institutions(id)` `ON DELETE CASCADE`, INDEX | Owning tenant workspace for multi-institutional isolation |
| `creator_id` | INTEGER | NULLABLE, FK $\rightarrow$ `users(id)` `ON DELETE SET NULL`, INDEX | Owning instructor account for multi-instructor data isolation (`DEF-011`) |
| `created_at` | VARCHAR(50) | NOT NULL | ISO 8601 UTC timestamp |
| `updated_at` | VARCHAR(50) | NOT NULL | ISO 8601 UTC timestamp, updated on modification |

**Indices & Constraints:** `ix_quizzes_title` (non-unique index), `ix_quizzes_institution_id`, `ix_quizzes_creator_id`, `uq_institution_quiz_title` (`institution_id`, `title`), partial `uq_unscoped_quiz_title`, and functional case-insensitive indexes `uq_institution_quiz_title_ci` & `uq_unscoped_quiz_title_ci`.

---

### 2.3 `questions`

| Column | Type | Constraints | Notes |
|--------|------|-------------|-------|
| `id` | INTEGER | PRIMARY KEY AUTOINCREMENT | Unique question identifier |
| `quiz_id` | INTEGER | NOT NULL, FK $\rightarrow$ `quizzes(id)` `ON DELETE CASCADE`, INDEX | Parent quiz reference |
| `question_text` | TEXT | NOT NULL, `func.lower()` UNIQUE per quiz | Prompt of the assessment item (case-insensitive functional unique index `uq_quiz_question_text_ci`) |
| `question_type` | VARCHAR(50) | NOT NULL, DEFAULT `'mcq'` | `'mcq'`, `'true_false'`, or `'short_answer'` |
| `topic` | VARCHAR(100) | NULLABLE | Optional topic/concept tag grouped in Assessment Diagnostic Reports (defaults to `'General'`) |
| `options_json` | TEXT | NULLABLE | JSON array string, e.g. `["Option A", "Option B"]` |
| `correct_answer` | VARCHAR(500) | NOT NULL | Primary canonical answer string evaluated by `GradingService` |
| `accepted_answers_json` | TEXT | NULLABLE | JSON array of additional normalized accepted answers (up to 10) for `short_answer` |
| `points` | INTEGER | NOT NULL, DEFAULT `1` | Point weight awarded for correct response |
| `order_index` | INTEGER | NOT NULL, DEFAULT `0` | Display sequence in quiz |
| `created_at` | VARCHAR(50) | NOT NULL | ISO 8601 UTC timestamp |

**Index:** `ix_questions_quiz_id`  
**Uniqueness Constraints:** `uq_quiz_question_text` on `(quiz_id, question_text)` and case-insensitive functional unique index `uq_quiz_question_text_ci` on `(quiz_id, func.lower(question_text))` — prevents inserting duplicate question prompts into the same quiz (Q06).

---

### 2.4 `sessions`

| Column | Type | Constraints | Notes |
|--------|------|-------------|-------|
| `id` | INTEGER | PRIMARY KEY AUTOINCREMENT | Unique session identifier |
| `quiz_id` | INTEGER | NOT NULL, FK $\rightarrow$ `quizzes(id)` `ON DELETE CASCADE`, INDEX | Target quiz being administered |
| `session_code` | VARCHAR(50) | NOT NULL, UNIQUE, INDEX | Unique 6-character join code (e.g. `TQM101`, omits `0, O, 1, I`) |
| `status` | VARCHAR(20) | NOT NULL, DEFAULT `'active'` | `'active'`, `'scheduled'` (Real CBT), or `'ended'` |
| `started_at` | VARCHAR(50) | NOT NULL | ISO 8601 UTC timestamp |
| `ended_at` | VARCHAR(50) | NULLABLE | Timestamp when session was terminated |

**Indices:** `ix_sessions_quiz_id`, `ix_sessions_session_code` (UNIQUE).

---

### 2.5 `participants`

| Column | Type | Constraints | Notes |
|--------|------|-------------|-------|
| `id` | INTEGER | PRIMARY KEY AUTOINCREMENT | Unique participant record |
| `session_id` | INTEGER | NOT NULL, FK $\rightarrow$ `sessions(id)` `ON DELETE CASCADE`, INDEX | Associated assessment session |
| `user_id` | INTEGER | NULLABLE, FK $\rightarrow$ `users(id)` `ON DELETE SET NULL`, INDEX | Linked candidate `User` ID for verified Real CBT attempts |
| `student_name` | VARCHAR(200) | NOT NULL | Student's full name |
| `student_identifier` | VARCHAR(100) | NOT NULL | Uppercased roll number / Student ID |
| `joined_at` | VARCHAR(50) | NOT NULL | ISO 8601 UTC timestamp |
| `game_state_json` | TEXT | NULLABLE, DEFAULT `None` | Serialized Learning Mode state (`streak`, `peak_streak`, `total_powerups_awarded`, `powerups_used_count`, `retries_count`, `inventory`, `history_awarded`, `missed_questions`, `active_effects`, `questions_answered_count`). Remains `NULL` in non-learning modes. |
| `server_deadline_utc` | VARCHAR(50) | NULLABLE | Authoritative CBT expiry timestamp |
| `last_heartbeat_at` | VARCHAR(50) | NULLABLE | Last live CBT heartbeat timestamp |
| `attempt_status` | VARCHAR(30) | NOT NULL, DEFAULT `'active'` (`server_default='active'`) | CBT lifecycle state (`'active'`, `'submitted'`, `'force_submitted'`) |
| `time_extension_minutes` | INTEGER | NOT NULL, DEFAULT `0` (`server_default='0'`) | Audited extra minutes granted by Proctor |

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
| `points_awarded` | FLOAT | NOT NULL, DEFAULT `0.0` | Points earned (supports Double Surge 2× in Learning Mode and negative marking like `-0.25` in CBT) |
| `submitted_at` | VARCHAR(50) | NOT NULL | ISO 8601 UTC timestamp |

**Indices:** `ix_submissions_participant_id`, `ix_submissions_question_id`  
**Composite Unique Constraint:** `uq_participant_question` on `(participant_id, question_id)` — strictly prevents duplicate submissions for the same question by the same participant (Q06). Learning Mode *Second Chance* retries perform an in-place SQL `UPDATE` on the existing row rather than inserting a duplicate row.

### 2.7–2.16 Multi-Tenant SaaS & Real CBT Tables (`backend/db_models.py`)

| Table | Key Columns | Foreign Keys | Q06 Uniqueness / Indexes |
| :--- | :--- | :--- | :--- |
| **`institutions`** | `id`, `name`, `canonical_name`, `slug`, `official_domain`, `inst_type`, `join_code`, `verification_status`, `created_at`, `updated_at` | — | `canonical_name` UNIQUE, `slug` UNIQUE, `official_domain` UNIQUE (nullable), `join_code` UNIQUE (nullable) |
| **`institution_memberships`** | `id`, `user_id`, `institution_id`, `role`, `status`, `invited_by_user_id`, `created_at`, `updated_at` | `user_id` $\rightarrow$ `users(id)` `CASCADE`, `institution_id` $\rightarrow$ `institutions(id)` `CASCADE`, `invited_by_user_id` $\rightarrow$ `users(id)` `SET NULL` | `uq_user_institution_membership` (`user_id`, `institution_id`) |
| **`institution_invites`** | `id`, `institution_id`, `email`, `intended_role`, `token_hash`, `invited_by_user_id`, `expires_at`, `accepted_at`, `created_at` | `institution_id` $\rightarrow$ `institutions(id)` `CASCADE`, `invited_by_user_id` $\rightarrow$ `users(id)` `SET NULL` | `uq_institution_invite_email` (`institution_id`, `email`), `token_hash` UNIQUE |
| **`subscription_plans`** | `id`, `code`, `name`, `currency` (`'INR'`), `price_monthly_cents`, `max_instructors`, `max_quizzes`, `max_concurrent_candidates`, `allow_cbt_mode`, `allow_proctoring`, `created_at` | — | `ix_subscription_plans_code` (`code` UNIQUE) |
| **`subscriptions`** | `id`, `institution_id`, `plan_id`, `status`, `starts_at`, `ends_at`, `external_billing_ref`, `updated_at` | `institution_id` $\rightarrow$ `institutions(id)` `CASCADE`, `plan_id` $\rightarrow$ `subscription_plans(id)` `RESTRICT` | `ix_subscriptions_institution_id` (`institution_id` UNIQUE) |
| **`audit_logs`** | `id`, `actor_user_id`, `institution_id`, `action`, `target_type`, `target_id`, `idempotency_key`, `details_json`, `created_at` | `actor_user_id` $\rightarrow$ `users(id)` `SET NULL`, `institution_id` $\rightarrow$ `institutions(id)` `CASCADE` | `ix_audit_logs_idempotency_key` (`idempotency_key` UNIQUE nullable) |
| **`cbt_exam_configs`** | `id`, `session_id`, `scheduled_start_utc`, `scheduled_end_utc`, `duration_minutes`, `late_join_cutoff_minutes`, `negative_marking_ratio`, `paper_locked`, `open_registration_enabled`, `results_published`, `approved_by_controller_id`, `published_at`, `created_at`, `updated_at` | `session_id` $\rightarrow$ `sessions(id)` `CASCADE`, `approved_by_controller_id` $\rightarrow$ `users(id)` `SET NULL` | `ix_cbt_exam_configs_session_id` (`session_id` UNIQUE) |
| **`cbt_registrations`** | `id`, `session_id`, `institution_id`, `user_id`, `roll_number`, `admit_code`, `eligibility_status`, `created_at`, `updated_at` | `session_id` $\rightarrow$ `sessions(id)` `CASCADE`, `institution_id` $\rightarrow$ `institutions(id)` `CASCADE`, `user_id` $\rightarrow$ `users(id)` `CASCADE` | `uq_cbt_session_user`, `uq_cbt_session_roll`, `ix_cbt_registrations_admit_code` (`admit_code` UNIQUE) |
| **`cbt_responses`** | `id`, `participant_id`, `question_id`, `selected_answer`, `palette_state`, `time_spent_sec`, `updated_at` | `participant_id` $\rightarrow$ `participants(id)` `CASCADE`, `question_id` $\rightarrow$ `questions(id)` `CASCADE` | `uq_cbt_participant_question` (`participant_id`, `question_id`) |
| **`proctor_events`** | `id`, `session_id`, `participant_id`, `event_type`, `details_json`, `occurred_at` | `session_id` $\rightarrow$ `sessions(id)` `CASCADE`, `participant_id` $\rightarrow$ `participants(id)` `CASCADE` | `ix_proctor_events_session_id`, `ix_proctor_events_participant_id`, `ix_proctor_events_event_type`, `ix_proctor_events_occurred_at` |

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
| **Tier 1 (Storage)** | Primary, Unique & Functional Keys | `ix_users_email`, `uq_institution_quiz_title_ci`, `uq_unscoped_quiz_title_ci`, `ix_sessions_session_code`, `uq_quiz_question_text_ci`, `uq_session_participant`, `uq_participant_question`, `uq_user_institution_membership`, `uq_institution_invite_email`, `ix_audit_logs_idempotency_key`, `uq_cbt_session_user`, `uq_cbt_session_roll`, `uq_cbt_participant_question`. |
| **Tier 2 (Schema/Validation)** | Pydantic Models | Multi-whitespace collapsing (`" ".join(v.split())`), trimmed non-empty strings, bounds validation, MCQ option inclusion checks in `backend/models.py`. |
| **Tier 3 (Service Layer)** | Search-Before-Add | Explicit canonical pre-insert queries (`find_by_title`, `find_duplicate_in_quiz`, `get_by_email`, `get_participant_by_session_and_identifier`) raising HTTP `409 Conflict` prior to `INSERT`. |
| **Tier 4 (Presentation)** | Poka-Yoke Dialogs & Locks | Modal confirmation dialogs (`_confirm_modal.html`) and double-submit button disabling in `frontend/static/js/app.js`. |

---

## 5. Migration Management with Alembic

Database schema evolution is tracked under `alembic/versions/` across **13 sequential revisions**:

| Revision ID | File | Schema Changes Applied |
| :--- | :--- | :--- |
| `5280994aae39` | `5280994aae39_initial_schema_with_users.py` | Initial creation of `users`, `quizzes`, `questions`, `sessions`, `participants`, `submissions` and core Q06 unique constraints. |
| `2cb33e28f368` | `2cb33e28f368_add_quiz_mode_and_game_state.py` | Added `quizzes.mode` (`VARCHAR(20)`, default `'assessment'`) and `participants.game_state_json` (`TEXT`). |
| `fdc637787403` | `fdc637787403_add_login_count_and_creator_id.py` | Added `users.login_count` (`INTEGER`, default `0`) and `quizzes.creator_id` FK (`ON DELETE SET NULL`) + index (`DEF-010`, `DEF-011`). |
| `c4fb143acc99` | `c4fb143acc99_add_nocase_collation_to_titles.py` | Applied initial case-insensitive uniqueness (`DEF-013`; later generalized for PG in `#10`). |
| `e7a19c4d8b10` | `e7a19c4d8b10_split_assessment_into_three_quiz_modes.py` | Split `assessment` into `class_test` alongside `learning` & `cbt`. |
| `f3b8c9e21a04` | `f3b8c9e21a04_add_multi_institutional_tenancy_and_rbac.py` | Added `institutions`, `institution_memberships`, `institution_invites` & `quizzes.institution_id`. |
| `a9d4e2f7c801` | `a9d4e2f7c801_add_subscriptions_quotas_and_audit_logs.py` | Added `subscription_plans`, `subscriptions`, `audit_logs` & `users.platform_role`. |
| `c1f8a3d5b209` | `c1f8a3d5b209_add_cbt_exam_configs_and_registrations.py` | Added `cbt_exam_configs` (`paper_locked`, UTC windows) & `cbt_registrations` (Admit Codes). |
| `d4e7f1b8c302` | `d4e7f1b8c302_add_cbt_runner_and_responses.py` | Added `cbt_responses` (`uq_cbt_participant_question`) & extended `participants` timer/status fields. |
| `e9a1c4f2b805` | `e9a1c4f2b805_add_proctor_events_and_pg_parity.py` | Added `proctor_events`, `results_published`, replaced `COLLATE NOCASE` with `func.lower()` PG/SQLite parity indexes. |
| `b7f2d1e4c903` | `b7f2d1e4c903_add_inr_currency_and_pricing_tiers.py` | Added `subscription_plans.currency` (ISO 4217 `'INR'`) and migrated catalog plan minor units to INR paise (`₹0`–`₹19,999`). |
| `d8a4c2f9e107` | `d8a4c2f9e107_add_question_accepted_answers.py` | Added nullable `questions.accepted_answers_json` (`TEXT`) supporting up to 10 normalized aliases on `short_answer` questions. |
| `f4a9c2e81b15` | `f4a9c2e81b15_add_question_topic.py` | Added nullable `questions.topic` (`VARCHAR(100)`) enabling Topic/Concept Pareto diagnostic breakdowns across Classroom, Learning & CBT. |

### 5.1 `v3.0` SaaS & CBT Tables Summary (Tables `7`–`16`)
- **`institutions`, `institution_memberships`, `institution_invites`:** Canonical org dedupe (`canonical_name`, `join_code`), KYB `verification_status`, token-rotating invites, and multi-org RBAC (`institution_admin`, `instructor`, `exam_controller`, `proctor`).
- **`subscription_plans`, `subscriptions`, `audit_logs`:** Commercial quotas (`currency`, `price_monthly_cents` integer minor units/paise, `max_instructors`, `max_quizzes`, `max_concurrent_candidates`, `allow_cbt_mode`, `allow_proctoring`), webhook idempotency (`ix_audit_logs_idempotency_key`), and tamper-evident Super Admin / Proctor audit logs.
- **`cbt_exam_configs`, `cbt_registrations`, `cbt_responses`, `proctor_events`:** Real CBT UTC schedules, negative marking, paper lock, delayed publish, verified Admit Codes, idempotent 5-state autosave drafts, and live telemetry events.

- **Configuration:** `alembic.ini` / `alembic/env.py` configured with `render_as_batch=True` to support SQLite constraint and column alterations cleanly.
- **Execution Command:** `alembic upgrade head`
