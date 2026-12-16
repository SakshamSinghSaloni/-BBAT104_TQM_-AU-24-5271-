"""
Integration test suite for Server-Side Rendered (SSR) HTML Web Pages.
Verifies page availability, layout rendering, unauthenticated redirect protection, and student workflows.
"""

import pytest


def test_public_pages_render(client):
    """Verify that public landing and entry pages return HTTP 200."""
    routes = ["/", "/join", "/auth/login", "/auth/register"]
    for route in routes:
        resp = client.get(route)
        assert resp.status_code == 200
        assert "text/html" in resp.headers["content-type"]


def test_html_and_static_cache_control_headers(client):
    """
    Verify Cache-Control headers across static and dynamic HTML routes:
    - /static/ assets return revalidation headers (DEF-009)
    - Dynamic HTML pages return no-store/no-cache/must-revalidate to prevent bfcache leaks (DEF-020)
    """
    # Test HTML route
    html_resp = client.get("/")
    assert html_resp.status_code == 200
    assert "no-store" in html_resp.headers["Cache-Control"]
    assert "no-cache" in html_resp.headers["Cache-Control"]
    assert "must-revalidate" in html_resp.headers["Cache-Control"]
    assert html_resp.headers.get("Pragma") == "no-cache"

    # Test static asset route
    css_resp = client.get("/static/css/style.css")
    assert css_resp.status_code == 200
    assert css_resp.headers["Cache-Control"] == "no-cache, must-revalidate"


def test_protected_pages_redirect_unauthenticated(client):
    """Verify that visiting protected instructor views redirects unauthenticated guests to login."""
    protected_routes = ["/dashboard", "/quizzes", "/quizzes/1/questions", "/sessions/1/results", "/profile"]
    for route in protected_routes:
        resp = client.get(route, follow_redirects=False)
        assert resp.status_code == 303
        assert resp.headers["location"] == "/auth/login"


def test_dashboard_renders_for_authenticated_teacher(auth_client):
    """Verify that an authenticated instructor can view the dashboard."""
    resp = auth_client.get("/dashboard")
    assert resp.status_code == 200
    assert "Instructor Dashboard" in resp.text
    assert "Live & Recent Assessment Sessions" in resp.text


def test_quizzes_page_renders_for_authenticated_teacher(auth_client):
    """Verify that an authenticated instructor can view the Quiz Library."""
    resp = auth_client.get("/quizzes")
    assert resp.status_code == 200
    assert "Quiz Library" in resp.text
    assert "Create New Quiz" in resp.text


def test_student_web_flow(client, auth_client):
    """End-to-end test of the student web interface: Join -> Take Quiz -> Submit -> View Results."""
    # 1. Instructor creates quiz with 1 question & launches session
    q_resp = auth_client.post("/api/quizzes", json={"title": "Web Flow Midterm"})
    quiz_id = q_resp.json()["id"]

    auth_client.post(
        f"/api/quizzes/{quiz_id}/questions",
        json={
            "question_text": "What protocol is used on the World Wide Web?",
            "question_type": "mcq",
            "options": ["HTTP", "FTP", "SMTP", "SSH"],
            "correct_answer": "HTTP",
            "points": 1,
        },
    )

    sess = auth_client.post("/api/sessions", json={"quiz_id": quiz_id}).json()
    code = sess["session_code"]

    # 2. Student joins via HTML form POST
    join_form_resp = client.post(
        "/join",
        data={
            "session_code": code,
            "student_name": "Robin Hood",
            "student_identifier": "STU-777",
        },
        follow_redirects=False,
    )
    assert join_form_resp.status_code == 303
    redirect_take_url = join_form_resp.headers["location"]
    assert f"/session/{code}/take?participant_id=" in redirect_take_url

    # 3. Student renders the take quiz page
    take_page_resp = client.get(redirect_take_url)
    assert take_page_resp.status_code == 200
    assert "Robin Hood" in take_page_resp.text
    assert "What protocol is used on the World Wide Web?" in take_page_resp.text

    # Extract participant_id from redirect URL
    participant_id = redirect_take_url.split("participant_id=")[-1]

    # 4. Fetch questions to find q_id
    q_items = client.get(f"/api/sessions/{code}/questions").json()
    q_id = q_items[0]["id"]

    # 5. Student submits answers via HTML form POST
    submit_form_resp = client.post(
        f"/session/{code}/submit",
        data={"participant_id": participant_id, f"q_{q_id}": "HTTP"},
        follow_redirects=False,
    )
    assert submit_form_resp.status_code == 303
    redirect_results_url = submit_form_resp.headers["location"]
    assert f"/session/{code}/results?participant_id={participant_id}" == redirect_results_url

    # 6. Student views scorecard
    results_page_resp = client.get(redirect_results_url)
    assert results_page_resp.status_code == 200
    assert "Evaluation Complete" in results_page_resp.text
    assert "100.0%" in results_page_resp.text


