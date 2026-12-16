"""
Web page routes for Student Quiz Operations (Join, Take, Results).
Designed for seamless, friction-free participation without mandatory student accounts.
"""

from __future__ import annotations

from pathlib import Path
from typing import Optional
from fastapi import APIRouter, Depends, Form, HTTPException, Query, Request, status
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.models import AnswerSubmission, StudentQuizResult, SubmissionDetailResponse, normalize_quiz_mode
from backend.services.grading_service import GradingService, clean_score_value
from backend.services.session_service import SessionService

router = APIRouter(tags=["Student Web Pages"])

TEMPLATES_DIR = Path(__file__).resolve().parent.parent / "templates"
templates = Jinja2Templates(directory=str(TEMPLATES_DIR))


@router.get("/join", response_class=HTMLResponse)
def get_join(request: Request, code: Optional[str] = Query(None), ended: Optional[str] = Query(None)):
    """Render the student entry screen."""
    context = {"request": request, "initial_code": code, "student_name": None, "current_user": None}
    if ended:
        context["flash_message"] = f"Session '{ended.strip().upper()}' has concluded and is no longer accepting responses."
        context["flash_type"] = "warning"
    return templates.TemplateResponse(
        request=request,
        name="student/join.html",
        context=context,
    )


@router.post("/join", response_class=HTMLResponse)
def post_join(
    request: Request,
    session_code: str = Form(...),
    student_name: str = Form(...),
    student_identifier: str = Form(...),
    db: Session = Depends(get_db),
):
    """
    Register student into the assessment room.
    Validates session status and prevents duplicate participants.
    Preserves student_name on validation or duplicate conflict (sticky form UX).
    """
    session_service = SessionService(db)
    clean_code = session_code.strip().upper()

    try:
        participant = session_service.join_session(
            session_code=clean_code,
            student_name=student_name,
            student_identifier=student_identifier,
        )
        return RedirectResponse(
            url=f"/session/{clean_code}/take?participant_id={participant.id}",
            status_code=status.HTTP_303_SEE_OTHER,
        )
    except (HTTPException, ValueError) as e:
        err_msg = e.detail if isinstance(e, HTTPException) else str(e)
        return templates.TemplateResponse(
            request=request,
            name="student/join.html",
            context={
                "request": request,
                "initial_code": clean_code,
                "student_name": student_name,
                "current_user": None,
                "flash_message": err_msg,
                "flash_type": "danger",
            },
            status_code=status.HTTP_400_BAD_REQUEST,
        )


@router.get("/session/{session_code}/take", response_class=HTMLResponse)
def get_take_quiz(
    session_code: str,
    request: Request,
    participant_id: int = Query(...),
    db: Session = Depends(get_db),
):
    """Render the assessment interface for an active session."""
    session_service = SessionService(db)
    clean_code = session_code.strip().upper()

    session = session_service.get_session_by_code(clean_code)
    if session.quiz and normalize_quiz_mode(session.quiz.mode) == "cbt":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Real CBT exams must be taken through the verified /cbt/checkin portal.",
        )
    participant = session_service.session_repo.get_participant_by_id(participant_id)

    if not participant or participant.session_id != session.id:
        return RedirectResponse(url="/join", status_code=status.HTTP_303_SEE_OTHER)

    # Check if participant has already submitted answers
    existing_submissions = session_service.session_repo.list_submissions_by_participant(participant_id)
    if existing_submissions:
        return RedirectResponse(
            url=f"/session/{clean_code}/results?participant_id={participant_id}",
            status_code=status.HTTP_303_SEE_OTHER,
        )

    # Enforce active session status: If session ended and student did not submit, evict to /join
    if session.status != "active":
        return RedirectResponse(
            url=f"/join?ended={clean_code}",
            status_code=status.HTTP_303_SEE_OTHER,
        )

    quiz = session.quiz
    questions = session_service.get_questions_for_student(clean_code, participant_id=participant_id)

    return templates.TemplateResponse(
        request=request,
        name="student/take.html",
        context={
            "request": request,
            "current_user": None,
            "session": session,
            "quiz": quiz,
            "quiz_mode": normalize_quiz_mode(getattr(quiz, "mode", None)),
            "participant": participant,
            "questions": questions,
        },
    )


@router.post("/session/{session_code}/submit")
async def post_submit_quiz(
    session_code: str,
    request: Request,
    db: Session = Depends(get_db),
):
    """Process and auto-grade submitted test answers."""
    session_service = SessionService(db)
    clean_code = session_code.strip().upper()

    form_data = await request.form()
    participant_id_str = form_data.get("participant_id")
    if not participant_id_str:
        return RedirectResponse(url="/join", status_code=status.HTTP_303_SEE_OTHER)

    participant_id = int(participant_id_str)
    session = session_service.get_session_by_code(clean_code)
    questions = session_service.question_repo.list_by_quiz(session.quiz_id)

    answers: list[AnswerSubmission] = []
    for q in questions:
        ans_key = f"q_{q['id']}"
        ans_val = str(form_data.get(ans_key, "")).strip()
        answers.append(AnswerSubmission(question_id=q["id"], answer_text=ans_val))

    try:
        session_service.submit_answers(
            session_code=clean_code,
            participant_id=participant_id,
            answers=answers,
        )
    except HTTPException as e:
        # If duplicate submission, still send to results view
        if e.status_code == status.HTTP_409_CONFLICT:
            return RedirectResponse(
                url=f"/session/{clean_code}/results?participant_id={participant_id}",
                status_code=status.HTTP_303_SEE_OTHER,
            )
        # If session has ended, redirect to /join with ended notice
        if e.status_code == status.HTTP_400_BAD_REQUEST and "ended" in str(e.detail).lower():
            return RedirectResponse(
                url=f"/join?ended={clean_code}",
                status_code=status.HTTP_303_SEE_OTHER,
            )
        raise e

    return RedirectResponse(
        url=f"/session/{clean_code}/results?participant_id={participant_id}",
        status_code=status.HTTP_303_SEE_OTHER,
    )


