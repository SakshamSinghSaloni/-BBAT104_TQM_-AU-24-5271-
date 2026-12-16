# QuizzUp v3.0 — Multi-Institutional SaaS & Real CBT Implementation Roadmap

**Project:** Online Quiz System (**QuizzUp**)  
**Baseline Release:** `v2.0` (Commit `684a0ec` — 99 automated tests, 26 manual checks, 4 Alembic migrations, 6 ORM entities)  
**Quality Goal:** **Q06 — Reduce Duplicate Entries**  
**Roadmap Status:** **Phases 0–6 & `v3.1` Enhancements Completed & Verified (`QuizzUp v3.1` Release)**  
**Date:** 2026-12-16  

---

## 1. Locked Architectural Decisions

The following product and scope decisions are finalized prior to implementation:

1. **Three-Mode Quiz Architecture (`learning`, `class_test`, `cbt`):**
   - **`learning` (Learning Mode):** Frictionless 6-char PIN join (no account required), Roll No. confirmation pop-up modal, instant feedback, streaks, capped powerups (`MAX_POWERUPS = 3`), and Spaced Second Chance recovery.
   - **`class_test` (Class / Unit Test Mode):** Frictionless 6-char PIN join (no account required), Roll No. confirmation pop-up modal, summative single-attempt grading, zero powerups/retries (`HTTP 403`).
   - **`cbt` (Real CBT Assessment Mode):** Verified candidate authentication / Admit Card roster, authoritative server timer, NTA-style 5-state question palette, continuous autosave + disconnect resume, live browser-telemetry proctoring console, Exam Controller sign-off, and delayed official result publication.
2. **Solo Educators & Multi-Institutional Onboarding (`v3.0`):**
   - `/auth/register` provides three explicit paths: **Register as an Institution** (creates organization + trial subscription + `Institution Admin`), **Join Existing Institution** (tokenized invite or join code + Admin approval), and **Solo Educator / Tutor** (provisions a single-seat `inst_type="solo"` workspace behind the scenes so all multi-tenant queries remain uniformly `institution_id`-scoped).
3. **Browser-Telemetry Proctoring Scope (`v3.0`):**
   - Phase 6 implements **non-invasive browser telemetry proctoring** (fullscreen exit, tab-blur, copy attempt, connection heartbeat, live Proctor console, audited time extension, force-submit).
   - **Deferred Beyond `v3.0`:** Hardware webcam snapshots, microphone monitoring, and WebRTC live video streaming remain out of scope for `v3.0`.

---

## 2. Roadmap Flow & Phase Dependencies

```mermaid
flowchart LR
    P0["Phase 0: Spec-First Docs\n(Roadmap, Stakeholders, SRS)"] --> P1["Phase 1: 3-Mode Split\n& Roll No. Confirm Modal"]
    P1 --> P2["Phase 2: Multi-Tenant Orgs,\nSolo Tutor & Membership RBAC"]
    P2 --> P3["Phase 3: Subscriptions,\nQuotas & Super Admin"]
    P2 --> P4["Phase 4: CBT Roster,\nScheduling & Paper Lock"]
    P3 --> P4
    P4 --> P5["Phase 5: Real CBT Runner\n(Timer, 5-State Palette, Autosave)"]
    P5 --> P6["Phase 6: Proctor Console,\nController Publish & Prod Hardening"]
```

---

## 3. Stakeholder-to-Module & Phase Allocation (`v3.0`)

| Stakeholder ID | Role | Primary Ownership Scope | Modules | Target Phases |
| :--- | :--- | :--- | :--- | :--- |
| **SH-07** | **Super Software Admin** | Institution KYB verification, plan overrides, billing audits, tenant suspension | `M10` | Phase 2, Phase 3, Phase 6 |
| **SH-08** | **Institution Admin** | Institute onboarding, canonical org uniqueness, staff invites/approvals, billing quotas | `M09`, `M10`, `M11` | Phase 2, Phase 3, Phase 4 |
| **SH-09** | **Exam Controller** | CBT time windows, question paper locking, CSV roster Q06 import, delayed result release | `M11`, `M13` | Phase 4, Phase 5, Phase 6 |
| **SH-01** | **Teacher / Instructor** *(incl. Solo Tutors)* | Quiz & question authoring (`learning`, `class_test`, draft `cbt`), live class monitoring | `M01`–`M06`, `M09` | Phase 1, Phase 2, Phase 4 |
| **SH-10** | **Proctor / Invigilator** | Live CBT candidate telemetry grid, warnings, audited time extensions, force-submits | `M13` | Phase 2, Phase 6 |
| **SH-02** | **Learner / Class Student** (`learning` / `class_test`) | Frictionless PIN join, Roll No. confirmation modal, interactive learning or clean class test | `M03`–`M05` | Phase 1 |
| **SH-11** | **CBT Candidate** (`cbt`) | Verified exam login, server timer, 5-state palette, disconnect resume, delayed scorecards | `M11`, `M12` | Phase 4, Phase 5, Phase 6 |
| **SH-12** | **Billing / Finance Ops** | Subscription tier rules, plan lifecycle state machine, idempotent payment webhooks | `M10` | Phase 3 |
| **SH-03** / **SH-05** / **SH-06** | **QA / Engineering / Platform Ops** | Spec traceability, FMEA/Q06 audits, PostgreSQL collation parity, CI verification | `M07`, `M08`, All | Phase 0 – Phase 6 |