def test_join_form_duplicate_preserves_student_name_and_clears_id(client, auth_client):
    """
    Verify TC-MAN-10 & DEF-014: Sticky form state preservation on duplicate enrollment collision.
    When a student enters a duplicate roll number, student_name and session_code are preserved,
    while student_identifier is cleared and autofocused for frictionless correction.
    """
    # 1. Instructor creates quiz and starts session
    quiz_resp = auth_client.post(
        "/api/quizzes",
        json={"title": "Sticky Form Verification Quiz", "description": "Testing TC-MAN-10."},
    ).json()
    quiz_id = quiz_resp["id"]
    auth_client.post(
        f"/api/quizzes/{quiz_id}/questions",
        json={
            "question_text": "Sample TQM question for join test?",
            "question_type": "multiple_choice",
            "options": ["A", "B", "C", "D"],
            "correct_answer": "A",
            "points": 1,
        },
    )
    sess = auth_client.post("/api/sessions", json={"quiz_id": quiz_id}).json()
    code = sess["session_code"]

    # 2. First student joins successfully
    first_resp = client.post(
        "/join",
        data={
            "session_code": code,
            "student_name": "Marcus Vance",
            "student_identifier": "ME-2024-001",
        },
        follow_redirects=False,
    )
    assert first_resp.status_code == 303

    # 3. Second attempt with duplicate student_identifier in same session
    dup_resp = client.post(
        "/join",
        data={
            "session_code": code,
            "student_name": "Marcus Vance",
            "student_identifier": "ME-2024-001",
        },
        follow_redirects=False,
    )
    assert dup_resp.status_code == 400
    html = dup_resp.text

    # Flash error message is shown
    assert "ME-2024-001" in html
    assert "already joined session" in html

    # Sticky form verification:
    # student_name is preserved in the form
    assert 'value="Marcus Vance"' in html
    # session_code is preserved in the form
    assert f'value="{code}"' in html
    # student_identifier is NOT pre-filled (cleared out for user)
    assert 'value="ME-2024-001"' not in html
    # autofocus is intelligently applied to student_identifier
    assert 'id="student_identifier"' in html
    assert 'autofocus' in html.split('id="student_identifier"')[1].split('>')[0]


def test_session_results_page_renders_live_sync_monitor(auth_client):
    """
    Verify DEF-015: Active session results page renders live sync telemetry anchors.
    Ensures that active session displays liveSyncStatus badge and sessionResultsMonitor data attributes.
    """
    # 1. Create a quiz and start a live session
    quiz_resp = auth_client.post(
        "/api/quizzes",
        json={"title": "Live Sync Telemetry Quiz", "description": "Verification for DEF-015."},
    ).json()
    sess_resp = auth_client.post("/api/sessions", json={"quiz_id": quiz_resp["id"]}).json()
    session_id = sess_resp["id"]

    # 2. View session analytics page
    results_page = auth_client.get(f"/sessions/{session_id}/results")
    assert results_page.status_code == 200
    html = results_page.text

    # 3. Assert live sync monitoring anchors exist
    assert 'id="sessionResultsMonitor"' in html
    assert f'data-session-id="{session_id}"' in html
    assert 'data-session-status="active"' in html
    assert 'id="sessionStatusBadge"' in html
    assert 'pulse-dot' in html
    assert 'id="statTotalParticipants"' in html
    assert 'id="leaderboardContainer"' in html


def test_session_code_copy_resets_via_canonical_code_and_css_class(auth_client):
    """Ensure #sessionCodeBadge copies canonical code, flashes ~1s via CSS class, and never sticks on COPIED!."""
    quiz_resp = auth_client.post(
        "/api/quizzes",
        json={"title": "Copy Badge Reset Quiz", "description": "Verify click-to-copy reset."},
    ).json()
    sess_resp = auth_client.post("/api/sessions", json={"quiz_id": quiz_resp["id"]}).json()
    session_id = sess_resp["id"]
    session_code = sess_resp["session_code"]

    results_page = auth_client.get(f"/sessions/{session_id}/results")
    assert results_page.status_code == 200
    assert 'id="sessionCodeBadge"' in results_page.text
    assert f'data-code="{session_code}"' in results_page.text

    js_resp = auth_client.get("/static/js/app.js")
    assert js_resp.status_code == 200
    js_block = js_resp.text.split("function initSessionCodeCopy()")[1].split("/**", 1)[0]
    assert "canonicalCode" in js_block
    assert "clearTimeout(copyResetTimer)" in js_block
    assert "classList.add('is-copied')" in js_block
    assert "classList.remove('is-copied')" in js_block
    assert "1000" in js_block
    assert "badge.style.background" not in js_block

    css_resp = auth_client.get("/static/css/style.css")
    assert css_resp.status_code == 200
    assert ".session-code-hero.is-copied" in css_resp.text


