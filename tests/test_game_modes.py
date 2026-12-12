"""
Integration and API tests for Dual Assessment Modes and Gamified Powerup Engine.
Verifies:
- Mode selection in Quiz creation (API & Web Form)
- Real-time single answer evaluation and streak tracking (/api/sessions/{code}/answer)
- Powerup drop triggering upon 3 consecutive correct answers
- Strict 403 Forbidden powerup rejection in Assessment Mode
- 50:50 distractor elimination mechanics
- Double Surge 2x points multiplier
- Spaced Retrieval Second Chance 3-question cooldown gap enforcement
- Single-submission row update integrity on retry (Q06 compliance)
- Live game status endpoint (/api/sessions/{code}/game-status)
- Student web AJAX bridge routes (/session/{code}/...)
"""

import pytest
from fastapi.testclient import TestClient
from backend.database import get_db
from backend.db_models import Participant, Submission
from backend.main import app


def get_test_db():
    """Retrieve active DB session connected to the test database."""
    return next(app.dependency_overrides[get_db]())


def create_sample_learning_quiz(auth_client: TestClient) -> dict:
    """Helper to create a 6-question quiz in Learning Mode."""
    resp = auth_client.post(
        "/api/quizzes",
        json={
            "title": "Quality Engineering Learning Quiz",
            "description": "Formative practice with powerups",
            "mode": "learning",
        },
    )
    assert resp.status_code == 201
    quiz_data = resp.json()
    quiz_id = quiz_data["id"]

    # Add 6 MCQ questions
    for i in range(6):
        auth_client.post(
            f"/api/quizzes/{quiz_id}/questions",
            json={
                "question_text": f"Question {i + 1}: What is Kaizen principle {i + 1}?",
                "question_type": "mcq",
                "options": ["Continuous Improvement", "Defect Tolerance", "Batch Production", "Delayed Inspection"],
                "correct_answer": "Continuous Improvement",
                "points": 2,
                "order_index": i,
            },
        )

    return quiz_data


def setup_active_learning_session(auth_client: TestClient) -> tuple[str, int]:
    """Helper to launch session and enroll a participant."""
    quiz_data = create_sample_learning_quiz(auth_client)
    quiz_id = quiz_data["id"]

    # Launch Session via API
    sess_resp = auth_client.post("/api/sessions", json={"quiz_id": quiz_id})
    assert sess_resp.status_code == 201
    session_code = sess_resp.json()["session_code"]

    # Student joins session
    join_resp = auth_client.post(
        f"/api/sessions/{session_code}/join",
        json={"student_name": "Alice Tester", "student_identifier": "STU-9901"},
    )
    assert join_resp.status_code == 201
    participant_id = join_resp.json()["id"]

    return session_code, participant_id


# =============================================================================
# 1. QUIZ CREATION & MODE SELECTION TESTS
# =============================================================================

def test_quiz_creation_with_modes(auth_client: TestClient):
    """Verify 3-mode taxonomy persists via API, defaults to class_test, and aliases legacy 'assessment'."""
    # Explicit Learning Mode
    resp1 = auth_client.post(
        "/api/quizzes",
        json={"title": "Interactive Practice Test", "mode": "learning"},
    )
    assert resp1.status_code == 201
    assert resp1.json()["mode"] == "learning"

    # Default Class / Unit Test Mode
    resp2 = auth_client.post(
        "/api/quizzes",
        json={"title": "Midterm Examination"},
    )
    assert resp2.status_code == 201
    assert resp2.json()["mode"] == "class_test"

    # Solo Educator plan cannot create Real CBT assessments -> 402 Payment Required
    blocked_cbt = auth_client.post(
        "/api/quizzes",
        json={"title": "Solo Blocked CBT", "mode": "cbt"},
    )
    assert blocked_cbt.status_code == 402
    assert "plan" in blocked_cbt.json()["detail"].lower()

    # Upgrade Solo workspace to Institutional Pro for CBT creation test
    from backend.services.quota_service import PlanQuotaService

    inst_id = auth_client.get("/api/institutions/current").json()["id"]
    PlanQuotaService(get_test_db()).upgrade_institution_plan(
        institution_id=inst_id,
        plan_code="institutional_pro",
        actor_user_id=None,
        status_override="active",
    )

    # Explicit Real CBT Mode on Institutional Pro
    resp3 = auth_client.post(
        "/api/quizzes",
        json={"title": "National Entrance CBT", "mode": "cbt"},
    )
    assert resp3.status_code == 201
    assert resp3.json()["mode"] == "cbt"

    # Legacy 'assessment' aliases cleanly to 'class_test'
    resp4 = auth_client.post(
        "/api/quizzes",
        json={"title": "Legacy Assessment Alias", "mode": "assessment"},
    )
    assert resp4.status_code == 201
    assert resp4.json()["mode"] == "class_test"

    # Invalid mode rejected at Pydantic boundary (HTTP 422)
    resp5 = auth_client.post(
        "/api/quizzes",
        json={"title": "Invalid Mode Quiz", "mode": "unsupported_mode"},
    )
    assert resp5.status_code == 422