---

## 4. Phased Implementation Plan

### Phase 0 — Spec-First Governance & Documentation Baseline *(Current Phase)*
- **Scope:** Author [`docs/roadmap-v3.md`](roadmap-v3.md) and synchronize Planned (`v3.0`) specifications cleanly alongside Implemented (`v2.0`) baselines in [`docs/stakeholders.md`](stakeholders.md), [`docs/voice-of-stakeholder.md`](voice-of-stakeholder.md), [`docs/scope.md`](scope.md), and [`docs/SRS.md`](SRS.md).
- **Exit Criteria:** Cross-document links verified; clear separation between live `v2.0` and planned `v3.0` behavior; zero codebase mutations.

### Phase 1 — Three-Mode Classification & Frictionless Join Poka-Yoke
- **Alembic Migration #5:** Expand `Quiz.mode` (`learning`, `class_test`, `cbt`), backfill legacy `"assessment"` rows to `"class_test"`, and preserve `"assessment"` as a backward-compatible Pydantic input alias mapped to `"class_test"`.
- **Core Changes:**
  - `backend/models.py`, `backend/db_models.py`, `backend/services/quiz_service.py`, `backend/services/session_service.py`, `backend/services/game_service.py`: Enforce `learning`-only powerups (`HTTP 403` for `class_test` & `cbt`), and temporarily gate live `cbt` session launch until Phases 4–5 complete.
  - `frontend/templates/student/join.html` & `frontend/static/js/app.js`: Add Poka-Yoke **Roll Number & Name Confirmation Pop-up Modal** on `/join` before submitting ephemeral joins.
  - Update quiz authoring/badge templates (`quizzes/list.html`, `dashboard.html`).
- **Exit Criteria:** 99+ automated tests pass (`assessment` alias + `class_test` guards + Roll No. modal DOM contracts).

### Phase 2 — Multi-Institutional Tenancy, Solo Tutors & Membership RBAC
- **Alembic Migration #6:**
  - Create `institutions` (`canonical_name` UNIQUE, `slug` UNIQUE, `official_domain`, `inst_type`: `school|university|coaching|corporate|solo`, `verification_status`).
  - Create `institution_memberships` (`user_id`, `institution_id`, `role`, `status`, `UNIQUE(user_id, institution_id)`).
  - Create `institution_invites` (`institution_id`, `email`, `intended_role`, `token_hash` UNIQUE, `expires_at`, active invite Q06 token rotation).
  - Add `users.platform_role` (`user|super_admin`).
  - Scope `quizzes` to `institution_id` (backfill existing quizzes to legacy migration org) and convert global `quizzes.title` `UNIQUE` into tenant-scoped `UNIQUE(institution_id, title)`.
- **Core Changes:**
  - `/auth/register-institution` (atomic org + trial sub + `institution_admin`), `/auth/register-solo` (1-seat `inst_type="solo"` tenant), `/auth/accept-invite`, `/auth/join-institution`.
  - Q06 Search-Before-Add on normalized institute names and verified corporate/edu domains (excluding free consumer domains like `gmail.com`).
  - Update `backend/middleware/auth.py` cookies/tokens with active `institution_id`, add workspace switcher, and enforce FastAPI `require_roles(...)` dependencies across endpoints.
- **Exit Criteria:** Multi-tenant isolation suite passes (`403/404` across orgs), duplicate institute/invite tests pass, role escalation blocked.

### Phase 3 — Subscription Plans, Quotas & Super Admin Control Plane
- **Alembic Migration #7:**
  - Create `subscription_plans` (`free_trial|starter|pro|enterprise`, seat/quiz/concurrency limits, feature flags `allow_cbt_mode`, `allow_proctoring`).
  - Create `subscriptions` (`institution_id`, `plan_id`, `status`, period dates, `external_billing_ref`).
  - Create `audit_logs` (`actor_user_id`, `institution_id`, `action`, `target_type`, `target_id`, `idempotency_key` UNIQUE nullable, `details_json`, `created_at`).
