"""
Web page routes for Teacher & Institutional Operations (Landing, Dashboard, Quiz CRUD, Question CRUD, Session Admin).
"""

from __future__ import annotations

import json
from pathlib import Path
import re
from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Depends, Form, HTTPException, Request, status
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from pydantic import ValidationError
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.middleware.auth import (
    EDUCATOR_ROLES,
    TenantContext,
    assert_active_role,
    assert_plan_entitled,
    get_tenant_context_optional,
)
from backend.models import DEFAULT_QUIZ_MODE, QuestionCreate, QuizCreate, UserProfileUpdate, normalize_quiz_mode
from backend.services.auth_service import AuthService
from backend.services.diagnostic_service import diagnostic_export_http_response
from backend.services.grading_service import normalize_answer_text
from backend.services.question_service import QuestionService
from backend.services.quiz_service import QuizService
from backend.services.quota_service import PlanQuotaService
from backend.services.session_service import SessionService

router = APIRouter(tags=["Teacher Web Pages"])

TEMPLATES_DIR = Path(__file__).resolve().parent.parent / "templates"
templates = Jinja2Templates(directory=str(TEMPLATES_DIR))

_EMPTY_STATS: Dict[str, int] = {
    "total_quizzes": 0,
    "total_sessions": 0,
    "active_sessions": 0,
    "total_participants": 0,
    "total_submissions": 0,
}


def _require_login(ctx: Optional[TenantContext]):
    if not ctx:
        return RedirectResponse(url="/auth/login", status_code=status.HTTP_303_SEE_OTHER)
    return None


def _require_educator(ctx: Optional[TenantContext]):
    guard = _require_login(ctx)
    if guard:
        return guard
    assert ctx is not None
    assert_active_role(ctx, EDUCATOR_ROLES)
    return None


def _authorize_quiz_or_404(db: Session, quiz_id: int, ctx: TenantContext) -> Dict[str, Any]:
    quiz = QuizService(db).get_quiz(quiz_id)
    if not quiz:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Quiz not found.")
    QuizService.assert_quiz_access(quiz, ctx)
    return quiz


def _build_quiz_library_context(
    db: Session,
    request: Request,
    ctx: TenantContext,
    *,
    quizzes: Optional[List[Dict[str, Any]]] = None,
    flash_message: Optional[str] = None,
    flash_type: Optional[str] = None,
) -> Dict[str, Any]:
    """Assemble consistent context including active sessions per quiz for Quiz Library views."""
    if quizzes is None:
        quizzes = QuizService(db).list_quizzes(
            creator_id=ctx.user.id,
            institution_id=ctx.institution_id,
            role=ctx.role,
        )
    sessions = SessionService(db).list_all_sessions(
        creator_id=ctx.user.id,
        institution_id=ctx.institution_id,
        role=ctx.role,
    )
    context: Dict[str, Any] = {
        "request": request,
        "current_user": ctx.user,
        "tenant_ctx": ctx,
        "quizzes": quizzes,
        "active_sessions_by_quiz": SessionService.group_active_sessions_by_quiz(sessions),
    }
    if flash_message is not None:
        context["flash_message"] = flash_message
        context["flash_type"] = flash_type or "danger"
    return context


@router.get("/", response_class=HTMLResponse)
def index_page(
    request: Request,
    ctx: Optional[TenantContext] = Depends(get_tenant_context_optional),
):
    """Application landing page."""
    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={
            "request": request,
            "current_user": ctx.user if ctx else None,
            "tenant_ctx": ctx,
        },
    )