@router.get("/session/{session_code}/results", response_class=HTMLResponse)
def get_student_results(
    session_code: str,
    request: Request,
    participant_id: int = Query(...),
    db: Session = Depends(get_db),
):
    """Display individual scorecard and question answer breakdown for a participant."""
    session_service = SessionService(db)
    clean_code = session_code.strip().upper()

    session = session_service.get_session_by_code(clean_code)
    if session.quiz and normalize_quiz_mode(session.quiz.mode) == "cbt":
        from backend.repositories.cbt_repo import CBTRepository

        cfg = CBTRepository(db).get_config_by_session_id(session.id)
        if not cfg or not cfg.results_published:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Official CBT results and answer keys are withheld until published by the Exam Controller.",
            )
    participant = session_service.session_repo.get_participant_by_id(participant_id)
    if not participant or participant.session_id != session.id:
        return RedirectResponse(url="/join", status_code=status.HTTP_303_SEE_OTHER)

    submissions = session_service.session_repo.list_submissions_by_participant(participant_id)
    questions = session_service.question_repo.list_by_quiz(session.quiz_id)
    q_map = {q["id"]: q for q in questions}

    total_score = 0.0
    max_score = sum(q["points"] for q in questions)
    details: list[SubmissionDetailResponse] = []

    for s in submissions:
        q = q_map.get(s.question_id)
        if q:
            is_correct = bool(s.is_correct)
            total_score += s.points_awarded
            details.append(
                SubmissionDetailResponse(
                    question_id=q["id"],
                    question_text=q["question_text"],
                    submitted_answer=s.answer_text,
                    correct_answer=q["correct_answer"],
                    accepted_answers=q.get("accepted_answers"),
                    is_correct=is_correct,
                    points_awarded=clean_score_value(s.points_awarded),
                    max_points=q["points"],
                )
            )

    clean_total = clean_score_value(total_score)
    pct = round((total_score / max_score * 100), 1) if max_score > 0 else 0.0

    result = StudentQuizResult(
        participant_id=participant.id,
        student_name=participant.student_name,
        student_identifier=participant.student_identifier,
        total_score=clean_total,
        max_score=max_score,
        percentage=pct,
        details=details,
    )

    game_state = participant.game_state or {}
    quiz_mode = normalize_quiz_mode(getattr(session.quiz, "mode", None))

    return templates.TemplateResponse(
        request=request,
        name="student/results.html",
        context={
            "request": request,
            "current_user": None,
            "session_code": clean_code,
            "result": result,
            "quiz_mode": quiz_mode,
            "game_state": game_state,
        },
    )


# =============================================================================
# Learning Mode AJAX Fetch Endpoints
# =============================================================================

@router.post("/session/{session_code}/answer")
async def post_single_answer_ajax(
    session_code: str,
    request: Request,
    db: Session = Depends(get_db),
):
    """AJAX endpoint for evaluating a single question and updating game state."""
    from backend.services.game_service import GameService

    data = await request.json()
    clean_code = session_code.strip().upper()
    service = GameService(db)

    return service.process_single_answer(
        session_code=clean_code,
        participant_id=int(data["participant_id"]),
        question_id=int(data["question_id"]),
        chosen_answer=str(data.get("answer_text", "")),
        question_index=int(data.get("question_index", 0)),
        is_retry=bool(data.get("is_retry", False)),
    )


@router.post("/session/{session_code}/powerup")
async def post_powerup_ajax(
    session_code: str,
    request: Request,
    db: Session = Depends(get_db),
):
    """AJAX endpoint for activating a powerup from student inventory."""
    from backend.services.game_service import GameService

    data = await request.json()
    clean_code = session_code.strip().upper()
    service = GameService(db)

    return service.activate_powerup(
        session_code=clean_code,
        participant_id=int(data["participant_id"]),
        powerup_slug=str(data["powerup"]),
        current_question_id=int(data["current_question_id"]) if data.get("current_question_id") else None,
        current_question_index=int(data.get("current_question_index", 0)),
        is_final_round=bool(data.get("is_final_round", False)),
    )


@router.get("/session/{session_code}/game-status")
def get_game_status_ajax(
    session_code: str,
    participant_id: int,
    db: Session = Depends(get_db),
):
    """AJAX endpoint for retrieving current streak, inventory, and cooldowns."""
    from backend.services.game_service import GameService

    clean_code = session_code.strip().upper()
    service = GameService(db)
    return service.get_game_status(
        session_code=clean_code,
        participant_id=participant_id,
    )
