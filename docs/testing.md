# Verification, Test Execution & Quality Assurance Report

**Project:** **QuizzUp** (`v3.1`) — Quality-Engineered Multi-Tier Anti-Duplicate Architecture  
**Course:** BBAT104 — Fundamentals of Total Quality Management  
**Baseline:** `v3.1` (Phases 0–6 SaaS + Real CBT + Multi-Alias Short Answer & Assessment Diagnostic Report)  
**Milestone:** Release Verification — Automated (`152` Tests across `16` Modules) & Live Browser (`36` Checks)  
**Test Framework:** `pytest` (v9.1.1) with Python 3.13.5 on Windows + Chromium/Edge Live Browser QA  
**Execution Timestamp:** 2026-12-16T22:10:52+05:30  
**Results Artifact:** `test-results/automated-results.xml` (JUnit XML)

---

## 1. Executive Summary

| Metric | Target | Actual Result | Compliance Status |
| :--- | :---: | :---: | :---: |
| **Total Automated Tests** | $\ge 100$ | **152** | **100% Passed (152/152)** |
| **Total Live Browser / Manual Checks** | $\ge 26$ | **36** | **100% Passed (36/36)** |
| **Total Verifications** | — | **188** | **100% Pass Rate** |
| **Template CSP Audit (`frontend/templates`)** | `0` violations | **33 templates, 0 violations (+ scoped `/docs` CSP)** | **Strict CSP Level 3** |
| **Critical Defects Outstanding** | 0 | **0** | **Zero Known Bugs** |
| **Alembic Migrations & PG Parity** | Cross-DB clean | **13 revisions (`f4a9c2e81b15`), 0 `NOCASE`** | **100% Verified** |

All `v2.0`, `v3.0`, and `v3.1` architectural components—`16` ORM tables across `13` Alembic revisions (SQLite & PostgreSQL `--sql` parity), multi-institutional tenancy + Solo workspaces, India-first INR commercial subscriptions + Super Admin KYB + plan-gated CBT/Proctor visibility (`402/403`), Real CBT CSV rosters + Paper Lock, NTA 5-state runner with server UTC countdown & autosave resume, live browser-telemetry Proctoring, Exam Controller official publish + CSV/PDF exports, multi-alias `short_answer` grading (primary + up to `10` aliases), Student/Topic/Question-Type Assessment Diagnostic Reports (`< 50%` / `50–74%` / `>= 75%` rubric, clickable Pareto cross-filters, and CSV/block-paginated PDF downloads), rate limiting (`429`), strict HTTP CSP headers, and production `SECRET_KEY` guards—have passed both automated regression suites (`152/152`) and interactive live Chromium/Edge verification with zero JS console or CSP errors.

---

## 2. Automated Test Execution Log (Pytest Verbatim)

