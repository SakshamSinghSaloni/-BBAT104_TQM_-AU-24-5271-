"""
FastAPI route handlers for Question CRUD operations with multi-tenant RBAC isolation.
"""

from __future__ import annotations

from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.middleware.auth import TenantContext, get_tenant_context_optional
from backend.models import QuestionCreate, QuestionResponse, QuestionUpdate
from backend.services.question_service import QuestionService
from backend.services.quiz_service import QuizService

router = APIRouter(tags=["Questions"])


def _authorize_quiz_id(db: Session, quiz_id: int, ctx: Optional[TenantContext]) -> None:
    quiz = QuizService(db).get_quiz(quiz_id)
    if not quiz:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Quiz with ID {quiz_id} not found.")
    QuizService.assert_quiz_access(quiz, ctx)


@router.post(
    "/api/quizzes/{quiz_id}/questions",
    response_model=QuestionResponse,
    status_code=status.HTTP_201_CREATED,
)
def add_question(
    quiz_id: int,
    q_in: QuestionCreate,
    db: Session = Depends(get_db),
    ctx: Optional[TenantContext] = Depends(get_tenant_context_optional),
):
    """Add a question to a quiz with input validation, tenant RBAC, and duplicate prevention."""
    _authorize_quiz_id(db, quiz_id, ctx)
    service = QuestionService(db)
    try:
        return service.add_question(
            quiz_id=quiz_id,
            question_text=q_in.question_text,
            question_type=q_in.question_type,
            options=q_in.options,
            correct_answer=q_in.correct_answer,
            accepted_answers=q_in.accepted_answers,
            points=q_in.points,
            order_index=q_in.order_index,
            topic=q_in.topic,
        )
    except KeyError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))


@router.get("/api/quizzes/{quiz_id}/questions", response_model=List[QuestionResponse])
def list_questions(
    quiz_id: int,
    db: Session = Depends(get_db),
    ctx: Optional[TenantContext] = Depends(get_tenant_context_optional),
):
    """List all questions for a given quiz after tenant access verification."""
    _authorize_quiz_id(db, quiz_id, ctx)
    service = QuestionService(db)
    try:
        return service.list_questions(quiz_id)
    except KeyError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))


@router.get("/api/questions/{question_id}", response_model=QuestionResponse)
def get_question(
    question_id: int,
    db: Session = Depends(get_db),
    ctx: Optional[TenantContext] = Depends(get_tenant_context_optional),
):
    """Retrieve details of a single question after parent quiz tenant verification."""
    service = QuestionService(db)
    question = service.get_question(question_id)
    if not question:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Question with ID {question_id} not found.",
        )
    _authorize_quiz_id(db, question["quiz_id"], ctx)
    return question


@router.put("/api/questions/{question_id}", response_model=QuestionResponse)
def update_question(
    question_id: int,
    q_in: QuestionUpdate,
    db: Session = Depends(get_db),
    ctx: Optional[TenantContext] = Depends(get_tenant_context_optional),
):
    """Update a question after parent quiz tenant verification."""
    service = QuestionService(db)
    existing = service.get_question(question_id)
    if not existing:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Question with ID {question_id} not found.",
        )
    _authorize_quiz_id(db, existing["quiz_id"], ctx)

    try:
        updated = service.update_question(
            question_id=question_id,
            question_text=q_in.question_text,
            options=q_in.options,
            correct_answer=q_in.correct_answer,
            accepted_answers=q_in.accepted_answers,
            points=q_in.points,
            order_index=q_in.order_index,
            topic=q_in.topic,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))
    return updated


@router.delete("/api/questions/{question_id}", status_code=status.HTTP_200_OK)
def delete_question(
    question_id: int,
    db: Session = Depends(get_db),
    ctx: Optional[TenantContext] = Depends(get_tenant_context_optional),
):
    """Delete a question after parent quiz tenant verification."""
    service = QuestionService(db)
    existing = service.get_question(question_id)
    if not existing:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Question with ID {question_id} not found.",
        )
    _authorize_quiz_id(db, existing["quiz_id"], ctx)
    service.delete_question(question_id)
    return {"message": f"Question {question_id} deleted successfully."}