def test_cbt_mode_adhoc_pin_launch_requires_controller_scheduling(auth_client: TestClient):
    """Real CBT quizzes cannot launch ad-hoc live PIN sessions; they require Exam Controller scheduling."""
    from backend.services.quota_service import PlanQuotaService

    inst_id = auth_client.get("/api/institutions/current").json()["id"]
    PlanQuotaService(get_test_db()).upgrade_institution_plan(
        institution_id=inst_id,
        plan_code="institutional_pro",
        actor_user_id=None,
        status_override="active",
    )

    quiz_resp = auth_client.post(
        "/api/quizzes",
        json={"title": "Proctored Semester Final CBT", "mode": "cbt"},
    )
    assert quiz_resp.status_code == 201
    quiz_id = quiz_resp.json()["id"]

    api_launch = auth_client.post("/api/sessions", json={"quiz_id": quiz_id})
    assert api_launch.status_code == 403
    assert "/controller/cbt" in api_launch.json()["detail"]

    web_launch = auth_client.post(f"/quizzes/{quiz_id}/sessions")
    assert web_launch.status_code == 403
    assert "/controller/cbt" in web_launch.text


def test_teacher_form_creates_learning_quiz(auth_client: TestClient):
    """Verify teacher web form creates quiz with specified mode."""
    form_resp = auth_client.post(
        "/quizzes",
        data={
            "title": "Formative Classroom Drill",
            "description": "Created via teacher web form",
            "mode": "learning",
        },
        follow_redirects=False,
    )
    assert form_resp.status_code == 303

    # Check in quiz list API
    list_resp = auth_client.get("/api/quizzes")
    quizzes = list_resp.json()
    created = next((q for q in quizzes if q["title"] == "Formative Classroom Drill"), None)
    assert created is not None
    assert created["mode"] == "learning"


# =============================================================================
# 2. ANSWER EVALUATION & STREAK REWARDS
# =============================================================================

def test_api_answer_submission_streak_rewards(auth_client: TestClient):
    """
    Submitting 3 consecutive correct answers triggers a powerup award,
    increments peak streak, and resets streak counter.
    """
    session_code, participant_id = setup_active_learning_session(auth_client)

    # Fetch questions
    q_resp = auth_client.get(f"/api/sessions/{session_code}/questions?participant_id={participant_id}")
    questions = q_resp.json()

    # 1st Correct Answer
    ans1 = auth_client.post(
        f"/api/sessions/{session_code}/answer",
        json={
            "participant_id": participant_id,
            "question_id": questions[0]["id"],
            "answer_text": "Continuous Improvement",
            "question_index": 0,
            "is_retry": False,
        },
    )
    assert ans1.status_code == 200
    d1 = ans1.json()
    assert d1["is_correct"] is True
    assert d1["streak"] == 1
    assert d1["powerup_awarded"] is None

    # 2nd Correct Answer
    ans2 = auth_client.post(
        f"/api/sessions/{session_code}/answer",
        json={
            "participant_id": participant_id,
            "question_id": questions[1]["id"],
            "answer_text": "Continuous Improvement",
            "question_index": 1,
            "is_retry": False,
        },
    )
    assert ans2.status_code == 200
    d2 = ans2.json()
    assert d2["is_correct"] is True
    assert d2["streak"] == 2
    assert d2["powerup_awarded"] is None

    # 3rd Correct Answer (Threshold = 3)
    ans3 = auth_client.post(
        f"/api/sessions/{session_code}/answer",
        json={
            "participant_id": participant_id,
            "question_id": questions[2]["id"],
            "answer_text": "Continuous Improvement",
            "question_index": 2,
            "is_retry": False,
        },
    )
    assert ans3.status_code == 200
    d3 = ans3.json()
    assert d3["is_correct"] is True
    assert d3["powerup_awarded"] in ["fifty_fifty", "second_chance", "double_surge"]
    assert len(d3["inventory"]) == 1
    assert d3["streak"] == 0  # Streak resets upon unlocking reward
    assert d3["peak_streak"] == 3


