"""
Web page routes for Institution Administration (Members, Invites, Approval Queue, Join Code).
Restricted strictly to active Institution Admins.
"""

from __future__ import annotations

from pathlib import Path
from typing import Optional
from urllib.parse import urlencode

from fastapi import APIRouter, Depends, Form, HTTPException, Query, Request, status
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from pydantic import ValidationError
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.middleware.auth import (
    TenantContext,
    assert_active_role,
    get_tenant_context_optional,
)
from backend.models import InstitutionInviteCreate, MembershipReviewRequest, SelfUpgradePlanRequest
from backend.repositories.subscription_repo import SubscriptionRepository
from backend.services.institution_service import InstitutionService
from backend.services.quota_service import PlanQuotaService

router = APIRouter(prefix="/institution", tags=["Institution Web Pages"])

TEMPLATES_DIR = Path(__file__).resolve().parent.parent / "templates"
templates = Jinja2Templates(directory=str(TEMPLATES_DIR))


def _require_admin_ctx(ctx: Optional[TenantContext]):
    if ctx is None:
        return RedirectResponse(url="/auth/login", status_code=status.HTTP_303_SEE_OTHER)
    assert_active_role(ctx, frozenset({"institution_admin"}))
    return None


def _render_members_page(
    request: Request,
    db: Session,
    ctx: TenantContext,
    *,
    invited_link: Optional[str] = None,
    flash_message: Optional[str] = None,
    flash_type: str = "info",
    status_code: int = status.HTTP_200_OK,
):
    assert ctx.institution_id is not None
    data = InstitutionService(db).list_members_and_invites(ctx.institution_id)
    return templates.TemplateResponse(
        request=request,
        name="institution/members.html",
        context={
            "request": request,
            "current_user": ctx.user,
            "tenant_ctx": ctx,
            "institution": data["institution"],
            "memberships": data["memberships"],
            "invites": data["invites"],
            "pending_count": data["pending_count"],
            "invited_link": invited_link,
            "flash_message": flash_message,
            "flash_type": flash_type,
        },
        status_code=status_code,
    )


@router.get("/members", response_class=HTMLResponse)
def institution_members_page(
    request: Request,
    invited_link: Optional[str] = Query(None),
    invited_email: Optional[str] = Query(None),
    rotated: Optional[str] = Query(None),
    ctx: Optional[TenantContext] = Depends(get_tenant_context_optional),
    db: Session = Depends(get_db),
):
    """Render institution members, pending approvals, join code, and invite controls."""
    guard = _require_admin_ctx(ctx)
    if guard:
        return guard
    assert ctx is not None and ctx.institution_id is not None

    data = InstitutionService(db).list_members_and_invites(ctx.institution_id)
    flash_msg = None
    flash_type = "info"
    if invited_link and invited_email:
        flash_msg = f"Invite created for {invited_email}. Share link: {invited_link}"
        flash_type = "success"
    elif rotated == "true":
        flash_msg = f"Join code rotated cleanly to {data['institution'].join_code}."
        flash_type = "success"

    return templates.TemplateResponse(
        request=request,
        name="institution/members.html",
        context={
            "request": request,
            "current_user": ctx.user,
            "tenant_ctx": ctx,
            "institution": data["institution"],
            "memberships": data["memberships"],
            "invites": data["invites"],
            "pending_count": data["pending_count"],
            "invited_link": invited_link,
            "flash_message": flash_msg,
            "flash_type": flash_type,
        },
    )


@router.post("/invites", response_class=HTMLResponse)
def send_institution_invite_form(
    request: Request,
    email: str = Form(...),
    intended_role: str = Form("instructor"),
    ctx: Optional[TenantContext] = Depends(get_tenant_context_optional),
    db: Session = Depends(get_db),
):
    """Issue or rotate an email invitation from the Institution Members UI."""
    guard = _require_admin_ctx(ctx)
    if guard:
        return guard
    assert ctx is not None and ctx.institution_id is not None

    inst_service = InstitutionService(db)
    try:
        payload = InstitutionInviteCreate(email=email, intended_role=intended_role)  # type: ignore[arg-type]
        res = inst_service.create_invite(
            institution_id=ctx.institution_id,
            email=payload.email,
            intended_role=payload.intended_role,
            invited_by=ctx.user,
        )
        invite_path = f"/auth/accept-invite?token={res['raw_token']}"
        qs = urlencode({"invited_link": invite_path, "invited_email": res["invite"].email})
        return RedirectResponse(url=f"/institution/members?{qs}", status_code=status.HTTP_303_SEE_OTHER)
    except (HTTPException, ValueError, ValidationError) as exc:
        err_msg = (
            "; ".join(err.get("msg", str(err)) for err in exc.errors())
            if isinstance(exc, ValidationError)
            else (exc.detail if isinstance(exc, HTTPException) else str(exc))
        )
        return _render_members_page(
            request,
            db,
            ctx,
            flash_message=err_msg,
            flash_type="danger",
            status_code=status.HTTP_400_BAD_REQUEST,
        )


