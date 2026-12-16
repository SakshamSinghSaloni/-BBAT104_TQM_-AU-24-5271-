"""
Web page routes for Educator/Institution Authentication (Login, Solo/Org Register, Invites, Workspace Switch).
"""

from __future__ import annotations

from pathlib import Path
from typing import Optional
from fastapi import APIRouter, Depends, Form, HTTPException, Query, Request, status
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from pydantic import ValidationError
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.middleware.auth import (
    TenantContext,
    clear_session_cookie,
    get_tenant_context_optional,
    set_session_cookie,
)
from backend.models import (
    AcceptInviteRequest,
    InstitutionRegisterRequest,
    JoinByCodeRequest,
    UserCreate,
)
from backend.services.auth_service import AuthService
from backend.services.institution_service import InstitutionService

router = APIRouter(prefix="/auth", tags=["Web Auth"])

TEMPLATES_DIR = Path(__file__).resolve().parent.parent / "templates"
templates = Jinja2Templates(directory=str(TEMPLATES_DIR))


def _format_error(exc: Exception) -> str:
    if isinstance(exc, ValidationError):
        return "; ".join(err.get("msg", str(err)) for err in exc.errors())
    if isinstance(exc, HTTPException):
        return str(exc.detail)
    return str(exc)


@router.get("/login", response_class=HTMLResponse)
def get_login(request: Request, ctx: Optional[TenantContext] = Depends(get_tenant_context_optional)):
    """Render the login form."""
    if ctx:
        return RedirectResponse(url="/dashboard", status_code=status.HTTP_303_SEE_OTHER)
    return templates.TemplateResponse(
        request=request,
        name="auth/login.html",
        context={"request": request, "current_user": None, "tenant_ctx": None},
    )


@router.post("/login", response_class=HTMLResponse)
def post_login(
    request: Request,
    email: str = Form(...),
    password: str = Form(...),
    db: Session = Depends(get_db),
):
    """Authenticate credentials from login form and bind active institution into cookie."""
    auth_service = AuthService(db)
    user = auth_service.authenticate_user(email, password)
    if not user:
        return templates.TemplateResponse(
            request=request,
            name="auth/login.html",
            context={
                "request": request,
                "current_user": None,
                "tenant_ctx": None,
                "flash_message": "Invalid email or password. Please verify your credentials.",
                "flash_type": "danger",
            },
            status_code=status.HTTP_401_UNAUTHORIZED,
        )

    mem = InstitutionService(db).resolve_active_membership(user)
    target_url = "/super-admin" if (getattr(user, "platform_role", "user") == "super_admin" and not mem) else "/dashboard"
    response = RedirectResponse(url=target_url, status_code=status.HTTP_303_SEE_OTHER)
    set_session_cookie(response, user.id, institution_id=mem.institution_id if mem else None)
    return response


@router.get("/register", response_class=HTMLResponse)
def get_register(
    request: Request,
    tab: str = Query("solo"),
    ctx: Optional[TenantContext] = Depends(get_tenant_context_optional),
):
    """Render the unified Solo Educator / Institution / Join-By-Code onboarding view."""
    if ctx and tab not in ("join",):
        if ctx.institution is None:
            return RedirectResponse(url="/auth/register?tab=join", status_code=status.HTTP_303_SEE_OTHER)
        return RedirectResponse(url="/dashboard", status_code=status.HTTP_303_SEE_OTHER)
    active_tab = tab if tab in ("solo", "institution", "join") else "solo"
    return templates.TemplateResponse(
        request=request,
        name="auth/register.html",
        context={
            "request": request,
            "current_user": ctx.user if ctx else None,
            "tenant_ctx": ctx,
            "active_tab": active_tab,
            "form_values": {},
        },
    )


