# Empirical Defect & Incident Register

**Project:** Online Quiz System — Quality-Engineered Multi-Tier Anti-Duplicate Architecture  
**Course:** BBAT104 — Fundamentals of Total Quality Management  
**Baseline:** Baseline No. 9 (Quality Goal Implementation)  
**Milestone:** Stage 7 — Test Results Recording & Defect Logging (Extended through Stage 9)  
**Standards Compliance:** IEEE 829 / ISO 9001 Defect Tracking Standard  
**Last Updated:** 2026-12-16  

---

## 1. Defect Management Overview

In accordance with Total Quality Management (TQM) principles and the Deming PDCA (Plan-Do-Check-Act) cycle, defect logging tracks software issues found during development and QA so engineering can run an **internal pre-release defect analysis** (6M Fishbone root-cause classification & 80/20 QA Pareto) prior to real-world campus deployment.

### 1.1 Defect Classification Scheme
- **Critical (P1):** System crash, authentication bypass, data loss, or complete blocker of primary user journey.
- **High (P2):** Core feature failure, validation bypass, unhandled 500 server error, or client-side submission block.
- **Medium (P3):** Incorrect UI state/counter, performance degradation, or test environment discrepancy.
- **Low (P4):** Minor visual misalignment, cosmetic label inconsistency, or non-blocking edge case.

### 1.2 Summary of Empirical Defects

| Defect ID | Severity | Stage Detected | Category | Description | Status |
| :---: | :---: | :---: | :---: | :--- | :---: |
| **DEF-001** | High | Stage 4 | Database | SQLite database locked under concurrent write transactions | **CLOSED** |
| **DEF-002** | Critical | Stage 5 | Security/Auth | Passlib `bcrypt.__about__` incompatibility crashing login | **CLOSED** |
| **DEF-003** | Critical | Stage 6 | Route Controller | Pydantic model object argument mismatch throwing 500 on quiz add | **CLOSED** |
| **DEF-004** | High | Stage 6 | Frontend / UX | Hidden HTML5 `required` attribute blocking True/False & Short Answer | **CLOSED** |
| **DEF-005** | Medium | Stage 6 | UI / Templating | Template key mismatch (`questions` vs `question_count`) showing 0 questions | **CLOSED** |
| **DEF-006** | High | Stage 6 | Validation | Unhandled Pydantic `ValidationError` leaking raw HTTP 500 | **CLOSED** |
| **DEF-007** | Medium | Stage 6 | Test Harness | Python 3.13 Windows asyncio loopback socketpair hanging in sandbox | **CLOSED** |
| **DEF-008** | High | Stage 6 | Repository | Missing `list_by_quiz_id` alias and dictionary key indexing mismatch | **CLOSED** |
| **DEF-009** | Medium | Post-Stage 8 | Frontend / Asset Pipeline | Static asset cache invalidation and stale script execution on profile toggle | **CLOSED** |
| **DEF-010** | Low | Stage 9 / Manual QA | UI / Templating Logic | Hardcoded "Welcome back" greeting on initial account registration | **CLOSED** |
| **DEF-011** | High | Stage 9 / Manual QA | Multi-Tenancy & Data Isolation | Unscoped cross-account quiz and live session visibility on instructor dashboard | **CLOSED** |
| **DEF-012** | High | Stage 9 / Manual QA | Domain Boundary & Aggregation | Cross-view metric discrepancy and unscoped profile stat aggregation | **CLOSED** |
| **DEF-013** | High | Stage 9 / Manual QA | Data Validation & Collation | Case-variant and multi-whitespace title collision bypass on quiz creation | **CLOSED** |
| **DEF-014** | Low | Stage 9 / Manual QA | Frontend / UX (Poka-Yoke) | Complete form state loss (cleared name) on duplicate student enrollment collision | **CLOSED** |
| **DEF-015** | Medium | Stage 9 / Manual QA | UI / Real-Time Client Synchronization | Static session analytics requiring manual browser refresh to detect participant joins and submissions | **CLOSED** |
| **DEF-016** | High | Stage 9 / Manual QA | Session Lifecycle & State Machine | Active student exam access and submission leak after session termination | **CLOSED** |
| **DEF-017** | Medium | Stage 9 / Manual QA | Frontend / UX & Psychometrics | Mandatory question answering via HTML5 required constraint blocking test submission with skipped items | **CLOSED** |
| **DEF-018** | Low | Stage 9 / Manual QA | UI / Student Feedback Ergonomics | Internal engine terminology ("spaced retrieval recovery") leaking into incorrect feedback banner | **CLOSED** |
| **DEF-019** | Medium | Stage 9 / Manual QA | Game Engine / Reward Distribution | Duplicate powerup drops across consecutive streaks (drawing with replacement) | **CLOSED** |
| **DEF-020** | Medium | Stage 9 / Manual QA | Security / Client Caching | Stale HTML document caching in browser bfcache leaking authenticated state after logout | **CLOSED** |
| **DEF-021** | Medium | Post-Stage 9 / Walkthrough QA | Multi-Tenancy & Entitlements | Non-CBT plan tiers exposed CBT Controller, Proctor Console, and `mode="cbt"` UI/routes instead of gating cleanly | **CLOSED** |
| **DEF-022** | Low | Post-Stage 9 / Walkthrough QA | Billing Localization & UI Ergonomics | Hardcoded USD currency in billing tiers, `/mo` price line-wrap, and raw Markdown backticks in controller page | **CLOSED** |
| **DEF-023** | Medium | Post-Stage 9 / Walkthrough QA | UI / Real-Time Synchronization & Ergonomics | Redundant user navbar pill, overlapping `Copied!` flash, duplicate active session launch affordance, and extra Learning Mode click | **CLOSED** |
| **DEF-024** | High | Post-Stage 9 / Walkthrough QA | Multi-Tenancy & Data Isolation | Static membership/workspace UI lacking live updates, member remove action, and working Solo/Join onboarding escape from `/auth/register` | **CLOSED** |
| **DEF-025** | Medium | Post-Stage 9 / Walkthrough QA | UI / Real-Time Synchronization & Ergonomics | Static CBT Controller/Proctor/Receipt screens requiring reload and Q4-to-Q1 `Save & Next` dead-end | **CLOSED** |
| **DEF-026** | Medium | Post-Stage 9 / Walkthrough QA | HTTP Caching, CSP & Security Headers | Global `STRICT_CSP_HEADER` blocking Swagger UI (`/docs`) and ReDoc (`/redoc`) CDN scripts and inline initializer | **CLOSED** |

---

## 2. Detailed Empirical Defect Records

```
================================================================================
DEFECT RECORD DEF-001
================================================================================
Title:          SQLite Multi-Connection Database Lock Under Fast Concurrency
Severity:       High (P2)
Category:       Persistence Layer & Concurrency
Stage Found:    Stage 4 (Database Upgrade)
Stage Resolved: Stage 4
Traceability:   NFR-PERF-01, VoS-10

Description:
During concurrent automated integration testing and rapid multi-session assessment
simulations, SQLite raised `sqlite3.OperationalError: database is locked`.

Root Cause (5-Whys):
1. Why did the database lock? Multiple connection handles attempted simultaneous write operations.
2. Why were multiple handles created? SQLAlchemy default engine created multi-connection pool on file DB.
3. Why did SQLite block writes? SQLite default file locking locks entire database during writes.
4. Root Cause: SQLite requires single-thread check bypass and explicit concurrency connection parameters
   when running multi-client asynchronous test harnesses.

Corrective Action / Resolution:
1. Configured SQLAlchemy engine with `connect_args={"check_same_thread": False}`.
2. For testing, adopted isolated `StaticPool` and SQLite memory/temp-file configurations.
3. Enabled WAL (Write-Ahead Logging) pragmas for production database connectivity.

Verification:
All 4 database integrity tests in `tests/test_database.py` pass without transaction deadlocks.
Status: CLOSED (Verified)
================================================================================
```