```text
============================= test session starts =============================
platform win32 -- Python 3.13.5, pytest-9.1.1, pluggy-1.6.0 -- D:\AU\Notes\Semester 5\TQM\Project\BBAT104_TQM_[AU-24-5271]\venv\Scripts\python.exe
cachedir: .pytest_cache
rootdir: D:\AU\Notes\Semester 5\TQM\Project\BBAT104_TQM_[AU-24-5271]
plugins: anyio-4.15.1, asyncio-1.4.0
asyncio: mode=Mode.STRICT, debug=False, asyncio_default_fixture_loop_scope=None, asyncio_default_test_loop_scope=function
collecting ... collected 152 items

tests/test_api.py::test_api_create_quiz_success PASSED                   [  0%]
tests/test_api.py::test_api_q06_pre_add_validation_rejects_empty_title PASSED [  1%]
tests/test_api.py::test_api_q06_search_before_add_rejects_duplicate_quiz PASSED [  1%]
tests/test_api.py::test_api_list_quizzes PASSED                          [  2%]
tests/test_api.py::test_api_update_quiz PASSED                           [  3%]
tests/test_api.py::test_api_delete_quiz PASSED                           [  3%]
tests/test_api.py::test_api_add_and_list_question PASSED                 [  4%]
tests/test_api.py::test_api_q06_search_before_add_rejects_duplicate_question PASSED [  5%]
tests/test_api.py::test_api_q06_pre_add_validation_question_options PASSED [  5%]
tests/test_api.py::test_api_update_question PASSED                       [  6%]
tests/test_api.py::test_api_delete_question PASSED                       [  7%]
tests/test_api.py::test_api_update_question_rejects_answer_not_in_options PASSED [  7%]
tests/test_api.py::test_api_update_quiz_rejects_duplicate_title PASSED   [  8%]
tests/test_api.py::test_api_update_question_rejects_duplicate_text PASSED [  9%]
tests/test_api.py::test_api_short_answer_multiple_accepted_answers_and_guards PASSED [  9%]
tests/test_auth.py::test_register_teacher_success PASSED                 [ 10%]
tests/test_auth.py::test_register_duplicate_email_rejected PASSED        [ 11%]
tests/test_auth.py::test_register_invalid_inputs PASSED                  [ 11%]
tests/test_auth.py::test_login_teacher_success PASSED                    [ 12%]
tests/test_auth.py::test_login_invalid_password PASSED                   [ 13%]
tests/test_auth.py::test_login_nonexistent_user PASSED                   [ 13%]
tests/test_auth.py::test_auth_me_endpoint PASSED                         [ 14%]
tests/test_auth.py::test_logout PASSED                                   [ 15%]
tests/test_auth.py::test_update_profile_success PASSED                   [ 15%]
tests/test_auth.py::test_update_profile_blank_name_rejected PASSED       [ 16%]
tests/test_auth.py::test_change_password_success PASSED                  [ 17%]
tests/test_auth.py::test_change_password_invalid_current_rejected PASSED [ 17%]
tests/test_auth.py::test_update_profile_unauthenticated_rejected PASSED  [ 18%]
tests/test_auth.py::test_change_password_short_password_rejected PASSED  [ 19%]
tests/test_database.py::test_tables_created_successfully PASSED          [ 19%]
tests/test_database.py::test_foreign_key_cascade_deletion PASSED         [ 20%]
tests/test_database.py::test_q06_unique_session_code_constraint PASSED   [ 21%]
tests/test_database.py::test_q06_unique_participant_per_session_constraint PASSED [ 21%]
tests/test_database.py::test_user_repository_update_profile_and_password PASSED [ 22%]
tests/test_database.py::test_alembic_migration_five_normalizes_assessment_to_class_test PASSED [ 23%]
tests/test_diagnostics.py::test_question_topic_api_normalization_and_validation PASSED [ 23%]
tests/test_diagnostics.py::test_diagnostic_aggregation_rubric_pareto_and_empty_edge_cases PASSED [ 24%]
tests/test_diagnostics.py::test_classroom_diagnostics_api_ssr_exports_and_tenant_isolation PASSED [ 25%]
tests/test_diagnostics.py::test_cbt_diagnostics_unattempted_negative_marking_rbac_and_exports PASSED [ 25%]
tests/test_diagnostics.py::test_alembic_migration_thirteen_topic_and_pg_parity PASSED [ 26%]
tests/test_entitlements_and_inr_pricing.py::test_money_formatter_indian_grouping_and_minor_units PASSED [ 26%]
tests/test_entitlements_and_inr_pricing.py::test_public_billing_plans_and_ssr_billing_render_inr PASSED [ 27%]
tests/test_entitlements_and_inr_pricing.py::test_non_cbt_tiers_hide_cbt_ui_and_block_cbt_proctor_endpoints PASSED [ 28%]
tests/test_entitlements_and_inr_pricing.py::test_alembic_migration_11_inr_currency_upgrade_and_downgrade PASSED [ 28%]
tests/test_entitlements_and_inr_pricing.py::test_solo_navbar_shows_account_type_without_stale_username PASSED [ 29%]
tests/test_game_modes.py::test_quiz_creation_with_modes PASSED           [ 30%]
tests/test_game_modes.py::test_cbt_mode_adhoc_pin_launch_requires_controller_scheduling PASSED [ 30%]
tests/test_game_modes.py::test_teacher_form_creates_learning_quiz PASSED [ 31%]
tests/test_game_modes.py::test_api_answer_submission_streak_rewards PASSED [ 32%]
tests/test_game_modes.py::test_api_streak_reset_on_incorrect_answer PASSED [ 32%]
tests/test_game_modes.py::test_api_powerup_forbidden_in_assessment_mode PASSED [ 33%]
tests/test_game_modes.py::test_api_powerup_5050_elimination PASSED       [ 34%]
tests/test_game_modes.py::test_api_powerup_double_surge_multiplier PASSED [ 34%]
tests/test_game_modes.py::test_api_second_chance_cooldown_and_single_submission PASSED [ 35%]
tests/test_game_modes.py::test_web_ajax_endpoints_integration PASSED     [ 36%]
tests/test_game_service.py::test_deterministic_option_shuffling PASSED   [ 36%]
tests/test_game_service.py::test_streak_increment_and_powerup_award PASSED [ 37%]
tests/test_game_service.py::test_hard_cap_maximum_3_powerups PASSED      [ 38%]
tests/test_game_service.py::test_wrong_answer_resets_streak_and_logs_missed PASSED [ 38%]
tests/test_game_service.py::test_spaced_second_chance_cooldown PASSED    [ 39%]
tests/test_game_service.py::test_second_chance_single_submission_update_q06 PASSED [ 40%]
tests/test_game_service.py::test_fifty_fifty_powerup PASSED              [ 40%]
tests/test_game_service.py::test_double_surge_powerup PASSED             [ 41%]
tests/test_game_service.py::test_assessment_mode_strictly_forbids_powerups_and_retries[class_test] PASSED [ 42%]
tests/test_game_service.py::test_assessment_mode_strictly_forbids_powerups_and_retries[assessment] PASSED [ 42%]
tests/test_game_service.py::test_assessment_mode_strictly_forbids_powerups_and_retries[cbt] PASSED [ 43%]
tests/test_game_service.py::test_consecutive_streaks_award_distinct_powerups PASSED [ 44%]
tests/test_grading.py::test_short_answer_case_insensitivity PASSED       [ 44%]
tests/test_grading.py::test_short_answer_whitespace_trimming PASSED      [ 45%]
tests/test_grading.py::test_short_answer_incorrect PASSED                [ 46%]
tests/test_grading.py::test_true_false_evaluation PASSED                 [ 46%]
tests/test_grading.py::test_short_answer_multiple_accepted_aliases_and_whitespace PASSED [ 47%]
tests/test_pages.py::test_public_pages_render PASSED                     [ 48%]
tests/test_pages.py::test_html_and_static_cache_control_headers PASSED   [ 48%]
tests/test_pages.py::test_protected_pages_redirect_unauthenticated PASSED [ 49%]
tests/test_pages.py::test_dashboard_renders_for_authenticated_teacher PASSED [ 50%]
tests/test_pages.py::test_quizzes_page_renders_for_authenticated_teacher PASSED [ 50%]
tests/test_pages.py::test_student_web_flow PASSED                        [ 51%]
tests/test_pages.py::test_join_form_duplicate_preserves_student_name_and_clears_id PASSED [ 51%]
tests/test_pages.py::test_session_results_page_renders_live_sync_monitor PASSED [ 52%]
tests/test_pages.py::test_session_code_copy_resets_via_canonical_code_and_css_class PASSED [ 53%]
tests/test_pages.py::test_dashboard_and_quiz_library_surface_live_sessions_and_poka_yoke_guard PASSED [ 53%]
tests/test_pages.py::test_learning_mode_take_page_renders_auto_advance_without_next_button PASSED [ 54%]
tests/test_pages.py::test_take_page_and_submit_redirects_when_session_ended PASSED [ 55%]
tests/test_pages.py::test_create_quiz_web_form PASSED                    [ 55%]
tests/test_pages.py::test_add_question_web_form PASSED                   [ 56%]
tests/test_pages.py::test_profile_page_renders_for_authenticated_teacher PASSED [ 57%]
tests/test_pages.py::test_profile_update_display_name_web_form PASSED    [ 57%]
tests/test_pages.py::test_profile_update_display_name_blank_rejected PASSED [ 58%]
tests/test_pages.py::test_profile_change_password_web_form PASSED        [ 59%]
tests/test_pages.py::test_profile_change_password_mismatch_rejected PASSED [ 59%]
tests/test_pages.py::test_registration_greeting_and_empty_dashboard_isolation PASSED [ 60%]
tests/test_pages.py::test_returning_instructor_login_greeting PASSED     [ 61%]
tests/test_pages.py::test_multi_instructor_quiz_authorization_guard PASSED [ 61%]
tests/test_pages.py::test_dashboard_and_profile_stats_consistency_for_new_instructor PASSED [ 62%]
tests/test_pages.py::test_dashboard_and_profile_stats_consistency_with_activity PASSED [ 63%]
tests/test_pages.py::test_quiz_creation_rejects_multi_space_and_casing_duplicates PASSED [ 63%]
tests/test_pages.py::test_quiz_title_whitespace_canonicalization PASSED  [ 64%]
tests/test_pages.py::test_question_creation_rejects_multi_space_and_casing_duplicates PASSED [ 65%]
tests/test_pages.py::test_join_page_renders_roll_no_confirmation_modal_hooks PASSED [ 65%]
tests/test_pages.py::test_quiz_library_renders_three_modes_and_gates_cbt_launch PASSED [ 66%]
tests/test_pages.py::test_short_answer_multiple_accepted_answers_ssr_authoring_and_grading PASSED [ 67%]
tests/test_phase2_tenancy.py::test_register_institution_atomic_and_q06_canonical_dedupe PASSED [ 67%]
tests/test_phase2_tenancy.py::test_scoped_quiz_titles_across_institutions_and_isolation PASSED [ 68%]
tests/test_phase2_tenancy.py::test_invite_token_rotation_and_multi_org_single_user_switch PASSED [ 69%]
tests/test_phase2_tenancy.py::test_join_by_code_approval_queue_rotation_and_rbac PASSED [ 69%]
tests/test_phase2_tenancy.py::test_solo_educators_with_identical_names_and_web_onboarding_pages PASSED [ 70%]
tests/test_phase2_tenancy.py::test_admin_pending_notifications_and_live_members_ordering PASSED [ 71%]
tests/test_phase2_tenancy.py::test_suspend_remove_member_flow_and_status_sync_banners PASSED [ 71%]
tests/test_phase2_tenancy.py::test_alembic_migration_six_backfills_solo_orgs_and_downgrades PASSED [ 72%]
tests/test_phase3_billing_superadmin.py::test_subscription_plans_seeded_and_default_org_solo_assignments PASSED [ 73%]
tests/test_phase3_billing_superadmin.py::test_quota_hard_caps_quizzes_staff_seats_and_concurrent_candidates PASSED [ 73%]
tests/test_phase3_billing_superadmin.py::test_super_admin_rbac_kyb_suspension_plan_allocation_and_cbt_gate PASSED [ 74%]
tests/test_phase3_billing_superadmin.py::test_billing_webhook_q06_idempotency_and_signature_validation PASSED [ 75%]
tests/test_phase3_billing_superadmin.py::test_alembic_migration_seven_upgrades_seeds_backfills_and_downgrades PASSED [ 75%]
tests/test_phase4_cbt_roster.py::test_cbt_scheduling_rbac_kyb_entitlement_and_empty_quiz_guards PASSED [ 76%]
tests/test_phase4_cbt_roster.py::test_pre_exam_paper_lock_blocks_mutations_across_api_and_ssr PASSED [ 76%]
tests/test_phase4_cbt_roster.py::test_bulk_csv_q06_dry_run_preview_and_atomic_commit_multi_org_reuse PASSED [ 77%]
tests/test_phase4_cbt_roster.py::test_open_registration_approval_queue_and_deadline_enforcement PASSED [ 78%]
tests/test_phase4_cbt_roster.py::test_cbt_public_join_blocked_and_strict_time_window_checkin PASSED [ 78%]
tests/test_phase4_cbt_roster.py::test_alembic_migration_eight_cbt_tables_and_downgrade PASSED [ 79%]
tests/test_phase5_cbt_runner.py::test_negative_marking_and_five_state_nta_evaluation_rules PASSED [ 80%]
tests/test_phase5_cbt_runner.py::test_cbt_five_state_autosave_resume_and_deterministic_options PASSED [ 80%]
tests/test_phase5_cbt_runner.py::test_timer_expiry_grace_window_and_auto_finalization PASSED [ 81%]
tests/test_phase5_cbt_runner.py::test_double_submit_idempotency_delayed_result_privacy_and_legacy_route_block PASSED [ 82%]
tests/test_phase5_cbt_runner.py::test_alembic_migration_nine_cbt_responses_and_downgrade PASSED [ 82%]
tests/test_phase5_cbt_runner.py::test_cbt_save_and_next_loops_back_to_first_question PASSED [ 83%]
tests/test_phase5_cbt_runner.py::test_cbt_live_sync_anchors_and_monitors_present PASSED [ 84%]
tests/test_phase5_cbt_runner.py::test_cbt_short_answer_alias_scoring_and_migration_twelve PASSED [ 84%]
tests/test_phase6_proctor_publish_hardening.py::test_full_e2e_cbt_dress_rehearsal_proctor_publish_and_exports PASSED [ 85%]
tests/test_phase6_proctor_publish_hardening.py::test_postgresql_dialect_parity_and_alembic_migration_ten PASSED [ 86%]
tests/test_phase6_proctor_publish_hardening.py::test_security_hardening_csp_headers_rate_limiting_and_prod_secret_check PASSED [ 86%]
tests/test_phase6_proctor_publish_hardening.py::test_docs_routes_use_scoped_csp_while_app_keeps_strict_csp PASSED [ 87%]
tests/test_services.py::test_q06_pre_add_validation_quiz_empty_title PASSED [ 88%]
tests/test_services.py::test_q06_pre_add_validation_quiz_valid_clean PASSED [ 88%]
tests/test_services.py::test_q06_pre_add_validation_mcq_requires_options PASSED [ 89%]
tests/test_services.py::test_q06_pre_add_validation_mcq_answer_must_be_in_options PASSED [ 90%]
tests/test_services.py::test_q06_pre_add_validation_question_update_empty PASSED [ 90%]
tests/test_services.py::test_q06_search_before_add_quiz_duplicate_detection PASSED [ 91%]
tests/test_services.py::test_q06_search_before_add_question_duplicate_in_quiz PASSED [ 92%]
tests/test_sessions.py::test_create_session_success PASSED               [ 92%]
tests/test_sessions.py::test_create_session_quiz_not_found PASSED        [ 93%]
tests/test_sessions.py::test_student_join_session_success PASSED         [ 94%]
tests/test_sessions.py::test_student_join_duplicate_rejected PASSED      [ 94%]
tests/test_sessions.py::test_student_join_different_session_allowed PASSED [ 95%]
tests/test_sessions.py::test_student_join_ended_session_rejected PASSED  [ 96%]
tests/test_sessions.py::test_get_session_questions_omits_answers PASSED  [ 96%]
tests/test_sessions.py::test_submit_answers_and_auto_grading PASSED      [ 97%]
tests/test_sessions.py::test_duplicate_submission_rejected PASSED        [ 98%]
tests/test_sessions.py::test_submit_answers_to_ended_session_rejected PASSED [ 98%]
tests/test_sessions.py::test_submit_answers_with_unanswered_questions_succeeds PASSED [ 99%]
tests/test_sessions.py::test_session_results_analytics PASSED            [100%]

============================== warnings summary ===============================
venv\Lib\site-packages\fastapi\testclient.py:1
  D:\AU\Notes\Semester 5\TQM\Project\BBAT104_TQM_[AU-24-5271]\venv\Lib\site-packages\fastapi\testclient.py:1: StarletteDeprecationWarning: Using `httpx` with `starlette.testclient` is deprecated; install `httpx2` instead.
    from starlette.testclient import TestClient as TestClient  # noqa

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
- generated xml file: D:\AU\Notes\Semester 5\TQM\Project\BBAT104_TQM_[AU-24-5271]\test-results\automated-results.xml -
================= 152 passed, 1 warning in 150.33s (0:02:30) ==================
```