@router.post("/members/{membership_id}/review")
def review_member_form(
    membership_id: int,
    role: Optional[str] = Form(None),
    member_status: Optional[str] = Form(None),
    ctx: Optional[TenantContext] = Depends(get_tenant_context_optional),
    db: Session = Depends(get_db),
):
    """Approve, reject, suspend, or change role of an institutional member."""
    guard = _require_admin_ctx(ctx)
    if guard:
        return guard
    assert ctx is not None and ctx.institution_id is not None

    payload = MembershipReviewRequest(
        role=role if role else None,  # type: ignore[arg-type]
        status=member_status if member_status else None,  # type: ignore[arg-type]
    )
    InstitutionService(db).review_membership(
        institution_id=ctx.institution_id,
        membership_id=membership_id,
        new_role=payload.role,
        new_status=payload.status,
    )
    return RedirectResponse(url="/institution/members", status_code=status.HTTP_303_SEE_OTHER)


@router.post("/members/{membership_id}/remove")
def remove_member_form(
    membership_id: int,
    request: Request,
    ctx: Optional[TenantContext] = Depends(get_tenant_context_optional),
    db: Session = Depends(get_db),
):
    """Remove a suspended or rejected member record from the institution."""
    guard = _require_admin_ctx(ctx)
    if guard:
        return guard
    assert ctx is not None and ctx.institution_id is not None

    try:
        InstitutionService(db).remove_membership(
            institution_id=ctx.institution_id,
            membership_id=membership_id,
        )
    except HTTPException as exc:
        return _render_members_page(
            request,
            db,
            ctx,
            flash_message=exc.detail,
            flash_type="danger",
            status_code=exc.status_code,
        )
    return RedirectResponse(url="/institution/members", status_code=status.HTTP_303_SEE_OTHER)


@router.post("/join-code/rotate")
def rotate_join_code_form(
    ctx: Optional[TenantContext] = Depends(get_tenant_context_optional),
    db: Session = Depends(get_db),
):
    """Rotate the institution's staff join code."""
    guard = _require_admin_ctx(ctx)
    if guard:
        return guard
    assert ctx is not None and ctx.institution_id is not None

    InstitutionService(db).rotate_join_code(ctx.institution_id)
    return RedirectResponse(url="/institution/members?rotated=true", status_code=status.HTTP_303_SEE_OTHER)


@router.get("/billing", response_class=HTMLResponse)
def institution_billing_page(
    request: Request,
    upgraded: Optional[str] = Query(None),
    ctx: Optional[TenantContext] = Depends(get_tenant_context_optional),
    db: Session = Depends(get_db),
):
    """Render current subscription tier, quota meters, and upgrade catalog for Institution Admins."""
    guard = _require_admin_ctx(ctx)
    if guard:
        return guard
    assert ctx is not None and ctx.institution_id is not None

    quota_service = PlanQuotaService(db)
    overview = quota_service.get_subscription_overview(ctx.institution_id)
    plans = SubscriptionRepository(db).list_plans()

    flash_msg = None
    flash_type = "info"
    if upgraded == "true":
        flash_msg = f"Workspace plan updated to {overview.plan.name}."
        flash_type = "success"

    return templates.TemplateResponse(
        request=request,
        name="institution/billing.html",
        context={
            "request": request,
            "current_user": ctx.user,
            "tenant_ctx": ctx,
            "overview": overview,
            "plans": plans,
            "flash_message": flash_msg,
            "flash_type": flash_type,
        },
    )


@router.post("/billing/upgrade")
def upgrade_institution_plan_form(
    plan_code: str = Form(...),
    external_billing_ref: Optional[str] = Form(None),
    ctx: Optional[TenantContext] = Depends(get_tenant_context_optional),
    db: Session = Depends(get_db),
):
    """Handle subscription plan switch/upgrade from Billing UI."""
    guard = _require_admin_ctx(ctx)
    if guard:
        return guard
    assert ctx is not None and ctx.institution_id is not None

    payload = SelfUpgradePlanRequest(
        plan_code=plan_code,
        external_billing_ref=external_billing_ref.strip() if external_billing_ref else None,
    )
    PlanQuotaService(db).upgrade_institution_plan(
        institution_id=ctx.institution_id,
        plan_code=payload.plan_code,
        actor_user_id=ctx.user.id,
        external_billing_ref=payload.external_billing_ref,
        status_override="active",
        duration_days=30,
        action_name="subscription.self_upgraded",
    )
    return RedirectResponse(url="/institution/billing?upgraded=true", status_code=status.HTTP_303_SEE_OTHER)