```
================================================================================
DEFECT RECORD DEF-002
================================================================================
Title:          Passlib `bcrypt.__about__` Incompatibility Crashing Authentication
Severity:       Critical (P1)
Category:       Security & Authentication Service
Stage Found:    Stage 5 (Modern Web App Pivot)
Stage Resolved: Stage 5
Traceability:   FR-AUTH-01, VoS-01

Description:
Upon invoking `AuthService.register_user` or `AuthService.authenticate_user`, the server
threw an uncaught `AttributeError: module 'bcrypt' has no attribute '__about__'`.

Root Cause (5-Whys):
1. Why did authentication fail? Passlib's bcrypt handler failed on module import.
2. Why did it fail on import? Passlib attempted to inspect `bcrypt.__about__.__version__`.
3. Why was `__about__` missing? Modern Bcrypt (versions 4.x/5.x) removed internal `__about__`.
4. Root Cause: Passlib 1.7.4 is unmaintained and incompatible with modern Bcrypt releases.

Corrective Action / Resolution:
1. Completely removed dependency on Passlib password context handlers.
2. Implemented direct, zero-dependency password hashing and verification using native `bcrypt`
   methods (`bcrypt.gensalt()`, `bcrypt.hashpw()`, `bcrypt.checkpw()`).

Verification:
All 8 authentication tests in `tests/test_auth.py` pass; teacher registration and login succeed.
Status: CLOSED (Verified)
================================================================================
```

```
================================================================================
DEFECT RECORD DEF-003
================================================================================
Title:          Pydantic Model Object Argument Mismatch Throwing 500 on Quiz Add
Severity:       Critical (P1)
Category:       Route Controller / Web Interface
Stage Found:    Stage 6 (Manual Test TC-MAN-04)
Stage Resolved: Stage 6
Traceability:   FR-QUIZ-01, VoS-04

Description:
When instructor submitted the "+ Add Quiz" form from `/quizzes`, the server responded
with `500 Internal Server Error` instead of creating the quiz. Server logs revealed:
`AttributeError: 'QuizCreate' object has no attribute 'strip'` at `quiz_repo.find_by_title`.

Root Cause (5-Whys):
1. Why did `find_by_title` throw AttributeError? `title.strip()` was called on a `QuizCreate` object.
2. Why was `title` a `QuizCreate` object? In `teacher_routes.py`, `quiz_service.create_quiz(quiz_in)`
   passed the model instance to the first positional argument `title`.
3. Why did `QuizService.create_quiz` expect a string? Service signature was `create_quiz(title: str, ...)`.
4. Root Cause: Parameter contract mismatch between web controller and business logic service.

Corrective Action / Resolution:
1. Updated `frontend/routes/teacher_routes.py` to unpack parameters:
   `quiz_service.create_quiz(title=quiz_in.title, description=quiz_in.description)`.
2. Hardened `QuizService.create_quiz` to be polymorphic: if a model object is passed, extract
   `title` and `description` attributes safely.
3. Guarded string check (`if not isinstance(title, str) and hasattr(title, "title")`) to prevent
   Python's built-in `str.title` method from causing collision.

Verification:
Automated test `test_create_quiz_web_form` and manual test `TC-MAN-04` pass 100%.
Status: CLOSED (Verified)
================================================================================
```

```
================================================================================
DEFECT RECORD DEF-004
================================================================================
Title:          Hidden HTML5 `required` Attribute Blocking Non-MCQ Question Submission
Severity:       High (P2)
Category:       Client-Side Form Validation / UX
Stage Found:    Stage 6 (Manual Test TC-MAN-06)
Stage Resolved: Stage 6
Traceability:   FR-QUES-01, VoS-06

Description:
When creating a question on `/quizzes/{id}/questions`, clicking "+ Add Question" worked for
MCQ questions, but was completely unresponsive when "True / False" or "Short Answer" was selected.

Root Cause (5-Whys):
1. Why was clicking the button unresponsive? The browser's native form submit event was cancelled.
2. Why did the browser cancel the submit? HTML5 constraint validation failed on invalid input fields.
3. Which fields failed? `mcq_option_1` and `mcq_option_2` had `required` attributes and were empty.
4. Why were they empty? The user was authoring a True/False or Short Answer question, so MCQ fields were hidden.
5. Why couldn't the browser report the error? Inputs were inside `display: none` container; browsers
   cannot focus hidden elements and silently abort form submission.
6. Root Cause: Hardcoded static `required` attributes in template on conditionally hidden DOM elements.

Corrective Action / Resolution:
1. Removed static `required` attribute from MCQ input markup in `quizzes/questions.html`.
2. Enhanced `initQuestionTypeSwitcher()` in `app.js` to dynamically toggle `disabled` and `required`:
   - When MCQ: options 1 & 2 are enabled and `required = true`.
   - When True/False: MCQ and Short Answer inputs are `disabled = true` and `required = false`.
   - When Short Answer: Short Answer input is enabled and `required = true`; others disabled.

Verification:
Automated test `test_add_question_web_form` and manual test `TC-MAN-06` pass 100% across all 3 types.
Status: CLOSED (Verified)
================================================================================
```

```
================================================================================
DEFECT RECORD DEF-005
================================================================================
Title:          Template Key Mismatch Causing Zero Question Count Display
Severity:       Medium (P3)
Category:       UI / Server-Side Templating
Stage Found:    Stage 6 (Manual Test Verification)
Stage Resolved: Stage 6
Traceability:   FR-STAT-01, VoS-17

Description:
In the Instructor Dashboard (`/dashboard`) and Quiz Library (`/quizzes`), quizzes with 3
successfully created questions rendered as `0 questions` in the table.

Root Cause (5-Whys):
1. Why did the table display 0 questions? Jinja2 rendered `{{ q.questions|length }}` as 0.
2. Why was `q.questions` length 0? In `QuizRepository._to_dict`, question count was stored
   under the key `"question_count"`, not `"questions"`.
3. Why did Jinja2 not throw an error? Jinja2 evaluates missing dictionary keys as `None`,
   and `None|length` defaults to `0`.
4. Root Cause: Contract divergence between repository dictionary key and template property lookup.

Corrective Action / Resolution:
1. Updated `frontend/templates/dashboard.html` to: `{{ q.question_count }} question{% if q.question_count != 1 %}s{% endif %}`.
2. Updated `frontend/templates/quizzes/list.html` to: `{{ q.question_count }} question{% if q.question_count != 1 %}s{% endif %} →`.
3. In `QuizRepository._to_dict`, added `"questions": [q.id for q in quiz.questions]` as a safe alias.

Verification:
Verified live at `/quizzes` and `/dashboard`: displays accurate count (`3 questions`).
Status: CLOSED (Verified)
================================================================================
```

```
================================================================================
DEFECT RECORD DEF-006
================================================================================
Title:          Unhandled Pydantic `ValidationError` Leaking Raw HTTP 500
Severity:       High (P2)
Category:       Error Handling & Poka-Yoke
Stage Found:    Stage 6 (Manual Test TC-MAN-04 Edge Case)
Stage Resolved: Stage 6
Traceability:   NFR-REL-01, VoS-04

Description:
Submitting blank or whitespace-only strings in HTML forms caused an unhandled internal server
error (HTTP 500) rather than a graceful user-facing danger alert banner.

Root Cause (5-Whys):
1. Why did the server return HTTP 500? An unhandled exception escaped the route handler.
2. What exception escaped? `pydantic.ValidationError`.
3. Why was it not caught? The route handler caught `except (HTTPException, ValueError) as e:`.
4. Why didn't `ValueError` catch it? In Pydantic V2, `@field_validator` exceptions are wrapped in
   `ValidationError`, which inherits directly from `Exception`, not `ValueError`.
5. Root Cause: Incomplete exception specification in web route controller blocks.

Corrective Action / Resolution:
1. Imported `pydantic.ValidationError` across `teacher_routes.py` and `auth_routes.py`.
2. Expanded exception handlers: `except (HTTPException, ValueError, ValidationError) as e:`.
3. Formatted validation error lists into clean, human-readable semicolon-delimited flash banners.

Verification:
Automated tests and manual submissions with whitespace titles display clean red alert banners.
Status: CLOSED (Verified)
================================================================================
```

```
================================================================================
DEFECT RECORD DEF-007
================================================================================
Title:          Python 3.13 Windows Asyncio Loopback Socketpair Hang in Sandbox
Severity:       Medium (P3)
Category:       Test Automation & Tooling Harness
Stage Found:    Stage 6 (Test Execution)
Stage Resolved: Stage 6
Traceability:   NFR-MAINT-01

Description:
Running `pytest tests/` inside the default restricted sandbox on Windows caused test processes
to hang indefinitely at the first TestClient invocation (`test_api_create_quiz_success`).

Root Cause (5-Whys):
1. Why did pytest hang? The TestClient was waiting indefinitely on an OS socket.
2. Why was a socket opened? Starlette/FastAPI `TestClient` uses `httpx`, which initializes an
   `asyncio.ProactorEventLoop` socketpair on Windows.
3. Why did the socketpair fail? The execution sandbox blocks Windows loopback network interfaces.
4. Root Cause: Windows Python 3.13 asyncio ProactorEventLoop requires local loopback socket permissions.

Corrective Action / Resolution:
1. Documented Windows sandbox loopback boundary in project guidelines.
2. Configured test runner to execute automated pytest commands with `BypassSandbox: true`.

Verification:
Test suite executes synchronously to completion with `BypassSandbox: true` (latest full regression: 99/99 passing).
Status: CLOSED (Verified)
================================================================================
```