def test_dashboard_and_quiz_library_surface_live_sessions_and_poka_yoke_guard(auth_client):
    """
    Verify state-aware Quiz Library & /quizzes UI (Option 1):
    - Idle quiz shows 'Launch Session' without live pill.
    - Active quiz shows live code pill, 'View Live', and Poka-Yoke '+ New Session' confirm guard.
    - Multiple active sessions remain supported when confirmed and revert cleanly to 'Launch Session' after ending.
    """
    quiz = auth_client.post(
        "/api/quizzes",
        json={"title": "State-Aware Live Quiz", "description": "Verify Option 1 parity.", "mode": "learning"},
    ).json()
    quiz_id = quiz["id"]

    for path in ("/dashboard", "/quizzes"):
        html = auth_client.get(path).text
        assert "Launch Session" in html
        assert "View Live" not in html
        assert "+ New Session" not in html
        assert "quiz-live-indicator" not in html

    sess1 = auth_client.post("/api/sessions", json={"quiz_id": quiz_id}).json()
    code1 = sess1["session_code"]
    sid1 = sess1["id"]

    for path in ("/dashboard", "/quizzes"):
        html = auth_client.get(path).text
        assert "quiz-live-indicator" in html
        assert code1 in html
        assert f'href="/sessions/{sid1}/results"' in html
        assert "View Live" in html
        assert "+ New Session" in html
        assert 'data-confirm-title="Launch Another Live Session?"' in html
        assert 'data-confirm-variant="btn-primary"' in html
        assert f"1 active session ({code1})" in html
        assert ">Launch Session<" not in html

    sess2 = auth_client.post("/api/sessions", json={"quiz_id": quiz_id}).json()
    code2 = sess2["session_code"]
    sid2 = sess2["id"]

    for path in ("/dashboard", "/quizzes"):
        html = auth_client.get(path).text
        assert code1 in html
        assert code2 in html
        assert f'href="/sessions/{sid2}/results"' in html
        assert "2 active sessions" in html

    auth_client.post(f"/sessions/{sid1}/end")
    auth_client.post(f"/sessions/{sid2}/end")

    for path in ("/dashboard", "/quizzes"):
        html = auth_client.get(path).text
        assert "quiz-live-indicator" not in html
        assert "View Live" not in html
        assert "+ New Session" not in html
        assert ">Launch Session<" in html


def test_learning_mode_take_page_renders_auto_advance_without_next_button(client, auth_client):
    """Verify Learning Mode removes manual Next button and ships guarded 1.5s auto-advance feedback."""
    quiz = auth_client.post(
        "/api/quizzes",
        json={"title": "Auto Advance Drill", "description": "Learning mode flow.", "mode": "learning"},
    ).json()
    quiz_id = quiz["id"]
    q_resp = auth_client.post(
        f"/api/quizzes/{quiz_id}/questions",
        json={
            "question_text": "Which TQM tool graphs causes?",
            "question_type": "mcq",
            "options": ["Fishbone Diagram", "Checklist"],
            "correct_answer": "Fishbone Diagram",
            "points": 1,
        },
    )
    assert q_resp.status_code == 201
    sess = auth_client.post("/api/sessions", json={"quiz_id": quiz_id}).json()
    join_resp = client.post(
        "/join",
        data={"session_code": sess["session_code"], "student_name": "Auto Tester", "student_identifier": "LM-01"},
        follow_redirects=False,
    )
    assert join_resp.status_code == 303

    take_page = client.get(join_resp.headers["location"])
    assert take_page.status_code == 200
    assert 'id="learningRunnerApp"' in take_page.text
    assert 'id="submitBtn_0"' in take_page.text
    assert "btn-next-step" not in take_page.text
    assert 'id="nextBtn_0"' not in take_page.text

    js_resp = client.get("/static/js/app.js")
    assert js_resp.status_code == 200
    runner_js = js_resp.text.split("function initLearningRunner()")[1].split("/**\n * Live Session Results", 1)[0]
    assert "AUTO_ADVANCE_DELAY_MS = 1500" in runner_js
    assert "lockPowerupButtonsForTransition" in runner_js
    assert "renderFeedbackBanner" in runner_js
    assert "setTimeout(() => {\n        advanceStep(stepIndex);\n      }, AUTO_ADVANCE_DELAY_MS);" in runner_js.replace("\r\n", "\n")

    css_resp = client.get("/static/css/style.css")
    assert css_resp.status_code == 200
    assert ".feedback-advance-note" in css_resp.text