---

## 3. Automated Test Suite Matrix

### 3.1 Authentication & User Security (`tests/test_auth.py`)
*Validates instructor credential management, bcrypt hashing, and tamper-proof session cookies.*

| Test Function | Description | HTTP Code | Status |
| :--- | :--- | :---: | :---: |
| `test_register_teacher_success` | Valid registration creates user account with bcrypt password hash. | 201 | **PASS** |
| `test_register_duplicate_email_rejected` | Tier 1/3 duplicate email detection blocks registration. | 409 | **PASS** |
| `test_register_invalid_inputs` | Tier 2 validator rejects short passwords, blank names, invalid emails. | 422 | **PASS** |
| `test_login_teacher_success` | Valid credentials generate secure signed session cookie. | 200 | **PASS** |
| `test_login_invalid_password` | Incorrect password rejected with generic error message. | 401 | **PASS** |
| `test_login_nonexistent_user` | Unknown email rejected without revealing user existence. | 401 | **PASS** |
| `test_auth_me_endpoint` | Authenticated session cookie unpacks user profile safely. | 200 | **PASS** |
| `test_logout` | Logout endpoint clears session cookie and revokes access. | 200 | **PASS** |
| `test_update_profile_success` | Valid display name update persists and is reflected on `/api/auth/me`. | 200 | **PASS** |
| `test_update_profile_blank_name_rejected` | Tier 2 validator rejects blank or whitespace-only name payload. | 422 | **PASS** |
| `test_change_password_success` | Verifies current credentials, hashes new password, and re-authenticates. | 200 | **PASS** |
| `test_change_password_invalid_current_rejected` | Incorrect current password rejected with generic unauthorized error. | 401 | **PASS** |
| `test_update_profile_unauthenticated_rejected` | Unauthenticated callers cannot modify instructor profile display name. | 401 | **PASS** |
| `test_change_password_short_password_rejected` | Tier 2 validator rejects new passwords shorter than 6 characters. | 422 | **PASS** |

### 3.2 Live Session & Assessment Engine (`tests/test_sessions.py` — 12 Tests)
*Validates session lifecycles, ephemeral participant isolation, anti-duplicate join constraints, auto-grading, and analytics.*

