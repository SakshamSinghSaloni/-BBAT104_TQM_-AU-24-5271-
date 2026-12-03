"""
REST API endpoints for Platform Super Software Admin Control Plane & Idempotent Billing Webhooks.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Depends, Header, HTTPException, Query, status
from sqlalchemy.orm import Session

from backend.config import BILLING_WEBHOOK_SECRET
from backend.database import get_db
from backend.middleware.auth import TenantContext, require_super_admin
from backend.models import (
    AuditLogResponse,
    BillingWebhookPayload,
    InstitutionResponse,
    SubscriptionPlanResponse,
    SuperAdminAllocatePlanRequest,
    SuperAdminStatusRequest,
    SuperAdminVerifyRequest,
)
from backend.repositories.subscription_repo import SubscriptionRepository
from backend.services.super_admin_service import SuperAdminService

router = APIRouter(tags=["Super Admin & Billing"])


@router.get("/api/billing/plans", response_model=List[SubscriptionPlanResponse])
def list_public_plans(db: Session = Depends(get_db)):
    """List available commercial subscription tiers."""
    plans = SubscriptionRepository(db).list_plans()
    return [SubscriptionPlanResponse.model_validate(p) for p in plans]


@router.post("/api/billing/webhooks/payment", response_model=Dict[str, Any])
def handle_payment_webhook(
    payload: BillingWebhookPayload,
    x_webhook_secret: Optional[str] = Header(None, alias="X-Webhook-Secret"),
    db: Session = Depends(get_db),
):
    """
    Process external billing gateway webhooks with Q06 idempotency_key deduplication.
    Replayed deliveries with identical keys do not duplicate subscription mutations.
    """
    if not x_webhook_secret or x_webhook_secret != BILLING_WEBHOOK_SECRET:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid webhook signature secret.",
        )
    return SuperAdminService(db).process_payment_webhook(payload)


@router.get("/api/super-admin/institutions", response_model=List[Dict[str, Any]])
def super_admin_list_institutions(
    verification_status: Optional[str] = Query(None),
    _ctx: TenantContext = Depends(require_super_admin),
    db: Session = Depends(get_db),
):
    """List all tenant institutions, subscription plans, and active usage meters."""
    return SuperAdminService(db).list_institutions_overview(status_filter=verification_status)


@router.post("/api/super-admin/institutions/{institution_id}/verify", response_model=InstitutionResponse)
def super_admin_verify_institution(
    institution_id: int,
    payload: SuperAdminVerifyRequest,
    ctx: TenantContext = Depends(require_super_admin),
    db: Session = Depends(get_db),
):
    """Approve or reject institutional KYB verification (unlocks Real CBT eligibility)."""
    inst = SuperAdminService(db).verify_institution(
        actor=ctx.user,
        institution_id=institution_id,
        decision=payload.verification_status,
        reason=payload.reason,
    )
    return InstitutionResponse.model_validate(inst)


@router.post("/api/super-admin/institutions/{institution_id}/status", response_model=InstitutionResponse)
def super_admin_set_status(
    institution_id: int,
    payload: SuperAdminStatusRequest,
    ctx: TenantContext = Depends(require_super_admin),
    db: Session = Depends(get_db),
):
    """Suspend or reactivate an institution tenant."""
    inst = SuperAdminService(db).set_institution_status(
        actor=ctx.user,
        institution_id=institution_id,
        new_status=payload.verification_status,
        reason=payload.reason,
    )
    return InstitutionResponse.model_validate(inst)


@router.post("/api/super-admin/institutions/{institution_id}/allocate-plan", response_model=Dict[str, Any])
def super_admin_allocate_plan(
    institution_id: int,
    payload: SuperAdminAllocatePlanRequest,
    ctx: TenantContext = Depends(require_super_admin),
    db: Session = Depends(get_db),
):
    """Manually allocate or override an institution subscription tier."""
    return SuperAdminService(db).allocate_plan(
        actor=ctx.user,
        institution_id=institution_id,
        payload=payload,
    )


@router.get("/api/super-admin/audit-logs", response_model=List[AuditLogResponse])
def super_admin_audit_logs(
    limit: int = Query(100, ge=1, le=500),
    _ctx: TenantContext = Depends(require_super_admin),
    db: Session = Depends(get_db),
):
    """Inspect chronological governance & billing audit logs."""
    logs = SuperAdminService(db).list_audit_logs(limit=limit)
    return [AuditLogResponse.model_validate(entry) for entry in logs]