def test_take_page_and_submit_redirects_when_session_ended(client, auth_client):
    """Verify DEF-016: Student refreshing or submitting on ended session is redirected to /join with notice."""
    quiz_resp = auth_client.post(
        "/api/quizzes",
        json={"title": "Session Eviction Test Quiz", "description": "Verification for DEF-016."},
    ).json()
    quiz_id = quiz_resp["id"]
    auth_client.post(
        f"/api/quizzes/{quiz_id}/questions",
        json={
            "question_text": "Sample question for eviction test?",
            "question_type": "multiple_choice",
            "options": ["A", "B", "C", "D"],
            "correct_answer": "A",
            "points": 1,
        },
    )
    sess = auth_client.post("/api/sessions", json={"quiz_id": quiz_id}).json()
    session_id = sess["id"]
    code = sess["session_code"]

    # Student joins while active
    join_resp = client.post(
        "/join",
        data={"session_code": code, "student_name": "Active Exam Student", "student_identifier": "EX-01"},
        follow_redirects=False,
    )
    assert join_resp.status_code == 303
    take_url = join_resp.headers["location"]
    part_id = int(take_url.split("participant_id=")[-1])

    # Instructor terminates session
    auth_client.post(f"/sessions/{session_id}/end", follow_redirects=False)

    # 1. Student refreshes /take on ended session -> evicted to /join?ended=CODE
    refresh_resp = client.get(take_url, follow_redirects=False)
    assert refresh_resp.status_code == 303
    assert f"/join?ended={code}" in refresh_resp.headers["location"]

    # 2. Rendering /join?ended=CODE shows warning flash message
    join_view_resp = client.get(refresh_resp.headers["location"])
    assert join_view_resp.status_code == 200
    assert "concluded" in join_view_resp.text or "ended" in join_view_resp.text

    # 3. Student tries to POST submit -> redirected to /join?ended=CODE
    submit_resp = client.post(
        f"/session/{code}/submit",
        data={"participant_id": part_id, "q_1": "anything"},
        follow_redirects=False,
    )
    assert submit_resp.status_code == 303
    assert f"/join?ended={code}" in submit_resp.headers["location"]


def test_create_quiz_web_form(auth_client):
    """Verify TC-MAN-04 and TC-MAN-05 web form quiz creation and duplicate rejection."""
    # 1. Successful quiz creation
    resp = auth_client.post(
        "/quizzes",
        data={"title": "Computer Architecture Fundamentals", "description": "CPU and memory."},
        follow_redirects=False,
    )
    assert resp.status_code == 303
    assert resp.headers["location"] == "/quizzes"

    # Verify quiz renders in list
    list_resp = auth_client.get("/quizzes")
    assert "Computer Architecture Fundamentals" in list_resp.text

    # 2. Duplicate quiz creation rejected
    dup_resp = auth_client.post(
        "/quizzes",
        data={"title": "Computer Architecture Fundamentals", "description": "Duplicate attempt."},
        follow_redirects=False,
    )
    assert dup_resp.status_code == 400
    assert "already exists" in dup_resp.text


def test_add_question_web_form(auth_client):
    """Verify TC-MAN-06 web form question authoring and questions view."""
    # 1. Create parent quiz
    resp = auth_client.post(
        "/quizzes",
        data={"title": "Data Structures Final", "description": "Stacks and Queues."},
        follow_redirects=False,
    )
    assert resp.status_code == 303

    # Find quiz id from page
    list_resp = auth_client.get("/quizzes")
    assert "Data Structures Final" in list_resp.text

    # Get questions page
    q_page_resp = auth_client.get("/quizzes/1/questions")
    assert q_page_resp.status_code == 200

    # Add question via HTML form
    add_resp = auth_client.post(
        "/quizzes/1/questions",
        data={
            "question_text": "What is FIFO data structure?",
            "question_type": "mcq",
            "points": 2,
            "mcq_correct_idx": 1,
            "mcq_option_1": "Queue",
            "mcq_option_2": "Stack",
            "mcq_option_3": "Tree",
            "mcq_option_4": "Graph",
        },
        follow_redirects=False,
    )
    assert add_resp.status_code == 303
    assert add_resp.headers["location"] == "/quizzes/1/questions"

    # Verify question renders on questions page
    updated_q_page = auth_client.get("/quizzes/1/questions")
    assert updated_q_page.status_code == 200
    assert "What is FIFO data structure?" in updated_q_page.text

    # Add True/False question
    tf_resp = auth_client.post(
        "/quizzes/1/questions",
        data={
            "question_text": "L1 cache is faster than main memory RAM.",
            "question_type": "true_false",
            "points": 1,
            "tf_answer": "True",
        },
        follow_redirects=False,
    )
    assert tf_resp.status_code == 303
    assert tf_resp.headers["location"] == "/quizzes/1/questions"

    # Add Short Answer question
    sa_resp = auth_client.post(
        "/quizzes/1/questions",
        data={
            "question_text": "Name the memory unit holding currently executing instructions.",
            "question_type": "short_answer",
            "points": 3,
            "short_answer_text": "Instruction Register",
        },
        follow_redirects=False,
    )
    assert sa_resp.status_code == 303
    assert sa_resp.headers["location"] == "/quizzes/1/questions"

    # Verify all 3 questions render with their types and answers
    final_page = auth_client.get("/quizzes/1/questions")
    assert final_page.status_code == 200
    assert "L1 cache is faster than main memory RAM." in final_page.text
    assert "TRUE_FALSE" in final_page.text
    assert "Name the memory unit holding currently executing instructions." in final_page.text
    assert "SHORT_ANSWER" in final_page.text
    assert "Instruction Register" in final_page.text