| Test Function | Description | Result | Status |
| :--- | :--- | :--- | :---: |
| `test_create_session_success` | Generates 6-character uppercase alphanumeric session code. | `len(code) == 6` | **PASS** |
| `test_create_session_quiz_not_found` | Rejects session launch for non-existent quiz ID. | HTTP 404 | **PASS** |
| `test_student_join_session_success` | Enrolls student with name and roll number; returns participant ID. | HTTP 201 | **PASS** |
| `test_student_join_duplicate_rejected` | **Tier 1 & 3:** Duplicate roll number join rejected. | HTTP 409 Conflict | **PASS** |
| `test_student_join_different_session_allowed` | Same roll number can join distinct concurrent sessions. | HTTP 201 | **PASS** |
| `test_student_join_ended_session_rejected` | Closed sessions reject prospective student joins. | HTTP 400 Bad Request | **PASS** |
| `test_get_session_questions_omits_answers` | Assessment delivery excludes `correct_answer` field. | Key Omission Verified | **PASS** |
| `test_submit_answers_and_auto_grading` | Auto-grades MCQ, True/False, and Short Answer accurately. | 100% Score Awarded | **PASS** |
| `test_duplicate_submission_rejected` | **Tier 1 & 3:** Duplicate answer submission blocked. | HTTP 409 Conflict | **PASS** |
| `test_submit_answers_to_ended_session_rejected` | Blocks late batch submissions after session closure (`DEF-016`). | HTTP 400 Bad Request | **PASS** |
| `test_submit_answers_with_unanswered_questions_succeeds` | Permits partial submissions with skipped items (`DEF-017`). | Blank Items = 0 pts | **PASS** |
| `test_session_results_analytics` | Computes average, min, max, and question-level accuracy. | Accurate Aggregation | **PASS** |

### 3.3 Server-Side Rendered (SSR) Web Pages (`tests/test_pages.py` — 30 Tests)
*Validates full web page rendering, HTTP cache-control security, multi-instructor tenant isolation, and end-to-end browser form workflows.*

| Test Function | Description | Verification Check | Status |
| :--- | :--- | :--- | :---: |
| `test_public_pages_render` | Public routes (`/`, `/join`, `/auth/login`, `/auth/register`) return HTTP 200. | HTML MIME Header | **PASS** |
| `test_html_and_static_cache_control_headers` | Dynamic HTML routes serve `no-store` (anti-bfcache); `/static/` serves `no-cache, must-revalidate`. | HTTP Cache Headers | **PASS** |
| `test_protected_pages_redirect_unauthenticated` | Protected views redirect unauthenticated guests to `/auth/login`. | HTTP 303 Redirect | **PASS** |
| `test_dashboard_renders_for_authenticated_teacher` | Authenticated dashboard displays session monitor and quiz library. | User & Nav Present | **PASS** |
| `test_quizzes_page_renders_for_authenticated_teacher` | Authenticated quiz library displays authoring forms and list. | Form & Table Render | **PASS** |
| `test_student_web_flow` | End-to-end student flow: Join $\rightarrow$ Take $\rightarrow$ Submit $\rightarrow$ Scorecard. | Scorecard Renders 100% | **PASS** |
| `test_join_form_duplicate_preserves_student_name_and_clears_id` | Duplicate enrollment keeps `student_name`, clears & autofocuses Roll No. (`DEF-014`). | Sticky SSR Form | **PASS** |
| `test_session_results_page_renders_live_sync_monitor` | Active session analytics renders `#sessionResultsMonitor` and polling anchors (`DEF-015`). | Telemetry Anchors | **PASS** |
| `test_take_page_and_submit_redirects_when_session_ended` | Ended session redirects `/take` and `/submit` to `/join?ended=...` (`DEF-016`). | HTTP 303 Eviction | **PASS** |
| `test_create_quiz_web_form` | Web form creates quiz and intercepts duplicate title submission. | Flash Danger Alert | **PASS** |
| `test_add_question_web_form` | Web form adds MCQ, True/False, and Short Answer questions. | All 3 Types Display | **PASS** |
| `test_profile_page_renders_for_authenticated_teacher` | Authenticated profile displays account overview, activity stats, and forms. | Profile & Stats Present | **PASS** |
| `test_profile_update_display_name_web_form` | Web form updates teacher display name and returns success flash. | Success Flash Alert | **PASS** |
| `test_profile_update_display_name_blank_rejected` | Tier 2 validator rejects blank name submission via HTML form. | Danger Flash Alert (400) | **PASS** |
| `test_profile_change_password_web_form` | Web form updates teacher password and confirms success. | Success Flash Alert | **PASS** |
| `test_profile_change_password_mismatch_rejected` | Web form rejects mismatched new password and confirmation. | Danger Flash Alert (400) | **PASS** |
| `test_registration_greeting_and_empty_dashboard_isolation` | New user sees `Welcome, [Name]` and isolated empty dashboard (`DEF-010`, `DEF-011`). | Zero Cross-Tenant Leak | **PASS** |
| `test_returning_instructor_login_greeting` | Returning user login renders `Welcome back, [Name]` (`DEF-010`). | Onboarding Flag | **PASS** |
| `test_multi_instructor_quiz_authorization_guard` | Blocks non-owner instructor from deleting, viewing questions, or launching sessions (`DEF-011`). | HTTP 403 Forbidden | **PASS** |
| `test_dashboard_and_profile_stats_consistency_for_new_instructor` | Dashboard and Profile consistently return `0` across all 4 metrics (`DEF-012`). | SSOT Parity | **PASS** |
| `test_dashboard_and_profile_stats_consistency_with_activity` | Active dashboard and profile metrics match identically via `get_instructor_stats()` (`DEF-012`). | SSOT Parity | **PASS** |
| `test_quiz_creation_rejects_multi_space_and_casing_duplicates` | Blocks quiz titles differing only by multiple internal spaces or case (`DEF-013`). | HTTP 400 Alert | **PASS** |
| `test_quiz_title_whitespace_canonicalization` | Multiple internal spaces collapse to single spaces upon persistence (`DEF-013`). | Canonical Title | **PASS** |
| `test_question_creation_rejects_multi_space_and_casing_duplicates` | Blocks intra-quiz questions differing only by spacing or case (`DEF-013`). | HTTP 400 Alert | **PASS** |
| `test_join_page_renders_roll_no_confirmation_modal_hooks` | Verifies `/join` renders `#confirmModal` Poka-Yoke Roll No. hooks (`FR-MODE-01`). | Modal Hooks Present | **PASS** |
| `test_quiz_library_renders_three_modes_and_gates_cbt_launch` | Verifies 3-mode radio options (`learning`, `class_test`, `cbt`) and ad-hoc CBT block. | 3 Modes & Gate | **PASS** |
| `test_session_code_copy_resets_via_canonical_code_and_css_class` | Verifies clicking `#sessionCodeBadge` flashes `Copied!` briefly via CSS class and restores canonical PIN (`DEF-023`). | 1 s Timed Flash | **PASS** |
| `test_dashboard_and_quiz_library_surface_live_sessions_and_poka_yoke_guard` | Verifies `_quiz_session_actions.html` shows `View Live` + gated `+ New Session` modal when live session exists (`DEF-023`). | State-Aware Actions | **PASS** |
| `test_learning_mode_take_page_renders_auto_advance_without_next_button` | Verifies Learning Mode auto-advances cleanly 1.5 s after answer feedback (`DEF-023`). | Auto-Advance Runner | **PASS** |
| `test_short_answer_multiple_accepted_answers_ssr_authoring_and_grading` | Authoring multi-alias Short Answer via SSR form and verifying alias match evaluation (`3fed912`). | Multi-Alias SSR | **PASS** |

### 3.4 REST API & CRUD Operations (`tests/test_api.py`)
*Validates all backend REST endpoints under automated HTTP payloads.*