```
================================================================================
DEFECT RECORD DEF-008
================================================================================
Title:          Missing Question Repository `list_by_quiz_id` Alias and Dictionary Mapping
Severity:       High (P2)
Category:       Data Access Layer & Repository Contract
Stage Found:    Stage 6 (Stage 6 Initial Integration)
Stage Resolved: Stage 6
Traceability:   FR-QUES-01, FR-SESS-01

Description:
Initial Stage 6 test run failed on 5 session tests with `AttributeError: 'QuestionRepository'
object has no attribute 'list_by_quiz_id'`. Subsequent execution failed with dictionary attribute
access errors (`q.id` on dict).

Root Cause (5-Whys):
1. Why did the service fail? `QuestionRepository` had named the method `list_by_quiz`.
2. Why did `q.id` fail? `QuestionRepository.list_by_quiz` returned converted dictionaries
   via `_to_dict`, but callers attempted ORM property access.
3. Root Cause: Inconsistent repository method naming and caller dictionary/object contract assumptions.

Corrective Action / Resolution:
1. Added method alias in `backend/repositories/question_repo.py`:
   `list_by_quiz_id = list_by_quiz`.
2. Updated `backend/services/session_service.py` and `frontend/routes/student_routes.py`
   to access question fields via dictionary indexing (`q["id"]`, `q["question_text"]`, `q["points"]`).

Verification:
All 10 session integration tests in `tests/test_sessions.py` pass cleanly.
Status: CLOSED (Verified)
================================================================================
```

```
================================================================================
DEFECT RECORD DEF-009
================================================================================
Title:          Static Asset Cache Invalidation & Stale Script Execution on Profile Toggle
Severity:       Medium (P3)
Category:       Frontend Asset Pipeline & Client Caching
Stage Found:    Post-Stage 8 (Teacher Profile Hardening)
Stage Resolved: Post-Stage 8
Traceability:   VoS-18, FR-15, NFR-REL-01

Description:
Upon navigating to `/profile`, clicking the "Update Profile & Security" button
did not expand the editing accordion.

Root Cause (5-Whys):
1. Why did the button do nothing? The click event listener was not attached to `#toggleProfileEditBtn`.
2. Why was the listener not attached? The browser executed an outdated, cached version of `app.js`.
3. Why did the browser execute the cached `app.js`? The `<script>` tag in `base.html` lacked a cache-busting query parameter.
4. Why did the hotfix fail architectural review? An emergency hotfix placed inline `onclick` handlers and duplicate `<script>` in `profile.html`, which violated CSP Level 3 and the DRY principle.
5. Root Cause: Lack of automated HTTP `Cache-Control` revalidation headers on static assets and absence of strict Separation of Concerns (SoC) enforcement.

Corrective Action / Resolution:
1. Architectural Refactor: Removed all inline `onclick` attributes and duplicate `<script>` blocks from `profile.html`, restoring pure semantic HTML.
2. Single Source of Truth: Centralized all DOM event delegation and AJAX form submissions exclusively within `frontend/static/js/app.js`.
3. Automated Asset Pipeline: Implemented FastAPI middleware adding `Cache-Control: no-cache, must-revalidate` for all `/static/` endpoints.
4. Security Hardening: Ensured full compliance with strict Content Security Policy (CSP Level 3).

Verification:
Static asset revalidation and strict CSP Level 3 compliance verified; all tests pass across subsequent 99-test full regression suite.
Status: CLOSED (Verified)
================================================================================
```

```
================================================================================
DEFECT RECORD DEF-010
================================================================================
Title:          Hardcoded "Welcome back" Greeting on Initial Account Registration
Severity:       Low (P4)
Category:       UI / Templating Logic
Stage Found:    Stage 9 (Manual QA Verification - TC-MAN-01)
Stage Resolved: Stage 9 (Pending Implementation)
Traceability:   TC-MAN-01, FR-AUTH-01, VoS-01

Description:
Upon successful registration of a new instructor account via `/auth/register`,
the redirected dashboard header displays "Welcome back, [Name]" instead of
the expected first-time greeting "Welcome, [Name]".

Root Cause (5-Whys):
1. Why did the dashboard greet a new instructor with "Welcome back"? The template string unconditionally prepended "back," to the user's name.
2. Why was it unconditional? `frontend/templates/dashboard.html` line 9 had `<p class="page-subtitle">Welcome back, <strong>{{ current_user.name }}</strong>...</p>` hardcoded.
3. Why was there no conditional? The controller and user entity did not track login lifecycle or first-time onboarding state.
4. Root Cause: Lack of first-time user onboarding tracking between registration redirect and dashboard rendering.

Corrective Action / Resolution:
1. Schema & User State: Added `login_count` column to `users` table (default 0 on registration, incremented on subsequent credential logins).
2. Template Logic: Updated `frontend/templates/dashboard.html` with conditional greeting:
   `{% if current_user.login_count == 0 or request.query_params.get('registered') %}Welcome,{% else %}Welcome back,{% endif %}`.
3. Web Auth Controller: Updated `post_login` to increment user `login_count`, and `post_register` to pass registration onboarding context.

Verification:
Manual test TC-MAN-01: New instructor registration renders "Welcome, [Name]"; subsequent logins render "Welcome back, [Name]". Automated in `test_registration_greeting_and_empty_dashboard_isolation` and `test_returning_instructor_login_greeting`.
Status: CLOSED (Verified)
================================================================================
```

```
================================================================================
DEFECT RECORD DEF-011
================================================================================
Title:          Unscoped Cross-Account Quiz & Live Session Visibility on Dashboard
Severity:       High (P2)
Category:       Multi-Tenancy & Data Isolation
Stage Found:    Stage 9 (Manual QA Verification - TC-MAN-01)
Stage Resolved: Stage 9
Traceability:   TC-MAN-01, FR-01, NFR-SEC-01, VoS-03

Description:
Upon registering a brand-new instructor account and landing on `/dashboard`, the
dashboard immediately displays active quizzes (2) and live sessions (3) with existing
student participants and submissions created by other instructors, rather than displaying
a clean zero state (0 quizzes, 0 active sessions, 0 participants, 0 submissions).

Root Cause (5-Whys):
1. Why did a new instructor see other instructors' quizzes and sessions? The dashboard query fetched all quizzes and sessions in the entire database.
2. Why did it fetch all records? `quiz_service.list_quizzes()` and `session_service.list_all_sessions()` executed unbounded `select(Quiz)` and `select(Session)`.
3. Why were queries unbounded by user? The `Quiz` model lacked a `creator_id` foreign key referencing `users.id`.
4. Why was `creator_id` missing? The initial single-tenant academic prototype assumed a unified instructor context without multi-instructor partitioning.
5. Root Cause: Absence of relational ownership scoping (`creator_id`) on the `Quiz` entity and missing instructor tenant filter in dashboard and library controllers.

Corrective Action / Resolution:
1. Schema Upgrade: Added `creator_id` foreign key to `Quiz` entity referencing `users.id` with `ondelete="SET NULL"`.
2. Alembic Migration: Generated migration `fdc637787403_add_login_count_and_creator_id.py` applying `creator_id` and `login_count` columns to SQLite schema.
3. Repository & Service Scoping: Added `creator_id` filtering to `QuizRepository.list_by_creator()` and `SessionRepository.list_sessions_by_creator()`.
4. Controller Partitioning: Scoped `dashboard_page` and `quizzes_page` in `frontend/routes/teacher_routes.py` to `current_user.id`.
5. Multi-Tenant Authorization: Guarded `/quizzes/{id}/delete`, `/quizzes/{id}/questions`, and `/quizzes/{id}/sessions` against unauthorized access by non-owner instructors (returning HTTP 403 Forbidden).
6. Automated Tests: Added multi-tenant isolation unit and integration tests verifying Instructor B cannot see or manipulate Instructor A's quizzes or sessions.