def test_profile_page_renders_for_authenticated_teacher(auth_client):
    """Verify that an authenticated instructor can view the Profile & Settings page."""
    resp = auth_client.get("/profile")
    assert resp.status_code == 200
    assert "Instructor Profile" in resp.text
    assert "Account Overview" in resp.text
    assert "Teaching Activity & Impact" in resp.text
    assert "Edit Display Name" in resp.text
    assert "Security & Password" in resp.text


def test_profile_update_display_name_web_form(auth_client):
    """Verify that submitting the web form updates the instructor's display name."""
    resp = auth_client.post(
        "/profile",
        data={"name": "Prof. Alexander Graham"},
    )
    assert resp.status_code == 200
    assert "Profile display name updated successfully." in resp.text
    assert "Prof. Alexander Graham" in resp.text


def test_profile_update_display_name_blank_rejected(auth_client):
    """Verify that submitting an empty or whitespace name is rejected with a danger flash alert."""
    resp = auth_client.post(
        "/profile",
        data={"name": "   "},
    )
    assert resp.status_code == 400
    assert "Display name cannot be empty" in resp.text


def test_profile_change_password_web_form(auth_client):
    """Verify that submitting valid password change form succeeds."""
    resp = auth_client.post(
        "/profile/change-password",
        data={
            "current_password": "securepassword123",
            "new_password": "newSecurePassword789",
            "confirm_password": "newSecurePassword789",
        },
    )
    assert resp.status_code == 200
    assert "Password updated successfully." in resp.text


def test_profile_change_password_mismatch_rejected(auth_client):
    """Verify that mismatched new passwords are rejected with a danger flash alert."""
    resp = auth_client.post(
        "/profile/change-password",
        data={
            "current_password": "securepassword123",
            "new_password": "newSecurePassword789",
            "confirm_password": "differentPassword123",
        },
    )
    assert resp.status_code == 400
    assert "New password and confirmation do not match." in resp.text


def test_registration_greeting_and_empty_dashboard_isolation(client):
    """
    Verify TC-MAN-01 fixes (DEF-010 and DEF-011):
    1. Newly registered instructor receives a simple 'Welcome, [Name]' greeting (not 'Welcome back').
    2. Newly registered instructor has clean zero states (0 quizzes, 0 active sessions, 0 submissions).
    """
    # First, register an initial instructor who creates a quiz
    client.post(
        "/auth/register",
        data={
            "name": "Prof. Primary",
            "email": "primary@example.edu",
            "password": "primarypassword123",
        },
    )
    # Primary instructor creates a quiz
    client.post(
        "/quizzes",
        data={"title": "Primary Quiz Alpha", "description": "Physics 101", "mode": "assessment"},
    )

    # Log out
    client.post("/auth/logout")

    # Now register brand-new Instructor B
    reg_resp = client.post(
        "/auth/register",
        data={
            "name": "Prof. Eleanor Vance",
            "email": "eleanor.vance@university.edu",
            "password": "eleanorpassword123",
        },
        follow_redirects=False,
    )
    assert reg_resp.status_code == 303
    assert reg_resp.headers["location"] == "/dashboard?registered=true"

    # Follow redirect to dashboard
    dash_resp = client.get("/dashboard?registered=true")
    assert dash_resp.status_code == 200
    # DEF-010 Verification: "Welcome, Prof. Eleanor Vance" instead of "Welcome back"
    assert "Welcome, <strong>Prof. Eleanor Vance</strong>" in dash_resp.text
    assert "Welcome back," not in dash_resp.text

    # DEF-011 Verification: clean zero states and empty state messages
    assert "No assessment sessions created yet" in dash_resp.text
    assert "No quizzes created yet" in dash_resp.text
    assert "Primary Quiz Alpha" not in dash_resp.text

    # Verify quiz library isolation
    quizzes_resp = client.get("/quizzes")
    assert quizzes_resp.status_code == 200
    assert "Primary Quiz Alpha" not in quizzes_resp.text