@router.get("/dashboard", response_class=HTMLResponse)
def dashboard_page(
    request: Request,
    ctx: Optional[TenantContext] = Depends(get_tenant_context_optional),
    db: Session = Depends(get_db),
):
    """Workspace administrative dashboard."""
    guard = _require_login(ctx)
    if guard:
        return guard
    assert ctx is not None

    quiz_service = QuizService(db)
    session_service = SessionService(db)

    is_new_user = (getattr(ctx.user, "login_count", 0) == 0) or (
        request.query_params.get("registered") == "true"
    )

    if ctx.is_active_member and ctx.role in EDUCATOR_ROLES:
        quizzes = quiz_service.list_quizzes(
            creator_id=ctx.user.id,
            institution_id=ctx.institution_id,
            role=ctx.role,
        )
        sessions = session_service.list_all_sessions(
            creator_id=ctx.user.id,
            institution_id=ctx.institution_id,
            role=ctx.role,
        )
        stats = session_service.get_instructor_stats(
            ctx.user.id,
            institution_id=ctx.institution_id,
            role=ctx.role,
        )
        active_sessions_by_quiz = SessionService.group_active_sessions_by_quiz(sessions)
    else:
        quizzes = []
        sessions = []
        stats = dict(_EMPTY_STATS)
        active_sessions_by_quiz = {}

    return templates.TemplateResponse(
        request=request,
        name="dashboard.html",
        context={
            "request": request,
            "current_user": ctx.user,
            "tenant_ctx": ctx,
            "is_new_user": is_new_user,
            "stats": stats,
            "sessions": sessions,
            "quizzes": quizzes,
            "active_sessions_by_quiz": active_sessions_by_quiz,
        },
    )


@router.get("/quizzes", response_class=HTMLResponse)
def quizzes_page(
    request: Request,
    ctx: Optional[TenantContext] = Depends(get_tenant_context_optional),
    db: Session = Depends(get_db),
):
    """Quiz library overview scoped to the active institution workspace."""
    guard = _require_educator(ctx)
    if guard:
        return guard
    assert ctx is not None

    return templates.TemplateResponse(
        request=request,
        name="quizzes/list.html",
        context=_build_quiz_library_context(db, request, ctx),
    )


@router.post("/quizzes", response_class=HTMLResponse)
def create_quiz_form(
    request: Request,
    title: str = Form(...),
    description: Optional[str] = Form(None),
    mode: str = Form(DEFAULT_QUIZ_MODE),
    ctx: Optional[TenantContext] = Depends(get_tenant_context_optional),
    db: Session = Depends(get_db),
):
    """Create a new quiz scoped to the active institution with duplicate prevention."""
    guard = _require_educator(ctx)
    if guard:
        return guard
    assert ctx is not None

    quiz_service = QuizService(db)
    try:
        quiz_in = QuizCreate(
            title=title,
            description=description,
            mode=mode,  # type: ignore[arg-type]
            creator_id=ctx.user.id,
            institution_id=ctx.institution_id,
        )
        if normalize_quiz_mode(quiz_in.mode) == "cbt":
            assert_plan_entitled(ctx, "cbt")
        if ctx.institution_id is not None:
            PlanQuotaService(db).assert_can_create_quiz(ctx.institution_id)
        quiz_service.create_quiz(
            title=quiz_in.title,
            description=quiz_in.description,
            mode=quiz_in.mode,
            creator_id=ctx.user.id,
            institution_id=ctx.institution_id,
        )
        return RedirectResponse(url="/quizzes", status_code=status.HTTP_303_SEE_OTHER)
    except (HTTPException, ValueError, ValidationError) as e:
        if isinstance(e, ValidationError):
            err_msg = "; ".join(err.get("msg", str(err)) for err in e.errors())
        else:
            err_msg = e.detail if isinstance(e, HTTPException) else str(e)
        err_status = e.status_code if isinstance(e, HTTPException) else status.HTTP_400_BAD_REQUEST
        return templates.TemplateResponse(
            request=request,
            name="quizzes/list.html",
            context=_build_quiz_library_context(
                db,
                request,
                ctx,
                flash_message=err_msg,
                flash_type="danger",
            ),
            status_code=err_status,
        )