Verification:
Brand new instructor displays 0 quizzes, 0 active sessions, and empty state CTA in dashboard. All 87 automated tests pass (100%).
Status: CLOSED (Verified)
================================================================================
```

```
================================================================================
DEFECT RECORD DEF-012
================================================================================
Title:          Cross-View Metric Discrepancy & Unscoped Profile Stat Aggregation
Severity:       High (P2)
Category:       Domain Boundary & Multi-Tenant Aggregation
Stage Found:    Stage 9 (Manual QA Verification - TC-MAN-03)
Stage Resolved: Stage 9 (Pending Implementation)
Traceability:   TC-MAN-03, FR-15, VoS-18, NFR-REL-01, NFR-SEC-01

Description:
Upon navigating to `/profile` as newly registered instructor `Prof. Eleanor Vance`,
the "Teaching Activity & Impact" card displays 2 Quizzes Authored, 3 Active Sessions,
3 Students Enrolled, and 9 Assessments Graded, despite the Dashboard correctly
displaying a clean zero state (0 quizzes, 0 active sessions, 0 submissions).

Root Cause (5-Whys):
1. Why did the profile display 2 quizzes and 9 submissions for an instructor with no activity? The profile controller invoked `auth_service.get_teacher_activity_stats(current_user.id)`.
2. Why did `auth_service.get_teacher_activity_stats()` return global database records? The method accepted `user_id: int` but executed unconditional table counts (`self.db.query(Quiz).count()`, `self.db.query(Submission).count()`), completely ignoring `user_id`.
3. Why was this method located in `AuthService`? It was placed there as an ad-hoc shortcut during initial prototyping, violating the Single Responsibility Principle (SRP) and Separation of Concerns (SoC).
4. Why did Dashboard and Profile diverge? The absence of a Single Source of Truth (SSOT). The Dashboard calculated stats inline via loaded entities in `frontend/routes/teacher_routes.py`, while the Profile relied on `AuthService`.
5. Root Cause: Architectural fragmentation, missing centralized domain service method for instructor metrics, and leaky domain boundaries in `AuthService`.

Corrective Action / Resolution:
1. Domain Service SSOT: Added `get_instructor_stats(instructor_id)` in `SessionService` as the single authoritative metric calculation engine using tenant-scoped repositories.
2. Route Controller Unification: Updated both `dashboard_page` and `profile_page` in `frontend/routes/teacher_routes.py` to consume `session_service.get_instructor_stats()`.
3. Domain Decoupling: Removed `get_teacher_activity_stats()` and unneeded ORM entity imports (`Quiz`, `QuizSession`, `Participant`, `Submission`) from `AuthService`.
4. Automated Verification: Added automated integration tests asserting that `dashboard_page` and `profile_page` return identical metric dictionaries.

Verification:
Newly registered instructor displays 0 / 0 / 0 / 0 on both Dashboard and Profile. All 89 automated tests pass (100%), verified via `test_dashboard_and_profile_stats_consistency_for_new_instructor` and `test_dashboard_and_profile_stats_consistency_with_activity`.
Status: CLOSED (Verified)
================================================================================
```

```
================================================================================
DEFECT RECORD DEF-013
================================================================================
Title:          Case-Variant & Multi-Whitespace Title Collision Bypass on Quiz Creation
Severity:       High (P2)
Category:       Data Validation & Storage Collation (Q06 Integrity)
Stage Found:    Stage 9 (Manual QA Verification - TC-MAN-05)
Stage Resolved: Stage 9 (Pending Implementation)
Traceability:   TC-MAN-05, FR-01, FR-Q1, FR-Q2, FR-Q3, VoS-01, VoS-14

Description:
During manual execution of TC-MAN-05, when quiz "Statistical Process Control Mastery"
already exists, creating a new quiz with internal multi-whitespace padding and alternate
letter casing (e.g. "statiStical   pRocess   coNtrol   masTery") bypassed Search-Before-Add
and was inserted as a duplicate record into the database.

Root Cause (5-Whys):
1. Why was the duplicate quiz inserted? The Search-Before-Add check in `QuizRepository.find_by_title()` found 0 matching rows.
2. Why did `find_by_title()` find 0 matches? SQL executed `WHERE lower(Quiz.title) == lower(clean)`. Because `clean` retained multiple internal space characters, equality evaluated to FALSE.
3. Why did the input retain multiple internal spaces? `validate_title` in `backend/models.py` only invoked `.strip()`, which only removes leading and trailing spaces while ignoring internal sequences of whitespace.
4. Why did SQLite's storage-level UNIQUE constraint not block it? In SQLite, `UNIQUE` defaults to binary exact-match collation. Without `COLLATE NOCASE`, SQLite treats "Statistical" and "statiStical" as distinct rows.
5. Root Cause: Absence of canonical whitespace collapsing (`" ".join(v.split())`) at the DTO ingress boundary (Tier 2) and absence of case-insensitive relational collations (`COLLATE NOCASE`) at the database storage layer (Tier 4).

Corrective Action / Resolution:
1. Tier 2 Boundary Canonicalization: Updated `validate_title` in `backend/models.py` to canonicalize all whitespace sequences into single spaces via `" ".join(v.split())`.
2. Tier 3 Canonical Search-Before-Add: Canonicalized query parameters in `QuizRepository.find_by_title()` and `QuestionRepository.find_duplicate_in_quiz()`.
3. Tier 4 Relational Collation: Configured `quizzes.title` and `questions.question_text` with `collation="NOCASE"` in `backend/db_models.py` and generated Alembic migration.
4. Data Hygiene: Cleaned up the manual test duplicate quiz from the local development database.
5. Automated Verification: Added automated integration tests verifying duplicate interception on arbitrary internal whitespace and casing variations.

Verification:
Submitting case-variant and whitespace-padded duplicates is blocked with HTTP 409 Conflict. All 92 automated tests pass (100%), verified via `test_quiz_creation_rejects_multi_space_and_casing_duplicates`, `test_quiz_title_whitespace_canonicalization`, and `test_question_creation_rejects_multi_space_and_casing_duplicates`.
Status: CLOSED (Verified)
================================================================================

================================================================================
DEFECT RECORD DEF-014
================================================================================
Title:          Complete Form State Loss (Missing Sticky Field) on Student Enrollment Collision
Severity:       Low (P4)
Category:       Frontend / UX & Poka-Yoke Error Recovery
Stage Found:    Stage 9 (Manual QA Verification - TC-MAN-10)
Stage Resolved: Stage 9
Traceability:   TC-MAN-10, FR-06, VoS-03, Jakob Nielsen Heuristics #5 & #9

Description:
During manual execution of TC-MAN-10, when a student attempts to join an active quiz
session with a Roll Number / Student ID that has already enrolled, the application blocks
entry with HTTP 400 Bad Request, but wipes out all form fields. The student was forced
to unnecessarily re-type their full name along with the corrected roll number.

Root Cause (5-Whys):
1. Why was the student's name cleared on collision? The template context returned by `post_join` did not pass back `student_name`.
2. Why did the template not show the name? In `student/join.html`, `<input id="student_name">` lacked a `value="{{ student_name or '' }}"` binding.
3. Why did the form lack state preservation? The initial implementation rendered a static empty template on all HTTP 400 exception paths.
4. Why is this a defect? Forcing a user to re-enter valid data violates Jakob Nielsen's Usability Heuristic #9 (Help Users Recognize and Recover from Errors) and introduces Muda (wasteful rework) under TQM principles.
5. Root Cause: Absence of Server-Side Rendering (SSR) sticky form context passing and selective error invalidation on the student entry endpoint.

Corrective Action / Resolution:
1. Controller Context Preservation (`frontend/routes/student_routes.py`):
   Updated `post_join` exception handler to retain `student_name` and `clean_code` in the template context while leaving `student_identifier` empty.
2. Template Data Binding (`frontend/templates/student/join.html`):
   Bound `value="{{ student_name or '' }}"` on the `student_name` input field.
3. Declarative Autofocus Poka-Yoke:
   Configured dynamic HTML5 `autofocus` so that when `initial_code` and `student_name` are populated, the cursor automatically focuses directly onto `student_identifier` for instant re-entry.
4. Automated Regression Verification (`tests/test_pages.py`):
   Added `test_join_form_duplicate_preserves_student_name_and_clears_id` verifying retention of student name, clearance of roll number, and autofocus placement.