| Test Function | Method & Route | Target Scenario | Status |
| :--- | :--- | :--- | :---: |
| `test_api_create_quiz_success` | `POST /api/quizzes` | Create new quiz with sanitized title. | **PASS** |
| `test_api_q06_pre_add_validation_rejects_empty_title` | `POST /api/quizzes` | Rejects empty or whitespace title (422). | **PASS** |
| `test_api_q06_search_before_add_rejects_duplicate_quiz` | `POST /api/quizzes` | Rejects duplicate title across quizzes (409). | **PASS** |
| `test_api_list_quizzes` | `GET /api/quizzes` | Lists all quizzes in system. | **PASS** |
| `test_api_update_quiz` | `PUT /api/quizzes/{id}` | Updates existing quiz title and description. | **PASS** |
| `test_api_delete_quiz` | `DELETE /api/quizzes/{id}` | Deletes quiz and cascades removal. | **PASS** |
| `test_api_add_and_list_question` | `POST /api/quizzes/{id}/questions` | Adds question to quiz and lists questions. | **PASS** |
| `test_api_q06_search_before_add_rejects_duplicate_question` | `POST /api/quizzes/{id}/questions` | Rejects duplicate prompt in same quiz (409). | **PASS** |
| `test_api_q06_pre_add_validation_question_options` | `POST /api/quizzes/{id}/questions` | Rejects MCQ with $<2$ options (422). | **PASS** |
| `test_api_update_question` | `PUT /api/questions/{id}` | Modifies question prompt and points. | **PASS** |
| `test_api_delete_question` | `DELETE /api/questions/{id}` | Deletes specific question record. | **PASS** |
| `test_api_update_question_rejects_answer_not_in_options` | `PUT /api/questions/{id}` | Rejects MCQ answer not in option set (409). | **PASS** |
| `test_api_update_quiz_rejects_duplicate_title` | `PUT /api/quizzes/{id}` | Rejects update conflicting with another quiz (409). | **PASS** |
| `test_api_update_question_rejects_duplicate_text` | `PUT /api/questions/{id}` | Rejects update conflicting with another question (409). | **PASS** |
| `test_api_short_answer_multiple_accepted_answers_and_guards` | `POST/PUT /api/...` | Stores up to 10 normalized aliases and blocks invalid bounds (`422`). | **PASS** |

### 3.5 Database & Referential Integrity (`tests/test_database.py`)
*Validates relational constraints at the persistence layer.*

| Test Function | Target Constraint | Storage Level Verification | Status |
| :--- | :--- | :--- | :---: |
| `test_tables_created_successfully` | Schema Initialization | All 16 ORM tables initialized with PKs & constraints. | **PASS** |
| `test_alembic_migration_five_normalizes_assessment_to_class_test` | Alembic #5 Mode Migration | Verifies `assessment` rows cleanly upgrade/downgrade to `class_test`. | **PASS** |
| `test_foreign_key_cascade_deletion` | Referential Integrity | Deleting quiz cascades to questions/submissions. | **PASS** |
| `test_q06_unique_session_code_constraint` | `UNIQUE(session_code)` | Rejects session code collision with IntegrityError. | **PASS** |
| `test_q06_unique_participant_per_session_constraint` | Composite `UNIQUE(session_id, student_identifier)` | Rejects duplicate student enrollment in same session. | **PASS** |
| `test_user_repository_update_profile_and_password` | Profile Persistence & Security | Verifies display name updates, whitespace trimming, and password hash updates. | **PASS** |

### 3.6 Automated Grading Engine (`tests/test_grading.py`)
*Validates customer-focused input tolerance and grading precision.*

| Test Function | Grading Tolerance Verified | Example Evaluated | Status |
| :--- | :--- | :--- | :---: |
| `test_short_answer_case_insensitivity` | Case-insensitive string matching | `"python" == "Python" == "PYTHON"` | **PASS** |
| `test_short_answer_whitespace_trimming` | Leading and trailing whitespace stripping | `"  Japan  " == "Japan"` | **PASS** |
| `test_short_answer_incorrect` | Correct score rejection on incorrect answers | `"Tokyo" != "Kyoto"` (0 pts) | **PASS** |
| `test_true_false_evaluation` | Boolean normalized string evaluation | `"True" == "true" == "1"` | **PASS** |
| `test_short_answer_multiple_accepted_aliases_and_whitespace` | Case-insensitive, multi-space-safe multi-alias evaluation | `"ishikawa diagram"` matches primary `"Fishbone"` via `accepted_answers` | **PASS** |

### 3.7 Pre-Add Validation & Search-Before-Add Services (`tests/test_services.py`)
*Validates the Pydantic validator models and application service layer.*

| Test Function | Architecture Tier | Target Verification | Status |
| :--- | :---: | :--- | :---: |
| `test_q06_pre_add_validation_quiz_empty_title` | Tier 2 (Pre-Add) | Rejects blank title before DB access. | **PASS** |
| `test_q06_pre_add_validation_quiz_valid_clean` | Tier 2 (Pre-Add) | Trims surrounding spaces on title/description. | **PASS** |
| `test_q06_pre_add_validation_mcq_requires_options` | Tier 2 (Pre-Add) | Rejects MCQ when options list is None. | **PASS** |
| `test_q06_pre_add_validation_mcq_answer_must_be_in_options` | Tier 2 (Pre-Add) | Rejects answer not present in declared options. | **PASS** |
| `test_q06_pre_add_validation_question_update_empty` | Tier 2 (Pre-Add) | Rejects whitespace updates on question text/answer. | **PASS** |
| `test_q06_search_before_add_quiz_duplicate_detection` | Tier 3 (Service) | Case-insensitive title search blocks duplicate. | **PASS** |
| `test_q06_search_before_add_question_duplicate_in_quiz` | Tier 3 (Service) | Question search within quiz blocks duplicate. | **PASS** |

### 3.8 Dual Assessment Modes & Powerup Integration (`tests/test_game_modes.py`)
*Validates mode selection, real-time streak scoring, powerup drops, spaced second chance cooldown, and student AJAX routes.*

| Test Function | Target Scenario | Result / Assertion | Status |
| :--- | :--- | :--- | :---: |
| `test_quiz_creation_with_modes` | Learning Mode vs Class Test / CBT Modes | Mode field persists cleanly (`learning`, `class_test`, `cbt`). | **PASS** |
| `test_cbt_mode_adhoc_pin_launch_requires_controller_scheduling` | Ad-hoc CBT PIN block | Ad-hoc `cbt` session creation returns HTTP 403 pointing to `/controller/cbt`. | **PASS** |
| `test_teacher_form_creates_learning_quiz` | HTML web form creates Learning Mode quiz | Form redirects (303) and saves `mode="learning"`. | **PASS** |
| `test_api_answer_submission_streak_rewards` | Sequential streaks: 1 $\rightarrow$ 2 $\rightarrow$ 3 triggers powerup drop | Unlocks powerup, resets streak, sets peak=3. | **PASS** |
| `test_api_streak_reset_on_incorrect_answer` | Missed question resets streak to 0 | Streak=0, logged in `missed_questions_count`. | **PASS** |
| `test_api_powerup_forbidden_in_assessment_mode` | Powerup activation in Assessment Mode | Strictly blocked with HTTP 403 Forbidden. | **PASS** |
| `test_api_powerup_5050_elimination` | 50:50 distractor elimination on MCQ | Eliminates 2 wrong choices, keeps correct answer. | **PASS** |
| `test_api_powerup_double_surge_multiplier` | Double Surge activation and scoring | Multiplier=2, subsequent answer yields 2× points. | **PASS** |
| `test_api_second_chance_cooldown_and_single_submission` | 3-question cooldown gap & Q06 database integrity | Gap $<3$ rejected (400); Gap $\ge 3$ accepts retry, updates single submission row (0 duplicate rows). | **PASS** |
| `test_web_ajax_endpoints_integration` | Student web bridge (`/session/{code}/...`) | Status and answer AJAX endpoints return HTTP 200. | **PASS** |

### 3.9 Game Engine & Spaced Retrieval Service Logic (`tests/test_game_service.py` — 12 Test Items / 10 Functions)
*Validates deterministic shuffling, powerup inventory limits, distinct drop progression, and mathematical models.*