def test_api_streak_reset_on_incorrect_answer(auth_client: TestClient):
    """Incorrect answer resets streak to 0 and adds question to missed pool."""
    session_code, participant_id = setup_active_learning_session(auth_client)

    q_resp = auth_client.get(f"/api/sessions/{session_code}/questions?participant_id={participant_id}")
    questions = q_resp.json()

    # Correct answer -> streak 1
    auth_client.post(
        f"/api/sessions/{session_code}/answer",
        json={
            "participant_id": participant_id,
            "question_id": questions[0]["id"],
            "answer_text": "Continuous Improvement",
            "question_index": 0,
            "is_retry": False,
        },
    )

    # Incorrect answer -> streak resets
    ans_wrong = auth_client.post(
        f"/api/sessions/{session_code}/answer",
        json={
            "participant_id": participant_id,
            "question_id": questions[1]["id"],
            "answer_text": "Defect Tolerance",
            "question_index": 1,
            "is_retry": False,
        },
    )
    assert ans_wrong.status_code == 200
    data = ans_wrong.json()
    assert data["is_correct"] is False
    assert data["streak"] == 0

    # Verify status reflects 1 missed question
    status_resp = auth_client.get(
        f"/api/sessions/{session_code}/game-status?participant_id={participant_id}"
    )
    assert status_resp.status_code == 200
    st = status_resp.json()
    assert st["missed_questions_count"] == 1


# =============================================================================
# 3. POWERUP MECHANICS TESTS
# =============================================================================

def test_api_powerup_forbidden_in_assessment_mode(auth_client: TestClient):
    """Strict Class / Unit Test Mode returns 403 Forbidden for any powerup activation."""
    quiz_resp = auth_client.post(
        "/api/quizzes",
        json={"title": "Strict Summative Quiz", "mode": "class_test"},
    )
    quiz_id = quiz_resp.json()["id"]

    auth_client.post(
        f"/api/quizzes/{quiz_id}/questions",
        json={
            "question_text": "Sample MCQ",
            "question_type": "mcq",
            "options": ["Option 1", "Option 2"],
            "correct_answer": "Option 1",
            "points": 1,
        },
    )

    sess_resp = auth_client.post("/api/sessions", json={"quiz_id": quiz_id})
    session_code = sess_resp.json()["session_code"]

    join_resp = auth_client.post(
        f"/api/sessions/{session_code}/join",
        json={"student_name": "Bob Proctored", "student_identifier": "STU-8802"},
    )
    part_id = join_resp.json()["id"]

    # Attempt to activate powerup in assessment mode
    pow_resp = auth_client.post(
        f"/api/sessions/{session_code}/powerup",
        json={
            "participant_id": part_id,
            "powerup": "fifty_fifty",
            "current_question_id": 1,
            "current_question_index": 0,
        },
    )
    assert pow_resp.status_code == 403


def test_api_powerup_5050_elimination(auth_client: TestClient):
    """50:50 eliminates exactly 2 incorrect options without removing the correct answer."""
    session_code, participant_id = setup_active_learning_session(auth_client)

    # Grant fifty_fifty to participant directly in test DB
    db = get_test_db()
    try:
        p = db.get(Participant, participant_id)
        p.game_state = {"inventory": ["fifty_fifty"], "streak": 0}
        db.commit()
    finally:
        db.close()

    q_resp = auth_client.get(f"/api/sessions/{session_code}/questions?participant_id={participant_id}")
    question = q_resp.json()[0]

    # Activate 50:50
    act_resp = auth_client.post(
        f"/api/sessions/{session_code}/powerup",
        json={
            "participant_id": participant_id,
            "powerup": "fifty_fifty",
            "current_question_id": question["id"],
            "current_question_index": 0,
        },
    )
    assert act_resp.status_code == 200
    data = act_resp.json()
    assert data["powerup"] == "fifty_fifty"
    assert len(data["eliminated_options"]) == 2
    # Ensure correct answer is NOT eliminated
    assert "Continuous Improvement" not in data["eliminated_options"]
    assert "fifty_fifty" not in data["inventory"]


def test_api_powerup_double_surge_multiplier(auth_client: TestClient):
    """Double Surge awards 2x points on the subsequent correct answer."""
    session_code, participant_id = setup_active_learning_session(auth_client)

    # Grant double_surge in test DB
    db = get_test_db()
    try:
        p = db.get(Participant, participant_id)
        p.game_state = {"inventory": ["double_surge"], "streak": 0}
        db.commit()
    finally:
        db.close()

    q_resp = auth_client.get(f"/api/sessions/{session_code}/questions?participant_id={participant_id}")
    question = q_resp.json()[0]

    # Activate Double Surge
    act_resp = auth_client.post(
        f"/api/sessions/{session_code}/powerup",
        json={
            "participant_id": participant_id,
            "powerup": "double_surge",
            "current_question_id": question["id"],
            "current_question_index": 0,
        },
    )
    assert act_resp.status_code == 200
    assert act_resp.json()["multiplier"] == 2

    # Submit answer
    ans_resp = auth_client.post(
        f"/api/sessions/{session_code}/answer",
        json={
            "participant_id": participant_id,
            "question_id": question["id"],
            "answer_text": "Continuous Improvement",
            "question_index": 0,
            "is_retry": False,
        },
    )
    assert ans_resp.status_code == 200
    # Question point is 2 -> doubled to 4
    assert ans_resp.json()["points_awarded"] == 4