Verification:
Verified via automated test `test_join_form_duplicate_preserves_student_name_and_clears_id`. When collision occurs, response contains `value="Marcus Vance"` and `autofocus` on `student_identifier`, while `value="ME-2024-001"` is absent.
Status: CLOSED (Verified)
================================================================================

================================================================================
DEFECT RECORD DEF-015
================================================================================
Title:          Static Active Session Analytics Requiring Manual Browser Refresh
Severity:       Medium (P3)
Category:       UI / Real-Time Client Synchronization
Stage Found:    Stage 9 (Manual QA Verification - Session Analytics)
Stage Resolved: Stage 9
Traceability:   FR-07, VoC (Instructor Live Monitoring), Muda of Overprocessing

Description:
During live session execution, when an instructor monitors the "Session Analytics &
Leaderboard" screen (`/sessions/{id}/results`), the participant count and leaderboard
table remained static. The instructor had to repeatedly press F5 to observe new students
joining the session or submitting answers.

Root Cause (5-Whys):
1. Why did the participant counter not update? The page was rendered as a static Server-Side Rendered (SSR) HTML snapshot.
2. Why was there no live communication? No client-side polling or streaming mechanism was attached to the active session view.
3. Why was this problematic? In live classroom environments, the instructor needs real-time visibility into onboarding without manual interference (Muda of Overprocessing).
4. Why was WebSockets or SSE not initially used? Standard SSR was chosen for simplicity, but active synchronous sessions require dynamic telemetry.
5. Root Cause: Absence of an active-state background polling monitor on the instructor's session analytics interface.

Corrective Action / Resolution:
1. Dynamic DOM Anchors (`frontend/templates/sessions/results.html`):
   Added structured data attributes (`data-session-id`, `data-session-status`, `data-quiz-mode`) and specific element IDs for all stat cards and leaderboard containers.
2. Live REST Polling Monitor (`frontend/static/js/app.js`):
   Implemented `initSessionResultsMonitor()` running a 4-second REST `fetch()` against `/api/sessions/{id}/results` when `status === 'active'`.
3. Resource Optimization & Tab Visibility:
   Configured `document.visibilityState` check to pause polling automatically when the tab is hidden/minimized.
4. Future Kaizen Roadmap Note:
   Identified Adaptive Polling ("Decay & Burst" backoff algorithm) as an explicit Kaizen candidate for high-scale multi-class deployments.
5. Automated Verification (`tests/test_pages.py`):
   Added `test_session_results_page_renders_live_sync_monitor` verifying live sync DOM anchors and badges.

Verification:
Verified via automated test `test_session_results_page_renders_live_sync_monitor`. Active session page renders `#sessionResultsMonitor`, `#liveSyncStatus`, and `#statTotalParticipants`.
Status: CLOSED (Verified)
================================================================================

================================================================================
DEFECT RECORD DEF-016
================================================================================
Title:          Active Student Exam Access & Submission Leak After Session Termination
Severity:       High (P2)
Category:       Session Lifecycle & State Machine Enforcement
Stage Found:    Stage 9 (Manual QA Verification - End Session Workflow)
Stage Resolved: Stage 9
Traceability:   FR-05, FR-07, VoC, AIAG FMEA Failure Mode: Late Submission Ingestion

Description:
When an instructor terminated an active session via "End Live Session", enrolled students
who were currently taking the exam were able to refresh `/session/{code}/take` and continue
answering questions. Furthermore, submitting the exam after termination was accepted and
graded by the backend, incorrectly updating the instructor's live analytics dashboard.

Root Cause (5-Whys):
1. Why did the student see questions after the session was ended? The route handler `get_take_quiz` in `frontend/routes/student_routes.py` never evaluated `session.status`.
2. Why did `submit_answers` accept the submission? The domain method `SessionService.submit_answers` in `backend/services/session_service.py` lacked a guard verifying `session.status == "active"`.
3. Why did the instructor dashboard update? The background polling telemetry (DEF-015) fetched newly processed submissions and updated the leaderboard for an ended session.
4. Why is this a severe defect? In academic assessment, accepting submissions after an instructor closes a test constitutes a serious integrity and grading breach.
5. Root Cause: Incomplete state machine enforcement across student-facing read and write endpoints upon transition from ACTIVE to ENDED.

Corrective Action / Resolution:
1. Domain Guard (`backend/services/session_service.py`):
   Added `if session.status != "active": raise HTTPException(400, "Session has ended and is no longer accepting submissions.")` in `submit_answers`.
2. Controller Eviction (`frontend/routes/student_routes.py`):
   Updated `get_take_quiz` so that accessing an ended session without prior submissions redirects to `/join?ended={code}`.
3. User Feedback (`frontend/routes/student_routes.py`):
   Configured `get_join` to display a warning alert: `"Session '...' has concluded and is no longer accepting responses."` when `?ended=` query parameter is received.
4. Automated Verification (`tests/test_sessions.py` & `tests/test_pages.py`):
   Added `test_submit_answers_to_ended_session_rejected` and `test_take_page_and_submit_redirects_when_session_ended`.

Verification:
Verified via unit and integration tests. Submitting to an ended session raises HTTP 400 with detail `"Session '...' has ended"`. Refreshing `/take` on ended session redirects to `/join?ended=...` with flash warning.
Status: CLOSED (Verified)
================================================================================

================================================================================
DEFECT RECORD DEF-017
================================================================================
Title:          Mandatory Question Answering Blocking Form Submission on Skipped Questions
Severity:       Medium (P3)
Category:       Frontend / UX & Educational Psychometrics
Stage Found:    Stage 9 (Manual QA Verification - TC-MAN-12)
Stage Resolved: Stage 9
Traceability:   TC-MAN-12, FR-06, Educational Item Response Theory (IRT) Standards

Description:
In Assessment Mode, students were prevented from submitting their exam if they left any
question unanswered. The browser's native client validation blocked submission and forced
students to provide an answer for every single item.

Root Cause (5-Whys):
1. Why did the browser block form submission? Every question input in `student/take.html` had the HTML5 `required` attribute.
2. Why was `required` placed on all questions? It was added as a naive form constraint without considering exam skipping workflows.
3. Did the backend require an answer? No. `GradingService.evaluate_answer` was already engineered to award 0 points with `"No answer provided."` for empty or missing answers.
4. Why is this a defect? Forcing students to guess on questions they do not know introduces noise into psychometric item analysis (distorts discrimination index and difficulty index) and induces test anxiety.
5. Root Cause: Rigid client-side HTML5 input constraint misaligned with psychometric testing standards and backend grading capabilities.

Corrective Action / Resolution:
1. Template Correction (`frontend/templates/student/take.html`):
   Removed `required` attributes from all radio options (MCQ, True/False) and text inputs (Short Answer).
2. Automated Verification (`tests/test_sessions.py`):
   Added `test_submit_answers_with_unanswered_questions_succeeds` verifying that blank answers evaluate to 0 points with `"No answer provided."` and successfully record the submission.

Verification:
Verified via automated test `test_submit_answers_with_unanswered_questions_succeeds`. Submitting exams with skipped questions succeeds, awarding 0 points for blank items and proper scores for answered items.
Status: CLOSED (Verified)
================================================================================

================================================================================
DEFECT RECORD DEF-018
================================================================================
Title:          Internal Pedagogical Engine Terminology Leak in Student-Facing Incorrect Feedback Banner
Severity:       Low (P4)
Category:       UI / Student Feedback Ergonomics
Stage Found:    Stage 9 (Manual QA Verification - Learning Mode Runner)
Stage Resolved: Stage 9
Traceability:   FR-16, Jakob Nielsen Usability Heuristic #2 (Match Between System & Real World)

Description:
When answering a question incorrectly in Learning Mode, the alert banner displayed:
`✕ Incorrect. Question logged for spaced retrieval recovery.`
This leaked internal algorithmic engine terminology to the student, creating cognitive
friction and visual imbalance against the punchy correct banner (`✓ Correct! Well done.`).

Root Cause (5-Whys):
1. Why did the student see "Question logged for spaced retrieval recovery"? Line 691 of `frontend/static/js/app.js` hardcoded this string into the alert banner DOM.
2. Why was that string placed there? The initial implementation intended to signal that missed questions become eligible for spaced recovery.
3. Why was this problematic? Violates Jakob Nielsen's Usability Heuristic #2 (Match between system and the real world). Students perceive system jargon as robotic and distracting.
4. Does the student need this information upon missing a question? No. The student only needs clear, immediate correctness feedback (`✕ Incorrect`). Redemption mechanics are already explained contextually when activating the Second Chance modal.
5. Root Cause: Cognitive clutter resulting from exposing internal domain engine mechanics in student-facing formative feedback banners.