| Test Function | Target Scenario | Result / Assertion | Status |
| :--- | :--- | :--- | :---: |
| `test_deterministic_option_shuffling` | Reproducible shuffling per student / question / attempt | Attempt 1 identical; Attempt 2 distinct permutation. | **PASS** |
| `test_streak_increment_and_powerup_award` | 3 consecutive correct answers award powerup | Inventory populated, streak counter reset. | **PASS** |
| `test_hard_cap_maximum_3_powerups` | Upper Specification Limit (USL) = 3 powerups max | Maximum 3 powerups awarded; additional streaks give 0. | **PASS** |
| `test_wrong_answer_resets_streak_and_logs_missed` | Incorrect answer handling | Streak drops to 0, question placed in recovery pool. | **PASS** |
| `test_spaced_second_chance_cooldown` | Gap rule ($current - missed \ge 3$) | Cooldown enforced before gap; eligible after gap. | **PASS** |
| `test_second_chance_single_submission_update_q06` | Q06 Single-Submission Guarantee | SQL UPDATE executes; composite UNIQUE intact. | **PASS** |
| `test_fifty_fifty_powerup` | Distractor reduction algorithm | 2 incorrect options removed; inventory decremented. | **PASS** |
| `test_double_surge_powerup` | Multiplier application | Active effect applied once and cleanly cleared. | **PASS** |
| `test_assessment_mode_strictly_forbids_powerups_and_retries` *(param: `class_test`, `assessment`, `cbt`)* | Non-learning Mode enforcement | Raises `HTTPException(403)` on powerup or retry across all 3 aliases. | **PASS** |
| `test_consecutive_streaks_award_distinct_powerups` | Distinct powerup drops across streaks (drawing without replacement) | Consecutive 3-streaks award distinct powerups (`50:50`, `Double Surge`, `Second Chance`). | **PASS** |

### 3.10 Multi-Tenant SaaS, Billing, CBT Roster, 5-State Runner, Proctor & Diagnostics (`v3.0–v3.1`)
*Validates multi-tenant RBAC, India-first INR billing quotas, plan-gated CBT/Proctor entitlements, live workspace/CBT synchronization, CSV roster Q06 checks, server timer, proctoring, `/docs` scoped CSP, multi-alias grading, Assessment Diagnostic Reports, and PostgreSQL parity (`53` new tests added since the `99`-test `v2.0` baseline: `41` across `7` new modules + `12` in existing modules = `152/152` across `16` test modules):*

| Suite / Module | Tests | Key Verified Behaviors | Status |
| :--- | :---: | :--- | :---: |
| `tests/test_diagnostics.py` (`v3.1` new) | 5 | Question `topic` normalization (`<= 80` chars), `DiagnosticService` `< 50%` / `50–74%` / `>= 75%` rubric & Pareto ordering, Classroom + CBT REST/SSR diagnostics + unattempted counts, RFC-4180 CSV & block-paginated PDF downloads, Alembic Migration `#13` (`f4a9c2e81b15`) & PG `--sql` parity | **PASS** |
| `tests/test_pages.py` (`v3.0–v3.1` additions) | 6 | `/join` `#confirmModal` (`TC-MAN-28`), Solo CBT gating (`402`), 1 s `#sessionCodeBadge` copy flash, `View Live` / `+ New Session` guard, Learning 1.5 s auto-advance (`DEF-023`), SSR multi-alias Short Answer authoring | **PASS** |
| `tests/test_entitlements_and_inr_pricing.py` | 5 | Indian (`en-IN`) INR formatting (`₹0`–`₹19,999`), `/institution/billing` `white-space: nowrap` INR UI, non-CBT tier (`free_trial`/`solo`/`starter`) UI hiding + `402` blocks + `<code>/join</code>`, `SOLO` badge sync (`DEF-023`), Migration `#11` | **PASS** |
| `tests/test_phase2_tenancy.py` | 8 | Org creation + canonical `409` dedupe, scoped titles, invite rotation, join code RBAC, Solo 1-seat, admin pending badges/ordering, suspend/`[Remove]`/sync + `/auth/register` onboarding recovery (`DEF-024`), Migration `#6` | **PASS** |
| `tests/test_phase3_billing_superadmin.py` | 5 | Seeded plans, hard quota caps (`402`/`403`), Super Admin KYB + suspension, webhook `idempotency_key`, Migration `#7` | **PASS** |
| `tests/test_phase4_cbt_roster.py` | 6 | CBT schedule KYB/trial gates, `paper_locked` edit block (`409`), CSV dry-run Q06 preview, open reg, time window, Migration `#8` | **PASS** |
| `tests/test_phase5_cbt_runner.py` | 8 | Negative marking & NTA 5-state rules, autosave + reload resume, server UTC grace auto-finalize, `403` pre-publish, Q4-to-Q1 `Save & Next` wrap, 3-screen live CBT sync (`DEF-025`), CBT multi-alias `short_answer` scoring & Migration `#12` (`d8a4c2f9e107`) | **PASS** |
| `tests/test_phase6_proctor_publish_hardening.py` | 4 | Full E2E dress rehearsal (Proctor warn/extend/force-submit + Publish + CSV/PDF), PG `--sql` parity (`0 NOCASE`, Migration `#10`), CSP3/`429`/prod secret, scoped `/docs` & `/redoc` CSP (`DEF-026`) | **PASS** |

---

## 4. Manual Test Execution Evidence Log

All 36 structured manual test cases specified in `docs/manual-test-plan.md` were executed interactively in live browser sessions and verified:

