"""
FastAPI route handlers for Quiz CRUD operations with multi-tenant RBAC isolation.
"""

from __future__ import annotations

from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.middleware.auth import (
    EDUCATOR_ROLES,
    TenantContext,
    assert_active_role,
    assert_plan_entitled,
    get_tenant_context_optional,
)
from backend.models import QuizCreate, QuizResponse, QuizUpdate, normalize_quiz_mode
from backend.services.quiz_service import QuizService
from backend.services.quota_service import PlanQuotaService

router = APIRouter(prefix="/api/quizzes", tags=["Quizzes"])


@router.post("", response_model=QuizResponse, status_code=status.HTTP_201_CREATED)
def create_quiz(
    quiz_in: QuizCreate,
    db: Session = Depends(get_db),
    ctx: Optional[TenantContext] = Depends(get_tenant_context_optional),
):
    """Create a new quiz scoped to the authenticated user's active institution."""
    creator_id = quiz_in.creator_id
    institution_id = quiz_in.institution_id
    if ctx is not None:
        assert_active_role(ctx, EDUCATOR_ROLES)
        if normalize_quiz_mode(quiz_in.mode) == "cbt":
            assert_plan_entitled(ctx, "cbt")
        creator_id = ctx.user.id
        institution_id = ctx.institution_id

    if institution_id is not None:
        PlanQuotaService(db).assert_can_create_quiz(institution_id)

    service = QuizService(db)
    try:
        return service.create_quiz(
            title=quiz_in.title,
            description=quiz_in.description,
            mode=quiz_in.mode,
            creator_id=creator_id,
            institution_id=institution_id,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))


@router.get("", response_model=List[QuizResponse])
def list_quizzes(
    db: Session = Depends(get_db),
    ctx: Optional[TenantContext] = Depends(get_tenant_context_optional),
):
    """List quizzes scoped to the active tenant workspace (or unscoped when unauthenticated)."""
    service = QuizService(db)
    if ctx is not None:
        assert_active_role(ctx, EDUCATOR_ROLES)
        return service.list_quizzes(
            creator_id=ctx.user.id,
            institution_id=ctx.institution_id,
            role=ctx.role,
        )
    return service.list_quizzes(unscoped_only=True)


@router.get("/{quiz_id}", response_model=QuizResponse)
def get_quiz(
    quiz_id: int,
    db: Session = Depends(get_db),
    ctx: Optional[TenantContext] = Depends(get_tenant_context_optional),
):
    """Get a specific quiz by ID with tenant and role access enforcement."""
    service = QuizService(db)
    quiz = service.get_quiz(quiz_id)
    if not quiz:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Quiz with ID {quiz_id} not found.",
        )
    QuizService.assert_quiz_access(quiz, ctx)
    return quiz


@router.put("/{quiz_id}", response_model=QuizResponse)
def update_quiz(
    quiz_id: int,
    quiz_in: QuizUpdate,
    db: Session = Depends(get_db),
    ctx: Optional[TenantContext] = Depends(get_tenant_context_optional),
):
    """Update quiz metadata with tenant and role access enforcement."""
    service = QuizService(db)
    existing = service.get_quiz(quiz_id)
    if not existing:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Quiz with ID {quiz_id} not found.",
        )
    QuizService.assert_quiz_access(existing, ctx)
    if ctx is not None and quiz_in.mode is not None and normalize_quiz_mode(quiz_in.mode) == "cbt":
        assert_plan_entitled(ctx, "cbt")

    try:
        updated = service.update_quiz(
            quiz_id=quiz_id,
            title=quiz_in.title,
            description=quiz_in.description,
            mode=quiz_in.mode,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))
    return updated


@router.delete("/{quiz_id}", status_code=status.HTTP_200_OK)
def delete_quiz(
    quiz_id: int,
    db: Session = Depends(get_db),
    ctx: Optional[TenantContext] = Depends(get_tenant_context_optional),
):
    """Delete a quiz and cascade-delete all its questions after access checks."""
    service = QuizService(db)
    existing = service.get_quiz(quiz_id)
    if not existing:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Quiz with ID {quiz_id} not found.",
        )
    QuizService.assert_quiz_access(existing, ctx)

    service.delete_quiz(quiz_id)
    return {"message": f"Quiz {quiz_id} deleted successfully."}