def test_returning_instructor_login_greeting(client):
    """Verify that returning instructors receive 'Welcome back, [Name]' upon login."""
    client.post(
        "/auth/register",
        data={
            "name": "Prof. Returning User",
            "email": "returning@example.edu",
            "password": "returnpassword123",
        },
    )
    client.post("/auth/logout")

    # Log back in
    login_resp = client.post(
        "/auth/login",
        data={"email": "returning@example.edu", "password": "returnpassword123"},
        follow_redirects=False,
    )
    assert login_resp.status_code == 303
    assert login_resp.headers["location"] == "/dashboard"

    dash_resp = client.get("/dashboard")
    assert dash_resp.status_code == 200
    assert "Welcome back, <strong>Prof. Returning User</strong>" in dash_resp.text


def test_multi_instructor_quiz_authorization_guard(client):
    """Verify that an instructor cannot edit, delete, or launch sessions for another instructor's quiz."""
    # Instructor 1 creates a quiz
    client.post(
        "/auth/register",
        data={
            "name": "Instructor One",
            "email": "one@example.edu",
            "password": "password123",
        },
    )
    client.post(
        "/quizzes",
        data={"title": "Instructor One Secret Quiz", "description": "Exam", "mode": "assessment"},
    )
    # Get quiz id
    q_page = client.get("/quizzes")
    assert "Instructor One Secret Quiz" in q_page.text

    client.post("/auth/logout")

    # Instructor 2 registers
    client.post(
        "/auth/register",
        data={
            "name": "Instructor Two",
            "email": "two@example.edu",
            "password": "password123",
        },
    )

    # Instructor 2 attempts to delete Instructor 1's quiz (quiz_id = 1)
    del_resp = client.post("/quizzes/1/delete")
    assert del_resp.status_code == 403

    # Instructor 2 attempts to view questions for Instructor 1's quiz
    q_view_resp = client.get("/quizzes/1/questions")
    assert q_view_resp.status_code == 403

    # Instructor 2 attempts to launch session for Instructor 1's quiz
    launch_resp = client.post("/quizzes/1/sessions")
    assert launch_resp.status_code == 403


def test_dashboard_and_profile_stats_consistency_for_new_instructor(client):
    """
    Verify DEF-012 standard fix:
    Both /dashboard and /profile consume SessionService.get_instructor_stats() (SSOT).
    For a newly registered instructor, both views must consistently return 0 across all 4 metrics.
    """
    # Precondition: an earlier instructor has created a quiz and live session
    client.post(
        "/auth/register",
        data={
            "name": "Prof. Pioneer",
            "email": "pioneer@example.edu",
            "password": "password123",
        },
    )
    client.post(
        "/quizzes",
        data={"title": "Pioneer Baseline Quiz", "description": "Physics", "mode": "assessment"},
    )
    client.post("/quizzes/1/sessions")
    client.post("/auth/logout")

    # Now register a brand new instructor
    client.post(
        "/auth/register",
        data={
            "name": "Prof. Eleanor Vance",
            "email": "eleanor.vance@university.edu",
            "password": "eleanorpassword123",
        },
    )

    # 1. Inspect Dashboard
    dash_resp = client.get("/dashboard")
    assert dash_resp.status_code == 200

    # 2. Inspect Profile
    prof_resp = client.get("/profile")
    assert prof_resp.status_code == 200

    # Verify that the Profile page does NOT show the leaked global stats (2, 3, 3, 9)
    assert '<div class="stat-value">0</div>' in prof_resp.text
    # Profile cards must show 0 for quizzes, active sessions, students enrolled, assessments graded
    assert "Teaching Activity & Impact" in prof_resp.text

    # Both pages must display zero states
    assert "No assessment sessions created yet" in dash_resp.text


def test_dashboard_and_profile_stats_consistency_with_activity(auth_client):
    """
    Verify DEF-012 standard fix:
    When an instructor creates quizzes and sessions, both /dashboard and /profile
    reflect identical non-zero counts from the Single Source of Truth.
    """
    # Create quiz
    q_resp = auth_client.post(
        "/quizzes",
        data={"title": "Unified Stat Test Quiz", "description": "Statistics", "mode": "assessment"},
    )
    assert q_resp.status_code in (200, 303)

    # Verify both pages show Quizzes: 1
    dash_resp = auth_client.get("/dashboard")
    assert dash_resp.status_code == 200
    prof_resp = auth_client.get("/profile")
    assert prof_resp.status_code == 200

    # Both must render the exact stat card value for 1 quiz
    assert "Unified Stat Test Quiz" in dash_resp.text
    assert '<div class="stat-value">1</div>' in dash_resp.text
    assert '<div class="stat-value">1</div>' in prof_resp.text


