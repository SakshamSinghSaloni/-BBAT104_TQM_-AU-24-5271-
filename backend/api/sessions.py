"""
REST API endpoints for Quiz Sessions, Student Join, and Answer Submission.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.middleware.auth import (
    TenantContext,
    require_roles,
)
from backend.models import (
    ParticipantJoin,
    ParticipantResponse,
    PowerupActivationPayload,
    QuizSubmissionPayload,
    SessionCreate,
    SessionResponse,
    SingleAnswerPayload,
    StudentQuizResult,
    normalize_quiz_mode,
)
from backend.services.diagnostic_service import diagnostic_export_http_response
from backend.services.game_service import GameService
from backend.services.quiz_service import QuizService
from backend.services.session_service import SessionService

router = APIRouter(prefix="/api/sessions", tags=["Sessions"])


def _authorize_session_quiz(db: Session, quiz_id: int, ctx: TenantContext) -> None:
    quiz = QuizService(db).get_quiz(quiz_id)
    if quiz:
        QuizService.assert_quiz_access(quiz, ctx)


def _to_session_response(session, *, include_quiz_title: bool = False) -> SessionResponse:
    """Serialize a Session ORM instance consistently across endpoints."""
    quiz = getattr(session, "quiz", None)
    return SessionResponse(
        id=session.id,
        quiz_id=session.quiz_id,
        session_code=session.session_code,
        status=session.status,
        started_at=session.started_at,
        ended_at=session.ended_at,
        quiz_title=quiz.title if (include_quiz_title and quiz) else None,
        mode=normalize_quiz_mode(getattr(quiz, "mode", None)),
        participant_count=len(session.participants),
    )


@router.post("", response_model=SessionResponse, status_code=status.HTTP_201_CREATED)
def create_session(
    payload: SessionCreate,
    db: Session = Depends(get_db),
    ctx: TenantContext = Depends(require_roles("institution_admin", "instructor", "exam_controller")),
):
    """
    Educator launches an assessment session for a quiz within their active workspace.
    Generates an authenticated unique 6-character session code.
    """
    _authorize_session_quiz(db, payload.quiz_id, ctx)
    service = SessionService(db)
    session = service.create_session(payload.quiz_id)
    return _to_session_response(session)


@router.get("", response_model=List[SessionResponse])
def list_sessions(
    db: Session = Depends(get_db),
    ctx: TenantContext = Depends(require_roles("institution_admin", "instructor", "exam_controller")),
):
    """List quiz sessions scoped to the active institution workspace and role."""
    service = SessionService(db)
    sessions = service.list_all_sessions(
        creator_id=ctx.user.id,
        institution_id=ctx.institution_id,
        role=ctx.role,
    )
    return [_to_session_response(s, include_quiz_title=True) for s in sessions]


@router.get("/{session_id}", response_model=SessionResponse)
def get_session(session_id: int, db: Session = Depends(get_db)):
    """Retrieve details for a specific session."""
    service = SessionService(db)
    session = service.get_session(session_id)
    return _to_session_response(session, include_quiz_title=True)


@router.post("/{session_id}/end", response_model=SessionResponse)
def end_session(
    session_id: int,
    db: Session = Depends(get_db),
    ctx: TenantContext = Depends(require_roles("institution_admin", "instructor", "exam_controller")),
):
    """Terminate an active session after verifying tenant ownership."""
    service = SessionService(db)
    existing = service.get_session(session_id)
    _authorize_session_quiz(db, existing.quiz_id, ctx)
    session = service.end_session(session_id)
    return _to_session_response(session)


@router.get("/{session_id}/results", response_model=Dict[str, Any])
def get_session_results(
    session_id: int,
    db: Session = Depends(get_db),
    ctx: TenantContext = Depends(require_roles("institution_admin", "instructor", "exam_controller")),
):
    """Retrieve analytics and leaderboard for a session in the active workspace."""
    service = SessionService(db)
    existing = service.get_session(session_id)
    _authorize_session_quiz(db, existing.quiz_id, ctx)
    return service.get_session_results(session_id)


@router.get("/{session_id}/diagnostics", response_model=None)
def get_session_diagnostics_api(
    session_id: int,
    fmt: Optional[str] = None,
    db: Session = Depends(get_db),
    ctx: TenantContext = Depends(require_roles("institution_admin", "instructor", "exam_controller")),
):
    """Retrieve Student, Topic, and Question-Type diagnostic breakdown (JSON, CSV, or PDF)."""
    service = SessionService(db)
    existing = service.get_session(session_id)
    _authorize_session_quiz(db, existing.quiz_id, ctx)
    report = service.get_session_diagnostics(session_id)
    if fmt:
        return diagnostic_export_http_response(report, fmt)
    return report


# =============================================================================
# Student Flow Endpoints (Ephemeral / No Account Required)
# =============================================================================

@router.post("/{session_code}/join", response_model=ParticipantResponse, status_code=status.HTTP_201_CREATED)
def join_session(session_code: str, payload: ParticipantJoin, db: Session = Depends(get_db)):
    """
    Student joins an active session by session code.
    Validates session status and prevents duplicate participants.
    """
    service = SessionService(db)
    participant = service.join_session(
        session_code=session_code,
        student_name=payload.student_name,
        student_identifier=payload.student_identifier,
    )
    return ParticipantResponse(
        id=participant.id,
        session_id=participant.session_id,
        student_name=participant.student_name,
        student_identifier=participant.student_identifier,
        joined_at=participant.joined_at,
    )


@router.get("/{session_code}/questions", response_model=List[Dict[str, Any]])
def get_session_questions(session_code: str, db: Session = Depends(get_db)):
    """Retrieve quiz questions for an active session (excluding correct answers)."""
    service = SessionService(db)
    return service.get_questions_for_student(session_code)


@router.post("/{session_code}/submit", response_model=StudentQuizResult)
def submit_quiz_answers(
    session_code: str,
    payload: QuizSubmissionPayload,
    db: Session = Depends(get_db),
):
    """
    Submit and auto-grade all answers for a participant.
    Prevents duplicate submissions.
    """
    service = SessionService(db)
    return service.submit_answers(
        session_code=session_code,
        participant_id=payload.participant_id,
        answers=payload.answers,
    )


@router.post("/{session_code}/answer", response_model=Dict[str, Any])
def submit_single_answer(
    session_code: str,
    payload: SingleAnswerPayload,
    db: Session = Depends(get_db),
):
    """
    Submit an individual question answer for real-time grading, streak tracking,
    and powerup drops (Learning Mode).
    """
    service = GameService(db)
    return service.process_single_answer(
        session_code=session_code,
        participant_id=payload.participant_id,
        question_id=payload.question_id,
        chosen_answer=payload.answer_text,
        question_index=payload.question_index,
        is_retry=payload.is_retry,
    )


@router.post("/{session_code}/powerup", response_model=Dict[str, Any])
def activate_powerup(
    session_code: str,
    payload: PowerupActivationPayload,
    db: Session = Depends(get_db),
):
    """
    Activate a powerup from inventory (50:50, Second Chance, Double Surge).
    Strictly forbidden in Assessment Mode.
    """
    service = GameService(db)
    return service.activate_powerup(
        session_code=session_code,
        participant_id=payload.participant_id,
        powerup_slug=payload.powerup,
        current_question_id=payload.current_question_id,
        current_question_index=payload.current_question_index,
        is_final_round=payload.is_final_round,
    )


@router.get("/{session_code}/game-status", response_model=Dict[str, Any])
def get_game_status(
    session_code: str,
    participant_id: int,
    db: Session = Depends(get_db),
):
    """Fetch live game state, streak, and inventory for a participant."""
    service = GameService(db)
    return service.get_game_status(
        session_code=session_code,
        participant_id=participant_id,
    )