@router.post("/register", response_class=HTMLResponse)
def post_register(
    request: Request,
    name: str = Form(...),
    email: str = Form(...),
    password: str = Form(...),
    db: Session = Depends(get_db),
):
    """Register a Solo Educator account (1-seat tenant) with duplicate email prevention."""
    auth_service = AuthService(db)
    try:
        user_create = UserCreate(name=name, email=email, password=password)
        user = auth_service.register_user(user_create)
    except (HTTPException, ValueError, ValidationError) as e:
        return templates.TemplateResponse(
            request=request,
            name="auth/register.html",
            context={
                "request": request,
                "current_user": None,
                "tenant_ctx": None,
                "active_tab": "solo",
                "form_values": {"name": name, "email": email},
                "flash_message": _format_error(e),
                "flash_type": "danger",
            },
            status_code=status.HTTP_400_BAD_REQUEST,
        )

    mem = InstitutionService(db).resolve_active_membership(user)
    response = RedirectResponse(url="/dashboard?registered=true", status_code=status.HTTP_303_SEE_OTHER)
    set_session_cookie(response, user.id, institution_id=mem.institution_id if mem else None)
    return response


@router.post("/register-institution", response_class=HTMLResponse)
def post_register_institution(
    request: Request,
    institution_name: str = Form(...),
    inst_type: str = Form("school"),
    official_domain: Optional[str] = Form(None),
    admin_name: str = Form(...),
    admin_email: str = Form(...),
    password: str = Form(...),
    db: Session = Depends(get_db),
):
    """Register a new Institution atomically with its founding Institution Admin."""
    inst_service = InstitutionService(db)
    try:
        req = InstitutionRegisterRequest(
            institution_name=institution_name,
            inst_type=inst_type,  # type: ignore[arg-type]
            official_domain=official_domain,
            admin_name=admin_name,
            admin_email=admin_email,
            password=password,
        )
        inst, user, _mem = inst_service.register_institution(req)
    except (HTTPException, ValueError, ValidationError) as e:
        return templates.TemplateResponse(
            request=request,
            name="auth/register.html",
            context={
                "request": request,
                "current_user": None,
                "tenant_ctx": None,
                "active_tab": "institution",
                "form_values": {
                    "institution_name": institution_name,
                    "inst_type": inst_type,
                    "official_domain": official_domain or "",
                    "admin_name": admin_name,
                    "admin_email": admin_email,
                },
                "flash_message": _format_error(e),
                "flash_type": "danger",
            },
            status_code=status.HTTP_400_BAD_REQUEST,
        )

    response = RedirectResponse(url="/dashboard?registered=true", status_code=status.HTTP_303_SEE_OTHER)
    set_session_cookie(response, user.id, institution_id=inst.id)
    return response


@router.post("/join-institution", response_class=HTMLResponse)
def post_join_institution(
    request: Request,
    join_code: str = Form(...),
    name: Optional[str] = Form(None),
    email: Optional[str] = Form(None),
    password: Optional[str] = Form(None),
    ctx: Optional[TenantContext] = Depends(get_tenant_context_optional),
    db: Session = Depends(get_db),
):
    """Join an existing institution via Join Code (creates pending membership request)."""
    inst_service = InstitutionService(db)
    try:
        req = JoinByCodeRequest(join_code=join_code, name=name, email=email, password=password)
        user, inst, _mem = inst_service.join_by_code(req, current_user=ctx.user if ctx else None)
    except (HTTPException, ValueError, ValidationError) as e:
        return templates.TemplateResponse(
            request=request,
            name="auth/register.html",
            context={
                "request": request,
                "current_user": ctx.user if ctx else None,
                "tenant_ctx": ctx,
                "active_tab": "join",
                "form_values": {"join_code": join_code, "name": name or "", "email": email or ""},
                "flash_message": _format_error(e),
                "flash_type": "danger",
            },
            status_code=status.HTTP_400_BAD_REQUEST,
        )

    target_inst_id = ctx.institution_id if (ctx and ctx.is_active_member and ctx.institution_id) else inst.id
    response = RedirectResponse(url="/dashboard", status_code=status.HTTP_303_SEE_OTHER)
    set_session_cookie(response, user.id, institution_id=target_inst_id)
    return response