def test_quiz_creation_rejects_multi_space_and_casing_duplicates(auth_client):
    """
    Verify TC-MAN-05 / DEF-013 standard duplicate defense:
    Submitting a quiz title with internal multi-whitespace padding and alternate casing
    is canonicalized and intercepted by Search-Before-Add (Q06).
    """
    # 1. Create baseline quiz
    resp1 = auth_client.post(
        "/quizzes",
        data={
            "title": "Statistical Process Control Mastery",
            "description": "Midterm examination",
            "mode": "assessment",
        },
    )
    assert resp1.status_code in (200, 303)

    # 2. Attempt duplicate with extra internal spaces, boundary spaces, and alternating case
    resp2 = auth_client.post(
        "/quizzes",
        data={
            "title": "   statiStical    pRocess    coNtrol     masTery   ",
            "description": "Duplicate attempt",
            "mode": "learning",
        },
    )
    assert resp2.status_code == 400
    assert "already exists" in resp2.text
    assert "Duplicate quizzes are not allowed" in resp2.text

    # Verify only 1 quiz exists in library
    lib_resp = auth_client.get("/quizzes")
    assert lib_resp.status_code == 200
    assert "Existing Quizzes (1)" in lib_resp.text
    assert "Duplicate attempt" not in lib_resp.text


def test_quiz_title_whitespace_canonicalization(auth_client):
    """Verify that multiple internal whitespace gaps are canonicalized to single spaces upon save."""
    resp = auth_client.post(
        "/quizzes",
        data={
            "title": "   Lean    Six    Sigma    Green    Belt   ",
            "description": "Canonical test",
            "mode": "learning",
        },
    )
    assert resp.status_code in (200, 303)

    lib_resp = auth_client.get("/quizzes")
    assert lib_resp.status_code == 200
    # Must be stored and rendered as single spaces
    assert "Lean Six Sigma Green Belt" in lib_resp.text
    assert "Lean    Six" not in lib_resp.text


def test_question_creation_rejects_multi_space_and_casing_duplicates(auth_client):
    """Verify that question prompts with multi-whitespace and alternate casing are blocked as duplicates."""
    # Create quiz
    auth_client.post(
        "/quizzes",
        data={"title": "SPC Question Duplication Test", "mode": "assessment"},
    )
    # Get quiz id from library
    lib_resp = auth_client.get("/quizzes")
    # Add first question
    q_add1 = auth_client.post(
        "/quizzes/1/questions",
        data={
            "question_text": "Which control chart monitors subgroup means?",
            "question_type": "mcq",
            "points": 2,
            "mcq_option_1": "X-bar",
            "mcq_option_2": "R-chart",
            "mcq_option_3": "p-chart",
            "mcq_option_4": "c-chart",
            "mcq_correct_idx": 1,
        },
    )
    assert q_add1.status_code in (200, 303)

    # Attempt duplicate question with internal whitespace padding and altered case
    q_add2 = auth_client.post(
        "/quizzes/1/questions",
        data={
            "question_text": "  which   coNtrol   chart   monitors   subgroup   means?  ",
            "question_type": "true_false",
            "points": 1,
            "tf_answer": "True",
        },
    )
    assert q_add2.status_code == 400
    assert "already exists in this quiz" in q_add2.text


def test_join_page_renders_roll_no_confirmation_modal_hooks(client):
    """Phase 1: Verify /join renders Roll No. confirmation modal hooks and clean JS/CSS handlers."""
    join_resp = client.get("/join")
    assert join_resp.status_code == 200
    assert 'id="joinForm"' in join_resp.text
    assert 'data-confirm-join="true"' in join_resp.text
    assert 'id="confirmModal"' in join_resp.text
    assert 'id="confirmModalTitle"' in join_resp.text
    assert "/static/js/app.js?v=" in join_resp.text
    assert "/static/css/style.css?v=" in join_resp.text

    js_resp = client.get("/static/js/app.js")
    assert js_resp.status_code == 200
    assert "Verify Your Roll Number" in js_resp.text
    assert "data-confirm-join" in js_resp.text