| Test ID | Category | Scenario Tested | Input Data | Observed Outcome | Status |
| :--- | :--- | :--- | :--- | :--- | :---: |
| **TC-MAN-01** | Account Registration | New Instructor Account | `Prof. Jane Doe`, `jane.doe@example.edu`, `password123` | Redirected to `/dashboard`; user pill `👤 Prof. Jane Doe` shown. | **PASS** |
| **TC-MAN-02** | Duplicate Prevention | Duplicate Instructor Email | `jane.doe@example.edu` | Blocked; red alert: `An account with email 'jane.doe@example.edu' already exists.` | **PASS** |
| **TC-MAN-03** | Account & Identity | Profile Accordion, AJAX Display Name & Password Lifecycle | Toggle accordion, update name via AJAX, change password | 2×2 stats mirror Dashboard SSOT (`DEF-012`); zero full reload on updates; live avatar/navbar sync; mismatched passwords rejected. | **PASS** |
| **TC-MAN-04** | Authoring | Quiz Creation with Mode Selector | Title: `Statistical Process Control Mastery` (`assessment`/`class_test`) | Created quiz successfully; appears with mode badge and `0 questions` in library. | **PASS** |
| **TC-MAN-05** | Duplicate Prevention | Learning Mode & Canonical Duplicate Quiz Title | Title: `   statiStical   pRocess   coNtrol   masTery   ` | Intercepted (`DEF-013`); danger banner: `A quiz with title '...' already exists.` | **PASS** |
| **TC-MAN-06** | Question Authoring | MCQ, True/False, Short Answer | MCQ, T/F, Short Answer (`X-bar`, `True`, `Binomial`) | All 3 questions render with badges, correct points, and green answers. | **PASS** |
| **TC-MAN-07** | Poka-Yoke | Destructive Confirmation Modal | Click `Delete` on quiz / question | Modal prompt intercepted submit; `Cancel` preserved record; `Confirm` cascaded cleanly. | **PASS** |
| **TC-MAN-08** | Session Admin | Launch Live Session | Quiz from library | Generates 6-char code; redirects to live leaderboard monitor (`/sessions/{id}/results`). | **PASS** |
| **TC-MAN-09** | Student Entry & Lifecycle | Zero-Friction Join & Session Eviction (`DEF-016`) | `Marcus Vance`, `ME-2024-001` | Joins without account (`correct_answer` omitted); ending session immediately evicts `/take` & `/submit` to `/join?ended=...`. | **PASS** |
| **TC-MAN-10** | Duplicate Prevention | Duplicate Enrollment & Sticky Form (`DEF-014`) | Re-enter `ME-2024-001` in active room | Second join rejected (`409` / alert); Name preserved while Roll No. clears & autofocuses. | **PASS** |
| **TC-MAN-11** | Integrity | Deterministic Option Shuffling | Student A vs. Student B + refresh | Distinct option orders per participant; Student A's permutation remains identical across refreshes. | **PASS** |
| **TC-MAN-12** | Evaluation & Poka-Yoke | Batch Submission, Optional Skips (`DEF-017`) & Submit Lock | Answer Q1, skip Q2–Q3, confirm submit | Submits without `required` blocks; double-submit button disables; blank items score `0 pts`; repeat `/submit` blocked (`409`). | **PASS** |
| **TC-MAN-13** | Mode Governance | Strict Prohibition of Powerups in Summative Modes | `POST /session/{code}/powerup` in `class_test` | Powerup Dock hidden; forged powerup request strictly rejected with `HTTP 403 Forbidden`. | **PASS** |
| **TC-MAN-14** | Gamification | Learning Mode Streaks & Powerups | 3 consecutive correct answers | Streak flame counter increments (🔥 1 $\rightarrow$ 2 $\rightarrow$ 3), celebratory chime plays, powerup unlock notice pops up, badge drops into dock. | **PASS** |
| **TC-MAN-15** | Error Recovery | Spaced Second Chance 3-Q Cooldown | Miss Q0, advance to Q3, activate Second Chance | Second Chance unlocks only after 3 questions gap; modal renders Q0 with reshuffled options; correct answer updates existing score. | **PASS** |
| **TC-MAN-16** | Audio Synthesizer | Web Audio Tone & Volume Controls | Toggle `Sound ON` / `Sound OFF` | Audio mute state persists in `localStorage`; synthesized chimes play on demand using native browser `AudioContext`. | **PASS** |
| **TC-MAN-17** | Powerup Engine | Streak Reward Trigger Threshold | Answer 3 consecutive questions | Reaching threshold of 3 triggers powerup drop; streak resets to 0; inventory badge increments to `(1)`. | **PASS** |
| **TC-MAN-18** | Distractor Elimination | 50:50 Powerup Activation | Click `50:50` on 4-option MCQ | Exactly 2 incorrect choices receive class `.eliminated` (struck through & disabled); correct option remains enabled. | **PASS** |
| **TC-MAN-19** | Scoring Multiplier | Double Surge 2× Points | Click `Double Surge` | Golden pulse glow activates; subsequent correct answer awards 2× points; multiplier clears after evaluation. | **PASS** |
| **TC-MAN-20** | Error Recovery | Spaced Retrieval Cooldown Gap | Miss question 0, test at gap 1, 2, 3 | Button disabled at gap 1 and 2; green pulse unlocks at gap 3, preventing rote retry and promoting spaced learning. | **PASS** |
| **TC-MAN-21** | Relational Integrity | In-Place Submission Update (Q06) | Submit correct Second Chance answer | Modal confirms redemption; points awarded; existing single `Submission` row updated without duplicate records. | **PASS** |
| **TC-MAN-22** | Fallback Recovery | Final Redemption Round | Finish quiz with unused Second Chance | Quiz Complete screen displays `Final Redemption Round Available!`; allows student to redeem missed questions before viewing final results. | **PASS** |
| **TC-MAN-23** | Instructor Analytics | Live Leaderboard & Learning Columns | Access `/sessions/{id}/results` | Table conditionally renders Peak Streak (🔥), Powerups Used, and Retries columns when session is in Learning Mode. | **PASS** |
| **TC-MAN-24** | Student Scorecard | Comprehensive Evaluation Review | View `/session/{code}/results` | Displays Total Score, Accuracy Rate, Peak Streak, and itemized question breakdown with points awarded. | **PASS** |
| **TC-MAN-25** | Standards & Security | Content Security Policy (CSP Level 3) | Audit browser developer console | Zero inline event violations; zero `eval()` warnings; all interactions bound via DOM event delegation. | **PASS** |
| **TC-MAN-26** | Ergonomics | Viewport Responsiveness | Test 375px (Mobile) to 1280px (Desktop) | Powerup dock wraps gracefully; touch targets $\ge 44\text{px}$; tables scroll horizontally without breaking container margins. | **PASS** |
| **TC-MAN-27** | SaaS Onboarding | 3-Tab Switcher & Org Signup + Billing Quota | `QA Tech University`, `/institution/billing` | Tabs switch cleanly via JS; `/dashboard?registered=true` & `Free Trial` quota meters (`1/3`, `0/25`, `0/50`) render. | **PASS** |
| **TC-MAN-28** | Poka-Yoke Join | `/join` Roll No. Confirmation Modal | `USR2QF`, `Riya QA`, `RN-101` | `#confirmModal` highlights `RN-101`; Cancel closes modal safely; Confirm enters `/session/USR2QF/take`. | **PASS** |
| **TC-MAN-29** | Super Admin KYB | Two-Key CBT Eligibility Gate | `sa@quizzup.io` verifies & allocates `institutional_pro` | Audit Trail records KYB verification & plan grant; `CBT Eligible: YES` updates live. | **PASS** |
| **TC-MAN-30** | CBT Roster & Lock | Schedule, Paper Lock (`HTTP 409` / Danger Alert), CSV Upload | Upload `qa_roster.csv` -> Dry-Run -> Commit -> Try adding Q3 | Dry-run previews `2 valid row(s), 0 error(s)`; `ADM-...` Admit Codes issued; locked CBT paper blocks new questions. | **PASS** |
| **TC-MAN-31** | CBT 5-State Runner | Timer, Save & Next, Mark Review & Next, Page Reload | `YUCS9G` + `ADM-YUCS9G-E6066E` on `/cbt/.../take` | Live UTC timer (`00:29:59`->`00:29:32`) & Green/Purple+Check palette persist across `page.reload()`; `/submitted` conceals marks. | **PASS** |
| **TC-MAN-32** | Live Proctoring | Telemetry Grid & Anomaly Logging | `/proctor/sessions/2` | Candidate monitor shows live `submitted`/`not_started` states and recorded `tab_blur` anomaly flag cleanly. | **PASS** |
| **TC-MAN-33** | Official Publish & Exports | Controller Sign-Off & Gradebook CSV/PDF Downloads | `/controller/sessions/2` | Gradebook calculates `3 / 8` (`+4 - 1`); **Publish Official Results** unlocks release; CSV (`341` B) & PDF (`1232` B) return `200`. | **PASS** |
| **TC-MAN-34** | Published Scorecard & CSS | Unlocked Scorecard + Desktop/Mobile Visual Audit | `/cbt/YUCS9G/result?admit_code=ADM-YUCS9G-E6066E` | Displays `3 / 8` (`37.5%`), `Negative Marks Deducted: -1`, white-on-purple `Join Quiz` CTA & red `WRONG: 1` badge with 0 console/CSP errors. | **PASS** |
| **TC-MAN-35** | Multi-Alias Authoring | Short Answer Accepted Synonyms & Topic Tag | Authoring UI + Learning/CBT grading | Primary + accepted aliases (`Fishbone Diagram`) both evaluate cleanly (`100%` match); `topic` tag persists & normalizes safely. | **PASS** |
| **TC-MAN-36** | Diagnostic Report & Exports | Student/Topic Pareto Matrix, Cross-Filter & CSV/PDF | `/sessions/{id}/diagnostics`, `/controller/sessions/{id}/diagnostics` | `< 50%` / `50–74%` / `>= 75%` rubric pills, clickable Weak-Topic & Student filters, CSV download & block-paginated PDF (zero split blocks) verified. | **PASS** |

