"""
Web page routes for Platform Super Software Admin Control Plane.
Strictly gated by User.platform_role == 'super_admin'.
"""

from __future__ import annotations

from pathlib import Path
from typing import Optional
from fastapi import APIRouter, Depends, Form, HTTPException, Query, Request, status
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.middleware.auth import TenantContext, get_tenant_context_optional
from backend.models import SuperAdminAllocatePlanRequest
from backend.repositories.subscription_repo import SubscriptionRepository
from backend.services.super_admin_service import SuperAdminService

router = APIRouter(prefix="/super-admin", tags=["Super Admin Web Pages"])

TEMPLATES_DIR = Path(__file__).resolve().parent.parent / "templates"
templates = Jinja2Templates(directory=str(TEMPLATES_DIR))


def _require_super_admin_web(ctx: Optional[TenantContext]):
    if ctx is None:
        return RedirectResponse(url="/auth/login", status_code=status.HTTP_303_SEE_OTHER)
    if getattr(ctx.user, "platform_role", "user") != "super_admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Platform Super Admin privileges required.",
        )
    return None


@router.get("", response_class=HTMLResponse)
def super_admin_console(
    request: Request,
    status_filter: Optional[str] = Query(None),
    updated: Optional[str] = Query(None),
    ctx: Optional[TenantContext] = Depends(get_tenant_context_optional),
    db: Session = Depends(get_db),
):
    """Render Super Admin governance console: KYB queue, tenant statuses, plan allocation, audit log."""
    guard = _require_super_admin_web(ctx)
    if guard:
        return guard
    assert ctx is not None

    sa_service = SuperAdminService(db)
    institutions = sa_service.list_institutions_overview(status_filter=status_filter)
    plans = SubscriptionRepository(db).list_plans()
    audit_logs = sa_service.list_audit_logs(limit=40)

    flash_msg = "Platform governance update saved." if updated == "true" else None
    return templates.TemplateResponse(
        request=request,
        name="super_admin/console.html",
        context={
            "request": request,
            "current_user": ctx.user,
            "tenant_ctx": ctx,
            "institutions": institutions,
            "plans": plans,
            "audit_logs": audit_logs,
            "status_filter": status_filter or "",
            "flash_message": flash_msg,
            "flash_type": "success" if flash_msg else "info",
        },
    )


@router.post("/institutions/{institution_id}/verify")
def super_admin_verify_form(
    institution_id: int,
    decision: str = Form(...),
    reason: Optional[str] = Form(None),
    ctx: Optional[TenantContext] = Depends(get_tenant_context_optional),
    db: Session = Depends(get_db),
):
    """Approve or reject institution KYB verification."""
    guard = _require_super_admin_web(ctx)
    if guard:
        return guard
    assert ctx is not None

    SuperAdminService(db).verify_institution(
        actor=ctx.user,
        institution_id=institution_id,
        decision=decision,
        reason=reason,
    )
    return RedirectResponse(url="/super-admin?updated=true", status_code=status.HTTP_303_SEE_OTHER)


@router.post("/institutions/{institution_id}/status")
def super_admin_status_form(
    institution_id: int,
    verification_status: str = Form(...),
    reason: Optional[str] = Form(None),
    ctx: Optional[TenantContext] = Depends(get_tenant_context_optional),
    db: Session = Depends(get_db),
):
    """Suspend or reactivate an institution tenant."""
    guard = _require_super_admin_web(ctx)
    if guard:
        return guard
    assert ctx is not None

    SuperAdminService(db).set_institution_status(
        actor=ctx.user,
        institution_id=institution_id,
        new_status=verification_status,
        reason=reason,
    )
    return RedirectResponse(url="/super-admin?updated=true", status_code=status.HTTP_303_SEE_OTHER)


@router.post("/institutions/{institution_id}/allocate-plan")
def super_admin_allocate_plan_form(
    institution_id: int,
    plan_code: str = Form(...),
    plan_status: str = Form("active"),
    external_billing_ref: Optional[str] = Form(None),
    ctx: Optional[TenantContext] = Depends(get_tenant_context_optional),
    db: Session = Depends(get_db),
):
    """Manually allocate or change a tenant's subscription tier."""
    guard = _require_super_admin_web(ctx)
    if guard:
        return guard
    assert ctx is not None

    payload = SuperAdminAllocatePlanRequest(
        plan_code=plan_code,
        status=plan_status,  # type: ignore[arg-type]
        external_billing_ref=external_billing_ref.strip() if external_billing_ref else None,
    )
    SuperAdminService(db).allocate_plan(
        actor=ctx.user,
        institution_id=institution_id,
        payload=payload,
    )
    return RedirectResponse(url="/super-admin?updated=true", status_code=status.HTTP_303_SEE_OTHER)