- **Core Changes:**
  - `PlanQuotaService` enforcing instructor seat caps, quiz caps, candidate concurrency, and institution `verification_status == "verified"` before `cbt` launch (`learning`/`class_test` immediately available on trial).
  - `/super-admin` control plane (`platform_role == "super_admin"` only, CLI-seeded) for KYB institution approvals, suspensions, plan overrides, and idempotent billing hooks.
  - `/institution/billing` quota meters & plan view for `Institution Admin`.
- **Exit Criteria:** Hard cap enforcement tests, KYB gating tests for CBT, webhook idempotency tests, `/super-admin` RBAC tests pass.

### Phase 4 — Real CBT Candidate Roster, Scheduling & Paper Locking
- **Alembic Migration #8:**
  - Create `cbt_exam_configs` (`session_id` UNIQUE FK, `scheduled_start_utc`, `scheduled_end_utc`, `duration_minutes`, `late_join_cutoff_minutes`, `negative_marking_ratio`, `paper_locked`, `results_published`, `approved_by_controller_id`, `published_at`).
  - Create `cbt_registrations` (`session_id`, `institution_id`, `user_id`, `roll_number`, `admit_code` UNIQUE, `eligibility_status`, `UNIQUE(session_id, user_id)`, `UNIQUE(session_id, roll_number)`).
- **Core Changes:**
  - Bulk CSV candidate import with pre-commit Q06 dry-run duplicate detector, candidate provisioning, and Admit Card generation.
  - Optional OTP-verified open registration window gated by Exam Controller lock.
  - `QuestionService` lock blocking edits/deletes on `paper_locked` CBT quizzes (`HTTP 409`).
- **Exit Criteria:** Duplicate CSV detection, paper-lock mutation rejection, unauthorized candidate block, and schedule window boundary tests pass.

### Phase 5 — Real CBT Exam Runner Engine (Timer, 5-State Palette, Autosave & Resume)
- **Alembic Migration #9:**
  - Extend `participants` with `user_id`, `server_deadline_utc`, `last_heartbeat_at`, `attempt_status`.
  - Create `cbt_responses` (`participant_id`, `question_id`, `selected_answer`, `palette_state` ∈ `not_visited|not_answered|answered|marked_review|answered_marked_review`, `time_spent_sec`, `updated_at`, `UNIQUE(participant_id, question_id)`).
- **Core Changes:**
  - Server-authoritative timer + automatic deadline finalization even on browser closure.
  - NTA-style 5-state palette UI (`cbt_take.html` + CSP-compliant `app.js`) with `Save & Next`, `Clear Response`, `Mark for Review & Next`, direct question navigation, and pre-submit summary.
  - Continuous autosave (`PUT /api/cbt/sessions/{code}/response`) + seamless disconnect resume (exact timer & palette state restored; zero duplicate `Participant` rows).
  - `GradingService` negative marking + concealed post-submit state (`results_published == False` until Exam Controller release).
- **Exit Criteria:** Timer expiry auto-submit, disconnect/reload resume, concurrent autosave/double-submit idempotency, and negative marking tests pass.

### Phase 6 — Live Browser Proctoring Console, Controller Publish & Production Hardening
- **Alembic Migration #10:** Create `proctor_events` (`session_id`, `participant_id`, `event_type`, `details_json`, `occurred_at`).
- **Core Changes:**
  - Browser telemetry capture (`tab_blur`, `fullscreen_exit`, `copy_attempt`, heartbeat drop) + `/proctor/sessions/{id}` live console (`Issue Warning`, audited `Extend Time`, `Force Submit / Disqualify`).
  - `/controller/sessions/{id}` moderation & **Publish Official Results** Poka-Yoke release workflow + CSV/PDF grade exports.
  - **Cross-DB PostgreSQL Parity Fix:** Replace SQLite-specific `collation="NOCASE"` in [`backend/db_models.py`](../backend/db_models.py) with dialect-safe functional case-insensitive uniqueness (`func.lower()` / `CITEXT`) verified on both SQLite and PostgreSQL.
  - Auth/autosave rate limiting, strict production `SECRET_KEY` check, HTTP `Content-Security-Policy` headers, and updated TQM `v3.0` FMEA/Defect/QA verification suite.
- **Exit Criteria:** Full end-to-end CBT dress-rehearsal passing across SQLite & PostgreSQL, zero open critical defects, 100% QA suite passing.

### Post-Phase 6 (`v3.1`) Commercial Entitlements, Multi-Alias & Diagnostics Release
- **Alembic Migrations `#11`–`#13`:** Added `subscription_plans.currency` (`INR` `₹0`–`₹19,999`) + full-stack `allow_cbt_mode`/`allow_proctoring` entitlement gating (`HTTP 402`), `questions.accepted_answers_json` (up to `10` normalized `short_answer` aliases), and `questions.topic` (`<= 100` chars, `"General"` fallback) powering Student/Topic/Question-Type **Assessment Diagnostic Reports** + CSV/atomic-PDF exports (`152` pytest + `36` manual = `188/188` verified checks).