Corrective Action / Resolution:
1. Feedback Ergonomics (`frontend/static/js/app.js`):
   Simplified incorrect feedback banner in `app.js` to `<span>✕ Incorrect</span>`.
2. Cache Invalidation (`frontend/templates/base.html`):
   Bumped static asset version to `app.js?v=2.0.6`.
3. Manual Test Plan (`docs/manual-test-plan.md`):
   Updated `TC-MAN-14` expected outcome to reflect clean feedback banner.

Verification:
Verified in browser and manual test suite. Submitting an incorrect answer displays clean `✕ Incorrect` banner matching the brevity of `✓ Correct! Well done.`.
Status: CLOSED (Verified)
================================================================================

================================================================================
DEFECT RECORD DEF-019
================================================================================
Title:          Duplicate Powerup Drops Across Consecutive Streaks (Drawing With Replacement)
Severity:       Medium (P3)
Category:       Game Engine / Reward Distribution Variety
Stage Found:    Stage 9 (Manual QA Verification - TC-MAN-17 Powerup Progression)
Stage Resolved: Stage 9
Traceability:   FR-17, Game Design Inventory Principles (Novelty Preservation & Bag Drawing)

Description:
A student achieved a 3-streak, unlocked Double Surge, activated and spent it (leaving their
active inventory empty), achieved a second consecutive 3-streak, and was awarded Double Surge
again rather than unlocking an unearned powerup (50:50 or Second Chance).

Root Cause (5-Whys):
1. Why did the student receive Double Surge again? The candidate pool generator in `GameService.grade_interactive_answer()` included Double Surge.
2. Why was Double Surge in the candidate pool? The candidate pool was filtered only against unspent active `inventory` (`[p for p in CORE_POWERUPS if p not in inventory]`).
3. Why was it not in active inventory? The student had already activated/spent it, reducing `inventory` to empty `[]`.
4. Why is this a defect? With `MAX_POWERUPS = 3` and exactly 3 core powerups in the game, drawing with replacement allows a student to receive the same powerup repeatedly across streaks and miss experiencing the other powerup mechanics.
5. Root Cause: Reward distribution logic tracked instantaneous inventory rather than session award history, violating the game design principle of drawing without replacement for milestone progression rewards.

Corrective Action / Resolution:
1. Game State Schema (`backend/services/game_service.py`):
   Extended `init_game_state()` to initialize `"history_awarded": []`.
2. Drawing Without Replacement (`backend/services/game_service.py`):
   Updated streak reward evaluation in `grade_interactive_answer()`:
   - Candidates are prioritized from `unearned = [p for p in CORE_POWERUPS if p not in history_awarded]`.
   - Awarded powerups are simultaneously appended to `inventory` and `history_awarded`.
   - Guarantees that across consecutive 3-streaks, the student is awarded distinct powerups (`50:50`, `Double Surge`, `Second Chance`) without duplicate rolls.
3. Automated Regression Verification (`tests/test_game_service.py`):
   Added `test_consecutive_streaks_award_distinct_powerups` verifying distinct powerup awards across consecutive 3-streaks with empty intermediate inventories.
4. Manual Test Plan (`docs/manual-test-plan.md`):
   Updated `TC-MAN-17` to specify distinct, non-repeating powerup drops.

Verification:
Verified via automated test `test_consecutive_streaks_award_distinct_powerups`. All 3 streaks produce mutually distinct powerups matching `CORE_POWERUPS`.
Status: CLOSED (Verified)
================================================================================
```

```
================================================================================
DEFECT RECORD DEF-020
================================================================================
Title:          Stale HTML Document Caching in Browser bfcache Leaking Authenticated State After Logout
Severity:       Medium (P3)
Category:       Security / Session State & HTTP Cache-Control
Stage Found:    Stage 9 (Manual QA Verification - Session Termination & History Navigation)
Stage Resolved: Stage 9
Traceability:   NFR-SEC-01, FR-15, OWASP Session Management Guidelines