@router.post("/quizzes/{quiz_id}/delete")
def delete_quiz_form(
    quiz_id: int,
    ctx: Optional[TenantContext] = Depends(get_tenant_context_optional),
    db: Session = Depends(get_db),
):
    """Delete a quiz via confirmed POST action after tenant/role verification."""
    guard = _require_educator(ctx)
    if guard:
        return guard
    assert ctx is not None

    quiz_service = QuizService(db)
    _authorize_quiz_or_404(db, quiz_id, ctx)
    quiz_service.delete_quiz(quiz_id)
    return RedirectResponse(url="/quizzes", status_code=status.HTTP_303_SEE_OTHER)


def _build_questions_page_context(
    request: Request,
    ctx: TenantContext,
    quiz: dict,
    questions: list,
    *,
    flash_message: Optional[str] = None,
    flash_type: Optional[str] = None,
) -> dict:
    """Build template context for the quiz question manager page."""
    existing_topics = sorted({q["topic"] for q in questions if q.get("topic")})
    context = {
        "request": request,
        "current_user": ctx.user,
        "tenant_ctx": ctx,
        "quiz": quiz,
        "questions": questions,
        "total_points": sum(q["points"] for q in questions),
        "existing_topics": existing_topics,
    }
    if flash_message:
        context["flash_message"] = flash_message
        context["flash_type"] = flash_type or "info"
    return context


@router.get("/quizzes/{quiz_id}/questions", response_class=HTMLResponse)
def questions_page(
    quiz_id: int,
    request: Request,
    ctx: Optional[TenantContext] = Depends(get_tenant_context_optional),
    db: Session = Depends(get_db),
):
    """Manage questions within a specific quiz."""
    guard = _require_educator(ctx)
    if guard:
        return guard
    assert ctx is not None

    quiz = _authorize_quiz_or_404(db, quiz_id, ctx)
    questions = QuestionService(db).list_questions(quiz_id)

    return templates.TemplateResponse(
        request=request,
        name="quizzes/questions.html",
        context=_build_questions_page_context(request, ctx, quiz, questions),
    )


def _parse_short_answer_aliases(
    raw_aliases: Optional[str], draft_aliases: Optional[str]
) -> Optional[List[str]]:
    """Parse short_answer alternate answers from JSON chip payload or comma/pipe draft text."""
    items: List[str] = []
    if raw_aliases:
        stripped = raw_aliases.strip()
        if stripped.startswith("["):
            try:
                parsed = json.loads(stripped)
                if isinstance(parsed, list):
                    items.extend(str(item) for item in parsed)
            except Exception:
                pass
        elif stripped:
            items.extend(re.split(r"[|,]+", stripped))

    if draft_aliases and draft_aliases.strip():
        items.extend(re.split(r"[|,]+", draft_aliases.strip()))

    cleaned = [normalize_answer_text(item) for item in items if normalize_answer_text(item)]
    return cleaned or None