# =============================================================================
# 4. SPACED RETRIEVAL SECOND CHANCE & COOLDOWN TESTS
# =============================================================================

def test_api_second_chance_cooldown_and_single_submission(auth_client: TestClient):
    """
    Second chance enforces 3-question cooldown gap, reshuffles options on retry,
    and updates existing submission without creating duplicate rows (Q06).
    """
    session_code, participant_id = setup_active_learning_session(auth_client)

    q_resp = auth_client.get(f"/api/sessions/{session_code}/questions?participant_id={participant_id}")
    questions = q_resp.json()

    # Step 0: Miss Question 0
    auth_client.post(
        f"/api/sessions/{session_code}/answer",
        json={
            "participant_id": participant_id,
            "question_id": questions[0]["id"],
            "answer_text": "Defect Tolerance",
            "question_index": 0,
            "is_retry": False,
        },
    )

    # Grant second_chance in inventory
    db = get_test_db()
    try:
        p = db.get(Participant, participant_id)
        gs = p.game_state or {}
        gs["inventory"] = ["second_chance"]
        p.game_state = gs
        db.commit()
    finally:
        db.close()

    # Try activating at Question 1 (gap = 1 < 3) -> should fail with 400
    fail_gap1 = auth_client.post(
        f"/api/sessions/{session_code}/powerup",
        json={
            "participant_id": participant_id,
            "powerup": "second_chance",
            "current_question_index": 1,
        },
    )
    assert fail_gap1.status_code == 400
    assert "cooldown" in fail_gap1.json()["detail"].lower()

    # Answer Questions 1 and 2 to advance past cooldown gap
    for idx in [1, 2]:
        auth_client.post(
            f"/api/sessions/{session_code}/answer",
            json={
                "participant_id": participant_id,
                "question_id": questions[idx]["id"],
                "answer_text": "Continuous Improvement",
                "question_index": idx,
                "is_retry": False,
            },
        )

    # At Question 3 (gap = 3 - 0 = 3 >= 3) -> cooldown satisfied!
    success_act = auth_client.post(
        f"/api/sessions/{session_code}/powerup",
        json={
            "participant_id": participant_id,
            "powerup": "second_chance",
            "current_question_index": 3,
        },
    )
    assert success_act.status_code == 200
    retry_q = success_act.json()["retry_question"]
    assert retry_q["id"] == questions[0]["id"]
    assert retry_q["attempt"] == 2

    # Submit retry answer correctly
    retry_ans = auth_client.post(
        f"/api/sessions/{session_code}/answer",
        json={
            "participant_id": participant_id,
            "question_id": questions[0]["id"],
            "answer_text": "Continuous Improvement",
            "question_index": 3,
            "is_retry": True,
        },
    )
    assert retry_ans.status_code == 200
    assert retry_ans.json()["is_correct"] is True
    assert retry_ans.json()["points_awarded"] == 2

    # Verify Database Integrity (Strict Q06: Only 1 submission record exists for Q0)
    db_verify = get_test_db()
    try:
        subs = (
            db_verify.query(Submission)
            .filter(
                Submission.participant_id == participant_id,
                Submission.question_id == questions[0]["id"],
            )
            .all()
        )
        assert len(subs) == 1
        assert subs[0].is_correct == 1
        assert subs[0].answer_text == "Continuous Improvement"
    finally:
        db_verify.close()


# =============================================================================
# 5. WEB AJAX BRIDGE ENDPOINTS
# =============================================================================

def test_web_ajax_endpoints_integration(auth_client: TestClient):
    """Verify web client endpoints (/session/{code}/...) handle AJAX calls smoothly."""
    session_code, participant_id = setup_active_learning_session(auth_client)

    q_resp = auth_client.get(f"/api/sessions/{session_code}/questions?participant_id={participant_id}")
    question = q_resp.json()[0]

    # 1. AJAX Status
    st_resp = auth_client.get(
        f"/session/{session_code}/game-status?participant_id={participant_id}"
    )
    assert st_resp.status_code == 200
    assert st_resp.json()["mode"] == "learning"

    # 2. AJAX Answer
    ans_resp = auth_client.post(
        f"/session/{session_code}/answer",
        json={
            "participant_id": participant_id,
            "question_id": question["id"],
            "answer_text": "Continuous Improvement",
            "question_index": 0,
            "is_retry": False,
        },
    )
    assert ans_resp.status_code == 200
    assert ans_resp.json()["is_correct"] is True