Description:
After an instructor logged out via `/auth/logout`, navigating backward in browser history
(using the browser's Back button) re-rendered the cached landing page (`/`), displaying the
previous user's profile name in the navigation bar and rendering "Go to Dashboard" instead
of the logged-out "Login / Register" prompt.

Root Cause (5-Whys):
1. Why did the landing page display the previous user's name? The browser rendered the HTML document from its local Back-Forward Cache (bfcache) without querying the server.
2. Why did the browser cache the authenticated HTML document? The HTTP response for `/` (and other SSR HTML routes) did not supply a `Cache-Control` header prohibiting storage.
3. Why was Cache-Control missing from HTML routes? The HTTP middleware in `backend/main.py` only evaluated `request.url.path.startswith("/static/")` (implemented in DEF-009 for static assets).
4. Why is this a security/privacy defect? While the server-side session cookie was properly invalidated upon logout, client-side history caching creates visual state leakage and confusion on shared or public workstations.
5. Root Cause: Lack of automated HTTP `Cache-Control: no-store` and `Pragma: no-cache` directives on dynamic HTML responses to instruct modern user-agents to bypass bfcache on sensitive authenticated pages.

Corrective Action / Resolution:
1. Automated HTTP Cache-Control Middleware (`backend/main.py`):
   Updated `add_cache_control_headers` middleware:
   - For static assets (`/static/`): Maintains `Cache-Control: no-cache, must-revalidate` (DEF-009).
   - For all dynamic HTML/SSR documents: Injects `Cache-Control: no-store, no-cache, must-revalidate, max-age=0` and `Pragma: no-cache`.
   - Forces modern browsers (Chrome, Edge, Firefox, Safari) to bypass bfcache and revalidate with the server upon backward/forward history navigation.
2. Cookie Invalidation Hardening (`backend/middleware/auth.py`):
   Explicitly passed `path="/"` to `response.delete_cookie(key=SESSION_COOKIE_NAME, path="/", httponly=True, samesite="lax")` ensuring comprehensive cookie eradication across all URL paths.
3. Automated Regression Verification (`tests/test_pages.py`):
   Added `test_html_and_static_cache_control_headers` verifying that HTML routes return `no-store, no-cache, must-revalidate` and `Pragma: no-cache`, while static assets retain revalidation headers.

Verification:
Verified via automated test `test_html_and_static_cache_control_headers`. All HTML routes return `no-store`, and manual verification confirms that pressing the browser Back button after logout forces a full server re-check, preventing stale profile display.
Status: CLOSED (Verified)
================================================================================
```

```
================================================================================
DEFECT RECORD DEF-021
================================================================================
Title:          Unentitled CBT & Proctoring Affordances Exposed on Non-CBT Plan Tiers
Severity:       Medium (P3)
Category:       Multi-Tenancy & Commercial Feature Entitlements
Stage Found:    Post-Stage 9 (Walkthrough & Review Preparation QA)
Stage Resolved: Post-Stage 9
Traceability:   FR-SUB-02, SH-01, SH-08, NFR-04

Description:
Solo Educator (`solo`), Free Trial (`free_trial`), and Starter (`starter`) workspaces
(where `allow_cbt_mode=False` and `allow_proctoring=False`) still saw top-navbar
links (`CBT Controller`, `Proctor Console`) and the `Real CBT Assessment` mode radio
on `/quizzes`, and could open `/controller/cbt` or `/proctor` (`HTTP 200`) and create
`mode="cbt"` quizzes (`HTTP 201`) even though CBT scheduling was non-entitled (`HTTP 402`).

Root Cause (5-Whys):
1. Why did Solo Educator and Starter users see CBT and Proctor navigation links?
   `frontend/templates/base.html` checked `tenant_ctx.role` only (`institution_admin` /
   `exam_controller` / `proctor`) without checking active plan capabilities.
2. Why was `TenantContext` missing plan flags? `get_tenant_context_optional` in
   `backend/middleware/auth.py` loaded `Institution` and `InstitutionMembership`
   but did not resolve the active `SubscriptionPlan`.
3. Why were `/controller/cbt`, `/proctor`, and `POST/PUT /api/quizzes` (`mode="cbt"`)
   reachable on non-CBT plans? Entitlement gating had only been attached to
   `schedule_cbt_exam` in `CBTService` rather than centralized route dependencies.
4. Root Cause: Role-based authorization (`RBAC`) was evaluated independently of
   subscription feature entitlement (`allow_cbt_mode`, `allow_proctoring`), causing
   dead-end UI affordances and incomplete perimeter enforcement.

Corrective Action / Resolution:
1. Centralized Plan Capabilities (`backend/middleware/auth.py`):
   Extended `TenantContext` with `active_plan`, `allow_cbt_mode`, `allow_proctoring`,
   `is_solo`, `plan_code`, and `plan_name` (fail-closed `False` defaults), plus
   reusable `assert_plan_entitled()` and `require_entitled_roles()`.
2. Full-Stack Enforcement (`backend/api/cbt.py`, `backend/api/quizzes.py`,
   `frontend/routes/controller_routes.py`, `frontend/routes/teacher_routes.py`):
   Enforced `HTTP 402 Payment Required` across CBT/Proctor APIs, SSR routes (rendering
   `institution/upgrade_required.html` cleanly), and `mode="cbt"` quiz creation/updates.
3. Entitlement-Aware Templates (`base.html`, `quizzes/list.html`, `questions.html`,
   `dashboard.html`, `controller/session_detail.html`):
   Hid CBT/Proctor links and `Real CBT Assessment` authoring options for all non-entitled
   plans while preserving full controls for `Institutional Pro` and `Enterprise` tenants.

Verification:
Verified across 4 new integration/migration tests (`tests/test_entitlements_and_inr_pricing.py`),
updated mode/page/CBT tests (`134/134` automated passing), and regenerated Playwright Edge
screenshots (`screenshots/03-dashboard.png`, `04-quiz-library.png`).
Status: CLOSED (Verified)
================================================================================
```

```
================================================================================
DEFECT RECORD DEF-022
================================================================================
Title:          USD Pricing Hardcoding, Table Price Wrapping & Raw Markdown Backticks
Severity:       Low (P4)
Category:       Billing Localization & UI Ergonomics
Stage Found:    Post-Stage 9 (Walkthrough & Review Preparation QA)
Stage Resolved: Post-Stage 9
Traceability:   FR-SUB-02, FR-SUB-03, SH-08, SH-12

Description:
For the India-first launch baseline, `/institution/billing` displayed USD cents (`$0`,
`$19`, `$49`, `$149`, `$499`) hardcoded directly in `billing.html` without currency
metadata, wrapped `$149/\nmo` across two lines on desktop tables, and `/controller/cbt`
rendered literal Markdown backticks around `` `/join` `` inside the Safeguards panel.

Root Cause (5-Whys):
1. Why did pricing display `$` instead of `₹`? `SubscriptionPlan` lacked an ISO 4217
   `currency` column, and `billing.html` formatted prices inline as `${{ ... }}/mo`.
2. Why did `$149/\nmo` wrap? The monthly price `<td>` lacked `white-space: nowrap;`.
3. Why did `/controller/cbt` show backticks around `` `/join` ``? The Jinja template
   text copied prose Markdown backticks instead of semantic `<code>/join</code>` tags.
4. Root Cause: Absence of a centralized currency formatting utility and minor inline
   HTML formatting drift prior to India-first release sign-off.

Corrective Action / Resolution:
1. Centralized Currency Formatter (`backend/utils/money.py`):
   Implemented `format_indian_number()` and `format_currency()` with integer minor-unit
   (paise) precision and `en-IN` digit grouping (`₹0`, `₹499`, `₹1,999`, `₹5,999`, `₹19,999`).
2. Schema, Catalog & Reversible Migration (`alembic/versions/b7f2d1e4c903_*.py`):
   Added `subscription_plans.currency` (default `'INR'`), updated `DEFAULT_PLAN_CATALOG`
   and Pydantic `SubscriptionPlanResponse` (`price_monthly_minor`, `formatted_price`),
   and executed Alembic Migration `#11` (`PG --sql` parity verified).
3. Template Polish (`billing.html`, `controller/dashboard.html`):
   Switched `/institution/billing` to `{{ p.formatted_price }}/mo` with `white-space: nowrap;`,
   and replaced `` `/join` `` with `<code>/join</code>`.

Verification:
Verified by `test_money_formatter_indian_grouping_and_minor_units`,
`test_public_billing_plans_and_ssr_billing_render_inr`, and
`test_alembic_migration_11_inr_currency_upgrade_and_downgrade` plus live Chromium screenshot
verification of `/institution/billing` and `/controller/cbt`.
Status: CLOSED (Verified)
================================================================================
```

```
================================================================================
DEFECT RECORD DEF-023
================================================================================
Title:          Redundant Navbar Badge, Overlapping Copied Flash, Session Duplication & Learning Flow Friction
Severity:       Medium (P3)
Category:       UI / Real-Time Synchronization & Ergonomics
Stage Found:    Post-Stage 9 (Live Platform Walkthrough QA)
Stage Resolved: Post-Stage 9
Traceability:   FR-STAT-01, FR-16, NFR-04, SH-01, SH-02

Description:
Interactive walkthrough testing across Instructor and Learning Mode workflows uncovered four
high-friction UI defects: (1) navbar displayed a redundant username badge alongside the
profile link rather than the concise `SOLO` tier badge, (2) clicking `#sessionCodeBadge`
rendered a static green `"Copied!"` label overlapping the 6-char PIN instead of flashing
briefly, (3) `/dashboard` and `/quizzes` showed `Launch Session` even when a live session
was already active, allowing unintentional duplicate active rooms, and (4) Learning Mode
required a second click after reading answer feedback before advancing to the next question.

Root Cause (5-Whys):
1. Why did duplicate navbar text appear? `base.html` lacked explicit `SOLO` pill styling
   separate from profile controls.
2. Why did `"Copied!"` hide the session PIN? `initSessionCodeCopy()` replaced or covered the
   badge label permanently rather than toggling a timed class/state.
3. Why did Quiz Library allow duplicate active launches? Templates did not inspect
   `active_session` state to render state-aware `View Live` + gated `+ New Session` controls.
4. Root Cause: Stateful controls lacked concise visual feedback timers and reusable UI partials.

Corrective Action / Resolution:
1. Topbar Tier Pill (`base.html`, `style.css`, `app.js`): Replaced redundant username badge
   with concise `SOLO` account-type badge.
2. Timed Copy Flash (`app.js`, `style.css`): Updated `#sessionCodeBadge` click handler to flash
   `Copied!` for ~1 s via CSS class toggle before cleanly restoring the canonical session PIN.
3. State-Aware Quiz Session Actions (`partials/_quiz_session_actions.html`, `dashboard.html`,
   `quizzes/list.html`, `teacher_routes.py`, `session_service.py`): Surfaced `View Live` when
   an active session exists and gated `+ New Session` behind `#confirmModal`.
4. Learning Mode Auto-Advance (`student/take.html`, `app.js`): Automatically advances after a
   1.5 s feedback display pause following answer submission.

Verification:
Verified by `test_solo_navbar_shows_account_type_without_stale_username`,
`test_session_code_copy_resets_via_canonical_code_and_css_class`,
`test_dashboard_and_quiz_library_surface_live_sessions_and_poka_yoke_guard`, and
`test_learning_mode_take_page_renders_auto_advance_without_next_button`.
Status: CLOSED (Verified)
================================================================================
```

```
================================================================================
DEFECT RECORD DEF-024
================================================================================
Title:          Static Membership UI, Missing Member Remove Action & Onboarding Loop on `/auth/register`
Severity:       High (P2)
Category:       Multi-Tenancy, Onboarding & Workspace State Machine
Stage Found:    Post-Stage 9 (Live Platform Walkthrough QA)
Stage Resolved: Post-Stage 9
Traceability:   FR-INST-01..04, FR-Q5, SH-01, SH-08

Description:
During live multi-browser walkthrough testing between Institution Admin and Instructor roles:
(1) `/institution/members` did not live-poll for incoming join requests or show navbar alert
indicators, (2) removing or suspending a member offered no `[Remove]` button and left the
affected user's open dashboard out of sync, and (3) removed users clicking `Open Onboarding ->`
or `/auth/register?tab=join` could not recover cleanly into joining another university or
registering as a standalone Solo Educator.

Root Cause (5-Whys):
1. Why did Admin and Member views diverge? Membership updates modified DB state without
   periodic client polling or navbar pending counters.
2. Why was `Open Onboarding ->` blocked? `/auth/register` redirected already-authenticated
   users or lacked an authenticated Solo Educator workspace provisioning path alongside join.
3. Root Cause: Missing bidirectional polling synchronization, hard-remove endpoint, and
   unassigned-user onboarding recovery flow.

Corrective Action / Resolution:
1. Bidirectional Live Workspace Sync (`institution_routes.py`, `institutions.py`, `app.js`,
   `institution/members.html`, `dashboard.html`): Added ~4 s visibility-aware polling
   (`initInstitutionMembersMonitor`, `initAdminPendingMonitor`, `initWorkspaceNotificationBanner`,
   `initMemberWorkspaceSync`), pending-first row ordering, and `#navPendingMembersBadge`.
2. Safe Member Removal (`institution_repo.py`, `institution_service.py`, `institution_routes.py`):
   Implemented `[Remove]` action (`POST /institution/members/{id}/remove`) with confirmation
   modal and instant removal from cluttered membership rosters.
3. Onboarding Recovery (`auth_routes.py`, `auth_service.py`, `auth/register.html`): Fixed
   `/auth/register?tab=join` for signed-in unassigned users and enabled switching/launching a
   Solo Educator workspace without creating duplicate user accounts.

Verification:
Verified by `test_admin_pending_notifications_and_live_members_ordering`,
`test_suspend_remove_member_flow_and_status_sync_banners`, and live two-tab browser tests.
Status: CLOSED (Verified)
================================================================================
```

```
================================================================================
DEFECT RECORD DEF-025
================================================================================
Title:          Static CBT Controller/Proctor/Receipt Views & Q4-to-Q1 `Save & Next` Dead-End
Severity:       Medium (P3)
Category:       UI / Real-Time Synchronization & CBT Workflow
Stage Found:    Post-Stage 9 (Live Platform Walkthrough QA)
Stage Resolved: Post-Stage 9
Traceability:   FR-CBT-04..06, FR-PROCTOR, SH-09, SH-10, SH-11

Description:
Walkthrough verification of the full CBT lifecycle identified two usability/live-sync gaps:
(1) on the final CBT question, clicking `Save & Next →` stopped advancing instead of wrapping
back to Question 1 for quick review, and (2) `/controller/sessions/{id}`, `/proctor/sessions/{id}`,
and `/cbt/{session_code}/submitted` required manual browser reloads to observe candidate copy/blur
anomalies, submitted responses, or Official Result publishing.

Root Cause (5-Whys):
1. Why did `Save & Next →` halt on the last card? `advanceNext()` clamped at `cards.length - 1`
   instead of wrapping modulo `cards.length`.
2. Why were all 3 CBT screens static? Unlike `/sessions/{id}/results`, CBT templates lacked
   visibility-aware differential polling over existing analytics, proctor, and receipt JSON APIs.
3. Root Cause: Missing wrap-around index arithmetic and scoped differential polling monitors.

Corrective Action / Resolution:
1. CBT Navigation Wrap (`app.js`): Updated `advanceNext()` inside `initCBTRunner()` to call
   `showQuestion((currentIdx + 1) % cards.length)`.
2. Scoped Live CBT Monitors (`controller/session_detail.html`, `proctor/session.html`,
   `cbt/submitted.html`, `app.js`): Added 4 s visibility-aware polling (`initControllerCbtMonitor`,
   `initProctorConsoleMonitor`, `initCbtSubmittedMonitor`) reusing existing JSON APIs, including
   `isProctorInteracting()` (`Updates Waiting` guard preserving focused/dirty moderation forms)
   and live insertion of `#viewOfficialScorecardBtn` once official results are published.

Verification:
Verified by `test_cbt_save_and_next_loops_back_to_first_question`,
`test_cbt_live_sync_anchors_and_monitors_present`, and live 3-context Edge E2E verification.
Status: CLOSED (Verified)
================================================================================
```

```
================================================================================
DEFECT RECORD DEF-026
================================================================================
Title:          Global `STRICT_CSP_HEADER` Blocking FastAPI Swagger UI (`/docs`) and ReDoc (`/redoc`)
Severity:       Medium (P3)
Category:       HTTP Caching, CSP & Security Headers
Stage Found:    Post-Stage 9 (Live Platform Walkthrough QA)
Stage Resolved: Post-Stage 9
Traceability:   NFR-04, FR-API, SH-05, SH-06

Description:
Navigating to `http://127.0.0.1:8000/docs` rendered a completely blank page in Microsoft Edge.
Browser developer inspection showed FastAPI's built-in Swagger UI HTML loads external CSS/JS from
`https://cdn.jsdelivr.net` and invokes an inline `<script>` (`SwaggerUIBundle(...)`), all of
which were blocked by `STRICT_CSP_HEADER` (`script-src 'self'`).

Root Cause (5-Whys):
1. Why was `/docs` blank? `SwaggerUIBundle` never loaded or executed.
2. Why was it blocked? `security_and_cache_middleware` in `backend/main.py` applied
   `STRICT_CSP_HEADER` globally to every HTTP path, including `/docs` and `/redoc`.
3. Root Cause: Missing route-scoped CSP exception for interactive OpenAPI documentation paths.

Corrective Action / Resolution:
1. Route-Scoped Documentation CSP (`backend/main.py`): Added `DOCS_CSP_PATHS` (`{"/docs",
   "/docs/oauth2-redirect", "/redoc"}`) and `DOCS_CSP_HEADER` allowing CDN assets (`cdn.jsdelivr.net`,
   Google Fonts, ReDoc blob worker/logo, FastAPI favicon) and Swagger's inline initializer only
   on documentation routes.
2. Preserved `STRICT_CSP_HEADER` unchanged across every application, auth, CBT, and REST API endpoint.

Verification:
Verified by `test_docs_routes_use_scoped_csp_while_app_keeps_strict_csp` and headless Edge inspection
confirming both `/docs` and `/redoc` render interactively with zero CSP console errors.
Status: CLOSED (Verified)
================================================================================
```

---

## 3. Defect Metrics & Empirical Distribution

These 26 closed internal QA defects feed our **Pre-Release Internal QA Defect Pareto** ([`tqm/pareto.md`](../tqm/pareto.md)) and 6M Fishbone classification (pre-deployment dev/browser QA scope only — not post-launch field telemetry):

| Defect Category | Count | Percentage | Cumulative % |
| :--- | :---: | :---: | :---: |
| **UI / Real-Time Synchronization & Ergonomics** (`DEF-010`, `DEF-014`, `DEF-015`, `DEF-017`, `DEF-018`, `DEF-022`, `DEF-023`, `DEF-025`) | 8 | 30.8% | 30.8% |
| **Multi-Tenancy & Data Isolation** (`DEF-011`, `DEF-012`, `DEF-021`, `DEF-024`) | 4 | 15.4% | 46.2% |
| **Input Validation & Error Handling** (`DEF-004`, `DEF-006`, `DEF-013`) | 3 | 11.5% | 57.7% |
| **Interface & Contract Mismatch** (`DEF-003`, `DEF-005`, `DEF-008`) | 3 | 11.5% | 69.2% |
| **HTTP Caching, CSP & Asset Pipeline** (`DEF-009`, `DEF-020`, `DEF-026`) | 3 | 11.5% | 80.8% |
| **Game Engine & Reward Distribution** (`DEF-019`) | 1 | 3.8% | 84.6% |
| **Session Lifecycle & State Machine** (`DEF-016`) | 1 | 3.8% | 88.5% |
| **Dependency & Library Incompatibility** (`DEF-002`) | 1 | 3.8% | 92.3% |
| **Concurrency & Storage Locking** (`DEF-001`) | 1 | 3.8% | 96.2% |
| **Environment & Harness Boundary** (`DEF-007`) | 1 | 3.8% | 100.0% |
| **Total** | **26** | **100.0%** | — |

### Key TQM Insight
Empirical defect analysis reveals that UI ergonomics, input validation, interface contracts, and client-side HTTP caching account for the vast majority of discovered defects. Implementing strict canonical ingress filters, Poka-Yoke UI constraints, centralized domain services, storage-level collations, sticky form error recovery, guaranteed novelty reward engines, active background telemetry, and robust HTTP `no-store` cache boundaries ensures prevention rather than cure, aligning with Philip Crosby's principle of "Zero Defects" and Deming's continuous improvement cycle.