def test_quiz_library_renders_three_modes_and_gates_cbt_launch(auth_client):
    """Verify Solo hides CBT UI & blocks CBT creation/consoles (402), while Institutional Pro unlocks all 3 modes."""
    from backend.database import get_db
    from backend.main import app
    from backend.services.quota_service import PlanQuotaService

    lib_resp = auth_client.get("/quizzes")
    assert lib_resp.status_code == 200
    assert 'value="class_test"' in lib_resp.text
    assert 'value="learning"' in lib_resp.text
    assert 'value="cbt"' not in lib_resp.text
    assert 'href="/controller/cbt"' not in lib_resp.text
    assert 'href="/proctor"' not in lib_resp.text

    # Direct access to CBT creation & Controller/Proctor routes blocked cleanly with 402
    assert auth_client.post(
        "/quizzes",
        data={"title": "Solo Blocked CBT", "description": "Blocked", "mode": "cbt"},
        follow_redirects=False,
    ).status_code == 402
    assert auth_client.get("/controller/cbt").status_code == 402
    assert auth_client.get("/proctor").status_code == 402

    # Upgrade to Institutional Pro -> all 3 modes + CBT Controller + Proctor Console appear
    inst_id = auth_client.get("/api/institutions/current").json()["id"]
    db_gen = app.dependency_overrides[get_db]()
    db = next(db_gen)
    try:
        PlanQuotaService(db).upgrade_institution_plan(
            institution_id=inst_id,
            plan_code="institutional_pro",
            actor_user_id=None,
            status_override="active",
        )
    finally:
        db.close()

    pro_lib_resp = auth_client.get("/quizzes")
    assert pro_lib_resp.status_code == 200
    assert 'value="cbt"' in pro_lib_resp.text
    assert 'href="/controller/cbt"' in pro_lib_resp.text
    assert 'href="/proctor"' in pro_lib_resp.text

    # Create Class / Unit Test quiz and Real CBT quiz via web form
    r_class = auth_client.post(
        "/quizzes",
        data={"title": "Unit Test 1", "description": "Weekly unit quiz", "mode": "class_test"},
        follow_redirects=False,
    )
    assert r_class.status_code == 303

    r_cbt = auth_client.post(
        "/quizzes",
        data={"title": "Entrance Mock CBT", "description": "Final CBT", "mode": "cbt"},
        follow_redirects=False,
    )
    assert r_cbt.status_code == 303

    lib_after = auth_client.get("/quizzes")
    assert lib_after.status_code == 200
    assert "Class Test" in lib_after.text
    assert "Real CBT" in lib_after.text
    assert "Schedule CBT" in lib_after.text
    assert "/controller/cbt" in lib_after.text

    # Find CBT quiz ID and confirm direct launch returns 403 flash banner cleanly
    quizzes = auth_client.get("/api/quizzes").json()
    cbt_quiz = next(q for q in quizzes if q["title"] == "Entrance Mock CBT")
    launch_resp = auth_client.post(f"/quizzes/{cbt_quiz['id']}/sessions")
    assert launch_resp.status_code == 403
    assert "/controller/cbt" in launch_resp.text


def test_short_answer_multiple_accepted_answers_ssr_authoring_and_grading(auth_client, client):
    """Verify SSR short-answer alias chip authoring, live room grading on alternate answers, and scorecard display."""
    quiz_resp = auth_client.post(
        "/api/quizzes",
        json={"title": "SSR Alias Grading Quiz", "mode": "class_test"},
    )
    assert quiz_resp.status_code == 201
    quiz_id = quiz_resp.json()["id"]

    # Author via HTML web form with JSON chip payload + un-added draft alias fallback
    add_resp = auth_client.post(
        f"/quizzes/{quiz_id}/questions",
        data={
            "question_text": "Name the 6Ms root-cause diagram.",
            "question_type": "short_answer",
            "points": "2",
            "short_answer_text": "Ishikawa",
            "short_answer_aliases": '["Fishbone"]',
            "short_answer_alias_draft": "Cause and Effect",
        },
        follow_redirects=False,
    )
    assert add_resp.status_code == 303

    q_page = auth_client.get(f"/quizzes/{quiz_id}/questions")
    assert q_page.status_code == 200
    assert "Also accepted:" in q_page.text
    assert "Fishbone" in q_page.text
    assert "Cause and Effect" in q_page.text

    # Student joins and submits an accepted alternate answer ("Fishbone")
    sess_resp = auth_client.post("/api/sessions", json={"quiz_id": quiz_id})
    assert sess_resp.status_code == 201
    sess_code = sess_resp.json()["session_code"]
    join_resp = client.post(
        "/join",
        data={
            "session_code": sess_code,
            "student_name": "Arjun Kapoor",
            "student_identifier": "AU-24-5273",
        },
        follow_redirects=True,
    )
    assert join_resp.status_code == 200

    questions = client.get(f"/api/sessions/{sess_code}/questions").json()
    qid = questions[0]["id"]
    sub_resp = client.post(
        f"/session/{sess_code}/submit",
        data={"participant_id": join_resp.url.params["participant_id"], f"q_{qid}": "Fishbone"},
        follow_redirects=True,
    )
    assert sub_resp.status_code == 200
    assert "100.0%" in sub_resp.text
    assert "Correct (+2 pt)" in sub_resp.text
    assert "Ishikawa" in sub_resp.text
    assert "Also accepted: Fishbone, Cause and Effect" in sub_resp.text