@router.post("/quizzes/{quiz_id}/questions", response_class=HTMLResponse)
def add_question_form(
    quiz_id: int,
    request: Request,
    question_text: str = Form(...),
    question_type: str = Form(...),
    topic: Optional[str] = Form(None),
    points: int = Form(1),
    mcq_correct_idx: Optional[int] = Form(None),
    mcq_option_1: Optional[str] = Form(None),
    mcq_option_2: Optional[str] = Form(None),
    mcq_option_3: Optional[str] = Form(None),
    mcq_option_4: Optional[str] = Form(None),
    tf_answer: Optional[str] = Form(None),
    short_answer_text: Optional[str] = Form(None),
    short_answer_aliases: Optional[str] = Form(None),
    short_answer_alias_draft: Optional[str] = Form(None),
    ctx: Optional[TenantContext] = Depends(get_tenant_context_optional),
    db: Session = Depends(get_db),
):
    """Process add question form with dynamic type handling and duplicate prevention."""
    guard = _require_educator(ctx)
    if guard:
        return guard
    assert ctx is not None

    quiz = _authorize_quiz_or_404(db, quiz_id, ctx)
    question_service = QuestionService(db)

    options = None
    correct_answer = ""
    accepted_answers = None

    if question_type == "mcq":
        raw_options = [mcq_option_1, mcq_option_2, mcq_option_3, mcq_option_4]
        options = [opt.strip() for opt in raw_options if opt and opt.strip()]
        if mcq_correct_idx and 1 <= mcq_correct_idx <= len(options):
            correct_answer = options[mcq_correct_idx - 1]
        elif options:
            correct_answer = options[0]
    elif question_type == "true_false":
        options = ["True", "False"]
        correct_answer = tf_answer.strip() if tf_answer else "True"
    else:
        options = None
        correct_answer = short_answer_text.strip() if short_answer_text else ""
        accepted_answers = _parse_short_answer_aliases(short_answer_aliases, short_answer_alias_draft)

    try:
        q_create = QuestionCreate(
            question_text=question_text,
            question_type=question_type,  # type: ignore[arg-type]
            topic=topic,
            options=options,
            correct_answer=correct_answer,
            accepted_answers=accepted_answers,
            points=points,
        )
        question_service.add_question(
            quiz_id=quiz_id,
            question_text=q_create.question_text,
            question_type=q_create.question_type,
            topic=q_create.topic,
            options=q_create.options,
            correct_answer=q_create.correct_answer,
            accepted_answers=q_create.accepted_answers,
            points=q_create.points,
        )
        return RedirectResponse(
            url=f"/quizzes/{quiz_id}/questions",
            status_code=status.HTTP_303_SEE_OTHER,
        )
    except (HTTPException, ValueError, ValidationError) as e:
        if isinstance(e, ValidationError):
            err_msg = "; ".join(err.get("msg", str(err)) for err in e.errors())
        else:
            err_msg = e.detail if isinstance(e, HTTPException) else str(e)
        questions = question_service.list_questions(quiz_id)
        return templates.TemplateResponse(
            request=request,
            name="quizzes/questions.html",
            context=_build_questions_page_context(
                request,
                ctx,
                quiz,
                questions,
                flash_message=err_msg,
                flash_type="danger",
            ),
            status_code=status.HTTP_400_BAD_REQUEST,
        )


@router.post("/quizzes/{quiz_id}/questions/{question_id}/delete")
def delete_question_form(
    quiz_id: int,
    question_id: int,
    ctx: Optional[TenantContext] = Depends(get_tenant_context_optional),
    db: Session = Depends(get_db),
):
    """Delete a question from a quiz after verifying tenant & ownership."""
    guard = _require_educator(ctx)
    if guard:
        return guard
    assert ctx is not None

    _authorize_quiz_or_404(db, quiz_id, ctx)
    question_service = QuestionService(db)
    existing = question_service.get_question(question_id)
    if not existing or existing["quiz_id"] != quiz_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Question not found.")
    question_service.delete_question(question_id)
    return RedirectResponse(
        url=f"/quizzes/{quiz_id}/questions",
        status_code=status.HTTP_303_SEE_OTHER,
    )


@router.post("/quizzes/{quiz_id}/sessions")
def launch_session_action(
    quiz_id: int,
    request: Request,
    ctx: Optional[TenantContext] = Depends(get_tenant_context_optional),
    db: Session = Depends(get_db),
):
    """Launch a live session for a quiz within the active workspace."""
    guard = _require_educator(ctx)
    if guard:
        return guard
    assert ctx is not None

    _authorize_quiz_or_404(db, quiz_id, ctx)
    session_service = SessionService(db)
    try:
        session = session_service.create_session(quiz_id)
    except HTTPException as exc:
        return templates.TemplateResponse(
            request=request,
            name="quizzes/list.html",
            context=_build_quiz_library_context(
                db,
                request,
                ctx,
                flash_message=exc.detail,
                flash_type="danger",
            ),
            status_code=exc.status_code,
        )

    return RedirectResponse(
        url=f"/sessions/{session.id}/results",
        status_code=status.HTTP_303_SEE_OTHER,
    )


