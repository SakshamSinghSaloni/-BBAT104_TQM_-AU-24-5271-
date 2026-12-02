"""
Unit and integration tests for the Dual Assessment Modes & Game Engine.
Verifies:
- Deterministic option shuffling across participants and attempts
- Streak tracking and powerup drops (threshold = 3 consecutive correct)
- Hard cap of maximum 3 powerups per student (TQM Upper Specification Limit)
- Spaced Retrieval Second Chance 3-question cooldown
- Second Chance single-submission database update (Q06 compliance)
- 50:50 distractor elimination
- Double Surge 2x points multiplier
- Strict Assessment Mode rejection of powerups (HTTP 403 Forbidden)
"""

import pytest
from fastapi import HTTPException

from backend.db_models import Participant, Question, Quiz, Session, Submission
from backend.services.game_service import (
    CORE_POWERUPS,
    MAX_POWERUPS,
    SECOND_CHANCE_COOLDOWN,
    STREAK_THRESHOLD,
    GameService,
    get_shuffled_options,
)


def test_deterministic_option_shuffling():
    options = ["A", "B", "C", "D"]
    part_1 = 101
    part_2 = 202
    q_id = 5

    # Same participant and question generates identical order
    order_1a = get_shuffled_options(options, part_1, q_id, attempt=1)
    order_1b = get_shuffled_options(options, part_1, q_id, attempt=1)
    assert order_1a == order_1b

    # Attempt 2 (Second Chance reshuffle) produces distinct seed
    order_attempt_2 = get_shuffled_options(options, part_1, q_id, attempt=2)
    # Both are permutations of the original options
    assert sorted(order_attempt_2) == sorted(options)


def test_streak_increment_and_powerup_award(db_session):
    # Setup Quiz in Learning Mode
    quiz = Quiz(title="TQM Learning Quiz", mode="learning")
    db_session.add(quiz)
    db_session.commit()

    questions = []
    for i in range(5):
        q = Question(
            quiz_id=quiz.id,
            question_text=f"Question {i + 1}",
            question_type="mcq",
            options_json='["True", "False"]',
            correct_answer="True",
            points=1,
            order_index=i,
        )
        db_session.add(q)
        questions.append(q)
    db_session.commit()

    session = Session(quiz_id=quiz.id, session_code="LRN001", status="active")
    db_session.add(session)
    db_session.commit()

    participant = Participant(
        session_id=session.id, student_name="Alice Smith", student_identifier="STU-01"
    )
    db_session.add(participant)
    db_session.commit()

    svc = GameService(db_session)

    # Question 1: Correct -> streak = 1, no powerup
    res1 = svc.process_single_answer(
        session_code="LRN001",
        participant_id=participant.id,
        question_id=questions[0].id,
        chosen_answer="True",
        question_index=0,
    )
    assert res1["is_correct"] is True
    assert res1["streak"] == 1
    assert res1["powerup_awarded"] is None
    assert len(res1["inventory"]) == 0

    # Question 2: Correct -> streak = 2, no powerup
    res2 = svc.process_single_answer(
        session_code="LRN001",
        participant_id=participant.id,
        question_id=questions[1].id,
        chosen_answer="True",
        question_index=1,
    )
    assert res2["streak"] == 2
    assert res2["powerup_awarded"] is None

    # Question 3: Correct -> streak hits 3 -> awards powerup!
    res3 = svc.process_single_answer(
        session_code="LRN001",
        participant_id=participant.id,
        question_id=questions[2].id,
        chosen_answer="True",
        question_index=2,
    )
    assert res3["streak"] == 0  # Streak resets on reward trigger
    assert res3["powerup_awarded"] in CORE_POWERUPS
    assert len(res3["inventory"]) == 1
    assert res3["total_powerups_awarded"] == 1