> **Additional Automated Suites (`v3.0–v3.1`, 53 tests added over the 99-test `v2.0` baseline for 152/152 across 16 modules):**
> `tests/test_diagnostics.py` (5), `tests/test_entitlements_and_inr_pricing.py` (5), `tests/test_phase2_tenancy.py` (8), `tests/test_phase3_billing_superadmin.py` (5), `tests/test_phase4_cbt_roster.py` (6), `tests/test_phase5_cbt_runner.py` (8), `tests/test_phase6_proctor_publish_hardening.py` (4) [= 41], plus `12` additions (`+6` in `test_pages.py`, `+2` in `test_game_service.py`, and `+1` each in `test_api.py`, `test_database.py`, `test_game_modes.py`, `test_grading.py`).

---

## 5. Requirements Traceability Matrix

| Requirement ID | Specification | Automated Test | Manual Test | Verification Status |
| :--- | :--- | :--- | :---: | :---: |
| **VoS-21 / FR-AUTH-01** | Instructor Registration & Onboarding Greeting | `test_register_teacher_success`, `test_registration_greeting_and_empty_dashboard_isolation` | `TC-MAN-01` | **VERIFIED** |
| **VoS-21 / FR-AUTH-02** | Duplicate Email Rejection & Signed Auth | `test_register_duplicate_email_rejected`, `test_returning_instructor_login_greeting` | `TC-MAN-02` | **VERIFIED** |
| **VoS-21 / FR-AUTH-03** | Tamper-Proof Cookie & Anti-bfcache Security | `test_auth_me_endpoint`, `test_logout`, `test_html_and_static_cache_control_headers` | `TC-MAN-25` | **VERIFIED** |
| **VoS-18 / FR-15** | Profile Settings, Password Change & Stats SSOT | `test_update_profile_success`, `test_dashboard_and_profile_stats_consistency_with_activity` | `TC-MAN-03` | **VERIFIED** |
| **VoS-01 / FR-01** | Quiz Creation, Canonical Whitespace & Tenant Isolation | `test_create_quiz_web_form`, `test_quiz_title_whitespace_canonicalization`, `test_multi_instructor_quiz_authorization_guard` | `TC-MAN-04` | **VERIFIED** |
| **VoS-01 / FR-Q3** | Duplicate Quiz Title Rejection (Multi-Space/Case) | `test_q06_search_before_add_quiz_duplicate_detection`, `test_quiz_creation_rejects_multi_space_and_casing_duplicates` | `TC-MAN-05` | **VERIFIED** |
| **VoS-02 / FR-05** | Multi-Type Question Authoring & Validation | `test_add_question_web_form`, `test_q06_pre_add_validation_mcq_requires_options` | `TC-MAN-06` | **VERIFIED** |
| **VoS-02 / FR-Q3** | Scoped Duplicate Prompt Rejection | `test_q06_search_before_add_question_duplicate_in_quiz`, `test_question_creation_rejects_multi_space_and_casing_duplicates` | `TC-MAN-06` | **VERIFIED** |
| **VoS-03 / FR-Q4** | Deletion & Termination Modal Confirmation | `test_api_delete_quiz`, `test_api_delete_question` + DOM handler audit | `TC-MAN-07` | **VERIFIED** |
| **VoS-06 / FR-09** | Unique Session PIN & Closed-Session Eviction | `test_q06_unique_session_code_constraint`, `test_take_page_and_submit_redirects_when_session_ended` | `TC-MAN-08`, `TC-MAN-09` | **VERIFIED** |
| **VoS-06 / FR-10** | Ephemeral Student Join & Sticky Collision Guard | `test_student_join_session_success`, `test_student_join_duplicate_rejected`, `test_join_form_duplicate_preserves_student_name_and_clears_id` | `TC-MAN-09`, `TC-MAN-10` | **VERIFIED** |
| **VoS-11 / NFR-01** | Hidden Answer Keys & Deterministic Shuffling | `test_get_session_questions_omits_answers`, `test_deterministic_option_shuffling`, `test_foreign_key_cascade_deletion` | `TC-MAN-11` | **VERIFIED** |
| **VoS-05 / FR-12** | Automated Normalized & Skip-Tolerant Grading | `test_submit_answers_and_auto_grading`, `test_short_answer_case_insensitivity`, `test_submit_answers_with_unanswered_questions_succeeds` | `TC-MAN-12` | **VERIFIED** |
| **VoS-06 / FR-11** | Duplicate Submission Block | `test_duplicate_submission_rejected` | `TC-MAN-12` | **VERIFIED** |
| **VoS-04 / FR-14** | Live Sync Session Analytics & Leaderboard | `test_session_results_analytics`, `test_session_results_page_renders_live_sync_monitor` | `TC-MAN-23` | **VERIFIED** |
| **VoS-19 / FR-16** | Dual Assessment Modes (Learning vs Assessment) | `test_quiz_creation_with_modes`, `test_assessment_mode_strictly_forbids_powerups_and_retries` | `TC-MAN-13`, `TC-MAN-14`, `TC-MAN-16` | **VERIFIED** |
| **VoS-20 / FR-17** | Gamified Powerups & Spaced Retrieval Engine | `test_api_answer_submission_streak_rewards`, `test_consecutive_streaks_award_distinct_powerups`, `test_api_second_chance_cooldown_and_single_submission` | `TC-MAN-15`, `TC-MAN-17`–`22` | **VERIFIED** |
| **VoS-07 / FR-13** | Student Scorecard & Evaluation Breakdown | `test_student_web_flow` | `TC-MAN-24` | **VERIFIED** |
| **VoS-22 / FR-MODE-01** | 3-Mode Taxonomy & `/join` Roll No. Confirmation Modal | `test_join_page_renders_roll_no_confirmation_modal_hooks`, `test_cbt_mode_adhoc_pin_launch_requires_controller_scheduling` | `TC-MAN-28` | **VERIFIED** |
| **VoS-23..24 / FR-INST-01..04** | Multi-Tenant Org & Solo Onboarding, Invites & Scoped Titles | `tests/test_phase2_tenancy.py` (`8` tests) | `TC-MAN-27` | **VERIFIED** |
| **VoS-25..26 / FR-SUB-01..03** | Super Admin KYB Gate, Plan Quotas & Webhook Idempotency | `tests/test_phase3_billing_superadmin.py` (`5` tests) | `TC-MAN-29` | **VERIFIED** |
| **VoS-27..28 / FR-CBT-01..03** | CSV Dry-Run Q06 Roster, Admit Cards & Pre-Exam Paper Lock | `tests/test_phase4_cbt_roster.py` (`6` tests) | `TC-MAN-30` | **VERIFIED** |
| **VoS-29..30 / FR-CBT-04..06** | Server UTC Timer, NTA 5-State Palette, Autosave & Aliases | `tests/test_phase5_cbt_runner.py` (`8` tests), `test_short_answer_multiple_accepted_aliases_and_whitespace` | `TC-MAN-31`, `TC-MAN-35` | **VERIFIED** |
| **VoS-31..33 / FR-PROCTOR & NFR-10** | Live Proctor Telemetry, Official Publish, Exports & PG Parity | `tests/test_phase6_proctor_publish_hardening.py` (`4` tests) | `TC-MAN-32..34` | **VERIFIED** |
| **FR-14 / FR-CTRL-02** | Assessment Diagnostic Report & CSV/PDF Pareto Exports | `tests/test_diagnostics.py` (`5` tests, incl. Migration `#13` PG `--sql`) | `TC-MAN-36` | **VERIFIED** |

---

## 6. How to Reproduce All Verifications

1. **Activate Virtual Environment:**
   ```powershell
   .\venv\Scripts\activate
   ```
2. **Execute Full Automated Test Suite with JUnit Export:**
   ```powershell
   pytest tests/ --junitxml=test-results/automated-results.xml -v
   ```
3. **Launch Server for Interactive Verification:**
   ```powershell
   python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --reload
   ```
   Navigate to `http://127.0.0.1:8000/docs` for API exploration or `http://127.0.0.1:8000/` for the web UI.