@router.post("/sessions/{session_id}/end")
def end_session_action(
    session_id: int,
    ctx: Optional[TenantContext] = Depends(get_tenant_context_optional),
    db: Session = Depends(get_db),
):
    """End a live session after verifying tenant & ownership."""
    guard = _require_educator(ctx)
    if guard:
        return guard
    assert ctx is not None

    session_service = SessionService(db)
    existing = session_service.get_session(session_id)
    _authorize_quiz_or_404(db, existing.quiz_id, ctx)
    session_service.end_session(session_id)
    return RedirectResponse(
        url=f"/sessions/{session_id}/results",
        status_code=status.HTTP_303_SEE_OTHER,
    )


@router.get("/sessions/{session_id}/results", response_class=HTMLResponse)
def session_results_page(
    session_id: int,
    request: Request,
    ctx: Optional[TenantContext] = Depends(get_tenant_context_optional),
    db: Session = Depends(get_db),
):
    """View session analytics, leaderboard, and question stats."""
    guard = _require_educator(ctx)
    if guard:
        return guard
    assert ctx is not None

    session_service = SessionService(db)
    existing = session_service.get_session(session_id)
    _authorize_quiz_or_404(db, existing.quiz_id, ctx)
    results = session_service.get_session_results(session_id)
    diagnostics = session_service.get_session_diagnostics(session_id)
    return templates.TemplateResponse(
        request=request,
        name="sessions/results.html",
        context={
            "request": request,
            "current_user": ctx.user,
            "tenant_ctx": ctx,
            "results": results,
            "diagnostics": diagnostics,
            "diagnostics_url": f"/sessions/{session_id}/diagnostics",
            "diagnostics_export_url": f"/sessions/{session_id}/diagnostics/export",
        },
    )


@router.get("/sessions/{session_id}/diagnostics", response_class=HTMLResponse)
def session_diagnostics_page(
    session_id: int,
    request: Request,
    ctx: Optional[TenantContext] = Depends(get_tenant_context_optional),
    db: Session = Depends(get_db),
):
    """View Student, Topic, and Question-Type Assessment Diagnostic Report for a session."""
    guard = _require_educator(ctx)
    if guard:
        return guard
    assert ctx is not None

    session_service = SessionService(db)
    existing = session_service.get_session(session_id)
    _authorize_quiz_or_404(db, existing.quiz_id, ctx)
    diagnostics = session_service.get_session_diagnostics(session_id)
    return templates.TemplateResponse(
        request=request,
        name="sessions/diagnostics.html",
        context={
            "request": request,
            "current_user": ctx.user,
            "tenant_ctx": ctx,
            "diagnostics": diagnostics,
            "back_url": f"/sessions/{session_id}/results",
            "back_label": "← Back to Session Analytics",
            "export_base_url": f"/sessions/{session_id}/diagnostics/export",
            "api_diagnostics_url": f"/api/sessions/{session_id}/diagnostics",
        },
    )


@router.get("/sessions/{session_id}/diagnostics/export")
def session_diagnostics_export(
    session_id: int,
    fmt: str = "csv",
    ctx: Optional[TenantContext] = Depends(get_tenant_context_optional),
    db: Session = Depends(get_db),
):
    """Download Classroom/Learning Assessment Diagnostic Report as CSV or PDF."""
    guard = _require_educator(ctx)
    if guard:
        return guard
    assert ctx is not None

    session_service = SessionService(db)
    existing = session_service.get_session(session_id)
    _authorize_quiz_or_404(db, existing.quiz_id, ctx)
    diagnostics = session_service.get_session_diagnostics(session_id)
    return diagnostic_export_http_response(diagnostics, fmt)


@router.get("/profile", response_class=HTMLResponse)
def profile_page(
    request: Request,
    ctx: Optional[TenantContext] = Depends(get_tenant_context_optional),
    db: Session = Depends(get_db),
):
    """User profile overview and account settings."""
    guard = _require_login(ctx)
    if guard:
        return guard
    assert ctx is not None

    stats = (
        SessionService(db).get_instructor_stats(
            ctx.user.id, institution_id=ctx.institution_id, role=ctx.role
        )
        if ctx.is_active_member and ctx.role in EDUCATOR_ROLES
        else dict(_EMPTY_STATS)
    )
    return templates.TemplateResponse(
        request=request,
        name="profile.html",
        context={
            "request": request,
            "current_user": ctx.user,
            "tenant_ctx": ctx,
            "stats": stats,
        },
    )