def test_hard_cap_maximum_3_powerups(db_session):
    quiz = Quiz(title="Cap Test Quiz", mode="learning")
    db_session.add(quiz)
    db_session.commit()

    questions = []
    for i in range(12):
        q = Question(
            quiz_id=quiz.id,
            question_text=f"Question {i + 1}",
            question_type="true_false",
            correct_answer="True",
            points=1,
            order_index=i,
        )
        db_session.add(q)
        questions.append(q)
    db_session.commit()

    session = Session(quiz_id=quiz.id, session_code="CAP001", status="active")
    db_session.add(session)
    db_session.commit()

    participant = Participant(
        session_id=session.id, student_name="Bob Jones", student_identifier="STU-02"
    )
    db_session.add(participant)
    db_session.commit()

    svc = GameService(db_session)

    # Student answers 9 questions correctly (3 streaks of 3) -> 3 powerups awarded
    for i in range(9):
        res = svc.process_single_answer(
            session_code="CAP001",
            participant_id=participant.id,
            question_id=questions[i].id,
            chosen_answer="True",
            question_index=i,
        )
    assert res["total_powerups_awarded"] == 3
    assert len(res["inventory"]) == 3

    # Answer 3 more correctly (Streak 4) -> Cap reached, no 4th powerup awarded!
    for i in range(9, 12):
        res = svc.process_single_answer(
            session_code="CAP001",
            participant_id=participant.id,
            question_id=questions[i].id,
            chosen_answer="True",
            question_index=i,
        )
    assert res["total_powerups_awarded"] == 3
    assert len(res["inventory"]) == 3


def test_wrong_answer_resets_streak_and_logs_missed(db_session):
    quiz = Quiz(title="Streak Reset Quiz", mode="learning")
    db_session.add(quiz)
    db_session.commit()

    q1 = Question(
        quiz_id=quiz.id,
        question_text="Q1",
        question_type="true_false",
        correct_answer="True",
        points=1,
        order_index=0,
    )
    q2 = Question(
        quiz_id=quiz.id,
        question_text="Q2",
        question_type="true_false",
        correct_answer="True",
        points=1,
        order_index=1,
    )
    db_session.add_all([q1, q2])
    db_session.commit()

    session = Session(quiz_id=quiz.id, session_code="RST001", status="active")
    db_session.add(session)
    db_session.commit()

    participant = Participant(
        session_id=session.id, student_name="Charlie Brown", student_identifier="STU-03"
    )
    db_session.add(participant)
    db_session.commit()

    svc = GameService(db_session)

    # Q1 correct -> streak = 1
    svc.process_single_answer("RST001", participant.id, q1.id, "True", 0)

    # Q2 wrong -> streak resets to 0
    res = svc.process_single_answer("RST001", participant.id, q2.id, "False", 1)
    assert res["is_correct"] is False
    assert res["streak"] == 0

    status = svc.get_game_status("RST001", participant.id)
    assert status["missed_questions_count"] == 1


def test_spaced_second_chance_cooldown(db_session):
    quiz = Quiz(title="Spaced Cooldown Quiz", mode="learning")
    db_session.add(quiz)
    db_session.commit()

    questions = []
    for i in range(6):
        q = Question(
            quiz_id=quiz.id,
            question_text=f"Q{i + 1}",
            question_type="mcq",
            options_json='["A", "B", "C", "D"]',
            correct_answer="A",
            points=2,
            order_index=i,
        )
        db_session.add(q)
        questions.append(q)
    db_session.commit()

    session = Session(quiz_id=quiz.id, session_code="SPD001", status="active")
    db_session.add(session)
    db_session.commit()

    participant = Participant(
        session_id=session.id, student_name="Dana Scully", student_identifier="STU-04"
    )
    # Manually grant Second Chance in inventory for test isolation
    participant.game_state = {
        "streak": 0,
        "total_powerups_awarded": 1,
        "inventory": ["second_chance"],
        "missed_questions": [],
    }
    db_session.add(participant)
    db_session.commit()

    svc = GameService(db_session)

    # Q0: Student misses Question 0
    svc.process_single_answer("SPD001", participant.id, questions[0].id, "B", question_index=0)

    # Q1 (gap = 1): Attempt Second Chance -> Rejected (cooldown)
    with pytest.raises(HTTPException) as exc_info:
        svc.activate_powerup("SPD001", participant.id, "second_chance", current_question_index=1)
    assert exc_info.value.status_code == 400
    assert "cooldown" in exc_info.value.detail.lower()

    # Q2 (gap = 2): Attempt Second Chance -> Rejected (cooldown)
    with pytest.raises(HTTPException) as exc_info:
        svc.activate_powerup("SPD001", participant.id, "second_chance", current_question_index=2)
    assert exc_info.value.status_code == 400

    # Q3 (gap = 3): Cooldown satisfied! Second Chance succeeds!
    res = svc.activate_powerup("SPD001", participant.id, "second_chance", current_question_index=3)
    assert res["powerup"] == "second_chance"
    assert res["retry_question"]["id"] == questions[0].id
    assert res["retry_question"]["attempt"] == 2
    assert "second_chance" not in res["inventory"]