@router.get("/accept-invite", response_class=HTMLResponse)
def get_accept_invite(
    request: Request,
    token: str = Query(...),
    ctx: Optional[TenantContext] = Depends(get_tenant_context_optional),
    db: Session = Depends(get_db),
):
    """Render invite acceptance screen for a given token."""
    inst_service = InstitutionService(db)
    try:
        invite, inst = inst_service.validate_invite_token(token)
        existing_user = inst_service.user_repo.get_by_email(invite.email)
        return templates.TemplateResponse(
            request=request,
            name="auth/accept_invite.html",
            context={
                "request": request,
                "current_user": ctx.user if ctx else None,
                "tenant_ctx": ctx,
                "token": token,
                "invite": invite,
                "institution": inst,
                "existing_account": existing_user is not None,
            },
        )
    except HTTPException as exc:
        return templates.TemplateResponse(
            request=request,
            name="auth/accept_invite.html",
            context={
                "request": request,
                "current_user": ctx.user if ctx else None,
                "tenant_ctx": ctx,
                "token": token,
                "invite": None,
                "institution": None,
                "flash_message": exc.detail,
                "flash_type": "danger",
            },
            status_code=exc.status_code,
        )


@router.post("/accept-invite", response_class=HTMLResponse)
def post_accept_invite(
    request: Request,
    token: str = Form(...),
    name: Optional[str] = Form(None),
    password: Optional[str] = Form(None),
    ctx: Optional[TenantContext] = Depends(get_tenant_context_optional),
    db: Session = Depends(get_db),
):
    """Accept an invitation token and redirect to workspace dashboard."""
    inst_service = InstitutionService(db)
    try:
        req = AcceptInviteRequest(token=token, name=name, password=password)
        user, inst, _mem = inst_service.accept_invite(req, current_user=ctx.user if ctx else None)
    except (HTTPException, ValueError, ValidationError) as exc:
        invite = None
        inst = None
        existing_user = None
        try:
            invite, inst = inst_service.validate_invite_token(token)
            existing_user = inst_service.user_repo.get_by_email(invite.email)
        except HTTPException:
            pass
        return templates.TemplateResponse(
            request=request,
            name="auth/accept_invite.html",
            context={
                "request": request,
                "current_user": ctx.user if ctx else None,
                "tenant_ctx": ctx,
                "token": token,
                "invite": invite,
                "institution": inst,
                "existing_account": existing_user is not None,
                "flash_message": _format_error(exc),
                "flash_type": "danger",
            },
            status_code=status.HTTP_400_BAD_REQUEST,
        )

    response = RedirectResponse(url="/dashboard", status_code=status.HTTP_303_SEE_OTHER)
    set_session_cookie(response, user.id, institution_id=inst.id)
    return response


@router.post("/switch-workspace")
def post_switch_workspace(
    institution_id: int = Form(...),
    ctx: Optional[TenantContext] = Depends(get_tenant_context_optional),
    db: Session = Depends(get_db),
):
    """Switch active workspace cookie for multi-institution members."""
    if ctx is None:
        return RedirectResponse(url="/auth/login", status_code=status.HTTP_303_SEE_OTHER)

    mem = InstitutionService(db).repo.get_membership(ctx.user.id, institution_id)
    if not mem or mem.status != "active":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have an active membership in that institution.",
        )

    response = RedirectResponse(url="/dashboard", status_code=status.HTTP_303_SEE_OTHER)
    set_session_cookie(response, ctx.user.id, institution_id=mem.institution_id)
    return response


@router.post("/logout")
def post_logout():
    """Clear session cookie and redirect to login page."""
    response = RedirectResponse(url="/auth/login", status_code=status.HTTP_303_SEE_OTHER)
    clear_session_cookie(response)
    return response