@router.post("/profile", response_class=HTMLResponse)
def update_profile_form(
    request: Request,
    name: str = Form(...),
    ctx: Optional[TenantContext] = Depends(get_tenant_context_optional),
    db: Session = Depends(get_db),
):
    """Update display name with validation."""
    guard = _require_login(ctx)
    if guard:
        return guard
    assert ctx is not None

    auth_service = AuthService(db)
    session_service = SessionService(db)
    stats = (
        session_service.get_instructor_stats(
            ctx.user.id, institution_id=ctx.institution_id, role=ctx.role
        )
        if ctx.is_active_member and ctx.role in EDUCATOR_ROLES
        else dict(_EMPTY_STATS)
    )
    try:
        profile_in = UserProfileUpdate(name=name)
        updated_user = auth_service.update_profile(ctx.user.id, profile_in)
        return templates.TemplateResponse(
            request=request,
            name="profile.html",
            context={
                "request": request,
                "current_user": updated_user,
                "tenant_ctx": ctx,
                "stats": stats,
                "flash_message": "Profile display name updated successfully.",
                "flash_type": "success",
            },
        )
    except (HTTPException, ValueError, ValidationError) as e:
        err_msg = (
            "; ".join(err.get("msg", str(err)) for err in e.errors())
            if isinstance(e, ValidationError)
            else (e.detail if isinstance(e, HTTPException) else str(e))
        )
        return templates.TemplateResponse(
            request=request,
            name="profile.html",
            context={
                "request": request,
                "current_user": ctx.user,
                "tenant_ctx": ctx,
                "stats": stats,
                "flash_message": err_msg,
                "flash_type": "danger",
            },
            status_code=status.HTTP_400_BAD_REQUEST,
        )


@router.post("/profile/change-password", response_class=HTMLResponse)
def change_password_form(
    request: Request,
    current_password: str = Form(...),
    new_password: str = Form(...),
    confirm_password: str = Form(...),
    ctx: Optional[TenantContext] = Depends(get_tenant_context_optional),
    db: Session = Depends(get_db),
):
    """Change user account password."""
    guard = _require_login(ctx)
    if guard:
        return guard
    assert ctx is not None

    auth_service = AuthService(db)
    session_service = SessionService(db)
    stats = (
        session_service.get_instructor_stats(
            ctx.user.id, institution_id=ctx.institution_id, role=ctx.role
        )
        if ctx.is_active_member and ctx.role in EDUCATOR_ROLES
        else dict(_EMPTY_STATS)
    )

    if new_password != confirm_password:
        return templates.TemplateResponse(
            request=request,
            name="profile.html",
            context={
                "request": request,
                "current_user": ctx.user,
                "tenant_ctx": ctx,
                "stats": stats,
                "flash_message": "New password and confirmation do not match.",
                "flash_type": "danger",
            },
            status_code=status.HTTP_400_BAD_REQUEST,
        )

    try:
        auth_service.change_password(ctx.user.id, current_password, new_password)
        return templates.TemplateResponse(
            request=request,
            name="profile.html",
            context={
                "request": request,
                "current_user": ctx.user,
                "tenant_ctx": ctx,
                "stats": stats,
                "flash_message": "Password updated successfully.",
                "flash_type": "success",
            },
        )
    except (HTTPException, ValueError, ValidationError) as e:
        err_msg = e.detail if isinstance(e, HTTPException) else str(e)
        return templates.TemplateResponse(
            request=request,
            name="profile.html",
            context={
                "request": request,
                "current_user": ctx.user,
                "tenant_ctx": ctx,
                "stats": stats,
                "flash_message": err_msg,
                "flash_type": "danger",
            },
            status_code=status.HTTP_400_BAD_REQUEST,
        )