def test_second_chance_single_submission_update_q06(db_session):
    quiz = Quiz(title="Q06 Integrity Quiz", mode="learning")
    db_session.add(quiz)
    db_session.commit()

    q1 = Question(
        quiz_id=quiz.id,
        question_text="Identify Quality Goal",
        question_type="mcq",
        options_json='["Q01", "Q06", "Q09"]',
        correct_answer="Q06",
        points=5,
        order_index=0,
    )
    db_session.add(q1)
    db_session.commit()

    session = Session(quiz_id=quiz.id, session_code="Q06001", status="active")
    db_session.add(session)
    db_session.commit()

    participant = Participant(
        session_id=session.id, student_name="Evan Stone", student_identifier="STU-05"
    )
    db_session.add(participant)
    db_session.commit()

    svc = GameService(db_session)

    # 1. First attempt: student answers incorrectly with "Q01"
    svc.process_single_answer("Q06001", participant.id, q1.id, "Q01", question_index=0)

    # Verify exactly 1 submission in DB with 0 points
    subs = db_session.query(Submission).filter_by(participant_id=participant.id).all()
    assert len(subs) == 1
    assert subs[0].answer_text == "Q01"
    assert subs[0].is_correct == 0
    assert subs[0].points_awarded == 0

    # 2. Second Chance Retry: student answers correctly with "Q06" (is_retry=True)
    svc.process_single_answer(
        "Q06001", participant.id, q1.id, "Q06", question_index=3, is_retry=True
    )

    # Crucial Q06 verification: STILL exactly 1 submission in DB (updated, not duplicated!)
    subs_after = db_session.query(Submission).filter_by(participant_id=participant.id).all()
    assert len(subs_after) == 1
    assert subs_after[0].answer_text == "Q06"
    assert subs_after[0].is_correct == 1
    assert subs_after[0].points_awarded == 5


def test_fifty_fifty_powerup(db_session):
    quiz = Quiz(title="50:50 Quiz", mode="learning")
    db_session.add(quiz)
    db_session.commit()

    q1 = Question(
        quiz_id=quiz.id,
        question_text="What is ISO 9001?",
        question_type="mcq",
        options_json='["Quality Management", "Safety", "Environmental", "Financial"]',
        correct_answer="Quality Management",
        points=2,
        order_index=0,
    )
    db_session.add(q1)
    db_session.commit()

    session = Session(quiz_id=quiz.id, session_code="FF001", status="active")
    db_session.add(session)
    db_session.commit()

    participant = Participant(
        session_id=session.id, student_name="Fiona Green", student_identifier="STU-06"
    )
    participant.game_state = {"inventory": ["fifty_fifty"]}
    db_session.add(participant)
    db_session.commit()

    svc = GameService(db_session)

    res = svc.activate_powerup(
        "FF001", participant.id, "fifty_fifty", current_question_id=q1.id
    )
    assert res["powerup"] == "fifty_fifty"
    assert len(res["eliminated_options"]) == 2
    # Verify the correct answer was NOT eliminated
    assert "Quality Management" not in res["eliminated_options"]


def test_double_surge_powerup(db_session):
    quiz = Quiz(title="Surge Quiz", mode="learning")
    db_session.add(quiz)
    db_session.commit()

    q1 = Question(
        quiz_id=quiz.id,
        question_text="Surge Q",
        question_type="true_false",
        correct_answer="True",
        points=3,
        order_index=0,
    )
    db_session.add(q1)
    db_session.commit()

    session = Session(quiz_id=quiz.id, session_code="SRG001", status="active")
    db_session.add(session)
    db_session.commit()

    participant = Participant(
        session_id=session.id, student_name="George Clark", student_identifier="STU-07"
    )
    participant.game_state = {"inventory": ["double_surge"]}
    db_session.add(participant)
    db_session.commit()

    svc = GameService(db_session)

    # Activate Double Surge
    act = svc.activate_powerup("SRG001", participant.id, "double_surge")
    assert act["multiplier"] == 2

    # Answer question correctly: receives 3 * 2 = 6 points!
    res = svc.process_single_answer("SRG001", participant.id, q1.id, "True", 0)
    assert res["points_awarded"] == 6


@pytest.mark.parametrize("strict_mode", ["class_test", "assessment", "cbt"])
def test_assessment_mode_strictly_forbids_powerups_and_retries(db_session, strict_mode):
    quiz = Quiz(title=f"Strict Exam {strict_mode}", mode=strict_mode)
    db_session.add(quiz)
    db_session.commit()

    q1 = Question(
        quiz_id=quiz.id,
        question_text="Strict Q1",
        question_type="true_false",
        correct_answer="True",
        points=2,
        order_index=0,
    )
    db_session.add(q1)
    db_session.commit()

    session = Session(quiz_id=quiz.id, session_code=f"STR_{strict_mode[:4].upper()}", status="active")
    db_session.add(session)
    db_session.commit()

    participant = Participant(
        session_id=session.id, student_name="Hannah Montana", student_identifier="STU-08"
    )
    participant.game_state = {"inventory": ["second_chance"]}
    db_session.add(participant)
    db_session.commit()

    svc = GameService(db_session)

    # Powerup activation must be rejected with HTTP 403 Forbidden
    with pytest.raises(HTTPException) as exc_info:
        svc.activate_powerup(session.session_code, participant.id, "second_chance", current_question_index=3)
    assert exc_info.value.status_code == 403

    # Retrying an answer outside Learning Mode must be rejected with HTTP 403 Forbidden
    with pytest.raises(HTTPException) as exc_info:
        svc.process_single_answer(session.session_code, participant.id, q1.id, "True", 0, is_retry=True)
    assert exc_info.value.status_code == 403


def test_consecutive_streaks_award_distinct_powerups(db_session):
    """
    Verifies DEF-019 fix: Powerups are drawn without replacement across consecutive streaks.
    Even if a student spends their powerup immediately, the next 3-streak milestone must
    award a distinct unearned powerup until all core powerups have been awarded.
    """
    quiz = Quiz(title="TQM Distinct Powerup Test", mode="learning")
    db_session.add(quiz)
    db_session.commit()

    questions = []
    for i in range(10):
        q = Question(
            quiz_id=quiz.id,
            question_text=f"Question {i + 1}",
            question_type="true_false",
            correct_answer="True",
            points=1,
            order_index=i,
        )
        db_session.add(q)
        questions.append(q)
    db_session.commit()

    session = Session(quiz_id=quiz.id, session_code="DSTNCT01", status="active")
    db_session.add(session)
    db_session.commit()

    participant = Participant(
        session_id=session.id, student_name="Student Test", student_identifier="STU-DIST-01"
    )
    db_session.add(participant)
    db_session.commit()

    svc = GameService(db_session)

    # Streak 1: Answer questions 0, 1, 2 correctly
    for idx in range(3):
        res = svc.process_single_answer("DSTNCT01", participant.id, questions[idx].id, "True", idx)

    p1 = res["powerup_awarded"]
    assert p1 in CORE_POWERUPS
    assert res["inventory"] == [p1]

    # Student spends powerup 1 -> inventory is now completely empty
    participant.game_state["inventory"] = []
    db_session.commit()

    # Streak 2: Answer questions 3, 4, 5 correctly
    for idx in range(3, 6):
        res = svc.process_single_answer("DSTNCT01", participant.id, questions[idx].id, "True", idx)

    p2 = res["powerup_awarded"]
    assert p2 in CORE_POWERUPS
    assert p2 != p1, f"Expected distinct powerup on second streak, but got duplicate: {p2}"

    # Student spends powerup 2 -> inventory empty again
    participant.game_state["inventory"] = []
    db_session.commit()

    # Streak 3: Answer questions 6, 7, 8 correctly
    for idx in range(6, 9):
        res = svc.process_single_answer("DSTNCT01", participant.id, questions[idx].id, "True", idx)

    p3 = res["powerup_awarded"]
    assert p3 in CORE_POWERUPS
    assert p3 != p1 and p3 != p2, f"Expected third distinct powerup, but got: {p3}"
    assert set([p1, p2, p3]) == set(CORE_POWERUPS)

    # Cap reached: 3 powerups awarded. 4th streak milestone (or additional answers) does not award more
    participant.game_state["inventory"] = []
    db_session.commit()
    res10 = svc.process_single_answer("DSTNCT01", participant.id, questions[9].id, "True", 9)
    assert res10["powerup_awarded"] is None

