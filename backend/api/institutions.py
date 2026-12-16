"""
REST API endpoints for Multi-Institutional Onboarding, Invites, Join Codes, and Membership RBAC.
"""

from __future__ import annotations

from typing import Any, Dict
from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.middleware.auth import (
    TenantContext,
    get_tenant_context,
    get_tenant_context_optional,
    require_roles,
    set_session_cookie,
)
from backend.models import (
    AcceptInviteRequest,
    InstitutionInviteCreate,
    InstitutionRegisterRequest,
    InstitutionResponse,
    InstitutionSubscriptionResponse,
    JoinByCodeRequest,
    MembershipReviewRequest,
    SelfUpgradePlanRequest,
)
from backend.services.auth_service import AuthService
from backend.services.institution_service import InstitutionService
from backend.services.quota_service import PlanQuotaService

router = APIRouter(prefix="/api/institutions", tags=["Institutions"])


@router.post("/register", response_model=Dict[str, Any], status_code=status.HTTP_201_CREATED)
def register_institution(
    payload: InstitutionRegisterRequest,
    response: Response,
    db: Session = Depends(get_db),
):
    """Register a new Institution atomically with its initial Institution Admin account."""
    inst_service = InstitutionService(db)
    inst, user, _membership = inst_service.register_institution(payload)
    set_session_cookie(response, user.id, institution_id=inst.id)
    return {
        "institution": InstitutionResponse.model_validate(inst).model_dump(),
        "user": AuthService(db).build_user_response(user, active_institution_id=inst.id).model_dump(),
    }


@router.post("/join-by-code", response_model=Dict[str, Any], status_code=status.HTTP_201_CREATED)
def join_by_code(
    payload: JoinByCodeRequest,
    response: Response,
    ctx: TenantContext | None = Depends(get_tenant_context_optional),
    db: Session = Depends(get_db),
):
    """Submit a membership request to join an existing institution using its Join Code."""
    inst_service = InstitutionService(db)
    current_user = ctx.user if ctx else None
    user, inst, membership = inst_service.join_by_code(payload, current_user=current_user)
    target_inst_id = ctx.institution_id if (ctx and ctx.is_active_member and ctx.institution_id) else inst.id
    set_session_cookie(response, user.id, institution_id=target_inst_id)
    return {
        "institution": InstitutionResponse.model_validate(inst).model_dump(),
        "membership": {
            "id": membership.id,
            "role": membership.role,
            "status": membership.status,
        },
        "user": AuthService(db).build_user_response(user, active_institution_id=target_inst_id).model_dump(),
    }


@router.get("/invites/preview", response_model=Dict[str, Any])
def preview_invite(token: str, db: Session = Depends(get_db)):
    """Validate and preview an invitation link prior to acceptance."""
    inst_service = InstitutionService(db)
    invite, inst = inst_service.validate_invite_token(token)
    existing_user = inst_service.user_repo.get_by_email(invite.email)
    return {
        "institution_name": inst.name,
        "institution_slug": inst.slug,
        "inst_type": inst.inst_type,
        "email": invite.email,
        "intended_role": invite.intended_role,
        "expires_at": invite.expires_at,
        "existing_account": existing_user is not None,
    }


@router.post("/invites/accept", response_model=Dict[str, Any], status_code=status.HTTP_200_OK)
def accept_invite(
    payload: AcceptInviteRequest,
    response: Response,
    ctx: TenantContext | None = Depends(get_tenant_context_optional),
    db: Session = Depends(get_db),
):
    """Accept an institution invite link and activate membership."""
    inst_service = InstitutionService(db)
    user, inst, membership = inst_service.accept_invite(
        payload, current_user=ctx.user if ctx else None
    )
    set_session_cookie(response, user.id, institution_id=inst.id)
    return {
        "institution": InstitutionResponse.model_validate(inst).model_dump(),
        "membership": {
            "id": membership.id,
            "role": membership.role,
            "status": membership.status,
        },
        "user": AuthService(db).build_user_response(user, active_institution_id=inst.id).model_dump(),
    }


@router.get("/current", response_model=InstitutionResponse)
def get_current_institution(ctx: TenantContext = Depends(get_tenant_context)):
    """Return details for the currently selected workspace institution."""
    if not ctx.institution:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No active institution selected.")
    return InstitutionResponse.model_validate(ctx.institution)


@router.get("/current/members", response_model=Dict[str, Any])
def list_current_members(
    ctx: TenantContext = Depends(require_roles("institution_admin")),
    db: Session = Depends(get_db),
):
    """List all members and pending invites for the active institution (Institution Admin only)."""
    assert ctx.institution_id is not None
    data = InstitutionService(db).list_members_and_invites(ctx.institution_id)
    return {
        "institution": InstitutionResponse.model_validate(data["institution"]).model_dump(),
        "pending_count": data["pending_count"],
        "members": [
            {
                "id": m.id,
                "user_id": m.user_id,
                "name": m.user.name if m.user else "Unknown",
                "email": m.user.email if m.user else "",
                "role": m.role,
                "status": m.status,
                "created_at": m.created_at,
            }
            for m in data["memberships"]
        ],
        "invites": [
            {
                "id": inv.id,
                "email": inv.email,
                "intended_role": inv.intended_role,
                "expires_at": inv.expires_at,
                "accepted_at": inv.accepted_at,
                "created_at": inv.created_at,
            }
            for inv in data["invites"]
        ],
    }


@router.get("/current/pending-count", response_model=Dict[str, Any])
def get_pending_members_count(
    ctx: TenantContext = Depends(require_roles("institution_admin")),
    db: Session = Depends(get_db),
):
    """Lightweight poll endpoint returning pending join request count for admin notifications."""
    assert ctx.institution_id is not None
    if ctx.is_solo:
        return {"pending_count": 0, "latest_pending": None}
    return InstitutionService(db).get_pending_summary(ctx.institution_id)


@router.post("/current/invites", response_model=Dict[str, Any], status_code=status.HTTP_201_CREATED)
def invite_member(
    payload: InstitutionInviteCreate,
    ctx: TenantContext = Depends(require_roles("institution_admin")),
    db: Session = Depends(get_db),
):
    """Invite or re-invite an email into the active institution with an assigned role."""
    assert ctx.institution_id is not None
    res = InstitutionService(db).create_invite(
        institution_id=ctx.institution_id,
        email=payload.email,
        intended_role=payload.intended_role,
        invited_by=ctx.user,
    )
    invite = res["invite"]
    raw_token = res["raw_token"]
    return {
        "id": invite.id,
        "email": invite.email,
        "intended_role": invite.intended_role,
        "expires_at": invite.expires_at,
        "token": raw_token,
        "invite_path": f"/auth/accept-invite?token={raw_token}",
    }


@router.put("/current/members/{membership_id}", response_model=Dict[str, Any])
def review_member(
    membership_id: int,
    payload: MembershipReviewRequest,
    ctx: TenantContext = Depends(require_roles("institution_admin")),
    db: Session = Depends(get_db),
):
    """Approve/reject pending member or update active member role/status."""
    assert ctx.institution_id is not None
    updated = InstitutionService(db).review_membership(
        institution_id=ctx.institution_id,
        membership_id=membership_id,
        new_role=payload.role,
        new_status=payload.status,
    )
    return {
        "id": updated.id,
        "user_id": updated.user_id,
        "institution_id": updated.institution_id,
        "role": updated.role,
        "status": updated.status,
    }


@router.delete("/current/members/{membership_id}", response_model=Dict[str, str])
def remove_member(
    membership_id: int,
    ctx: TenantContext = Depends(require_roles("institution_admin")),
    db: Session = Depends(get_db),
):
    """Remove a suspended or rejected membership from the active institution."""
    assert ctx.institution_id is not None
    InstitutionService(db).remove_membership(
        institution_id=ctx.institution_id,
        membership_id=membership_id,
    )
    return {"message": "Member removed from institution."}


@router.post("/current/join-code/rotate", response_model=Dict[str, Any])
def rotate_join_code(
    ctx: TenantContext = Depends(require_roles("institution_admin")),
    db: Session = Depends(get_db),
):
    """Rotate the institution's staff join code cleanly."""
    assert ctx.institution_id is not None
    inst = InstitutionService(db).rotate_join_code(ctx.institution_id)
    return {"institution_id": inst.id, "join_code": inst.join_code}


@router.get("/current/subscription", response_model=InstitutionSubscriptionResponse)
def get_current_subscription(
    ctx: TenantContext = Depends(require_roles("institution_admin")),
    db: Session = Depends(get_db),
):
    """Inspect active subscription plan, KYB CBT eligibility, and real-time quota meters."""
    assert ctx.institution_id is not None
    return PlanQuotaService(db).get_subscription_overview(ctx.institution_id)


@router.post("/current/subscription/upgrade", response_model=InstitutionSubscriptionResponse)
def upgrade_current_subscription(
    payload: SelfUpgradePlanRequest,
    ctx: TenantContext = Depends(require_roles("institution_admin")),
    db: Session = Depends(get_db),
):
    """Switch or upgrade the active workspace's subscription plan (subject to KYB rules for CBT)."""
    assert ctx.institution_id is not None
    quota_service = PlanQuotaService(db)
    quota_service.upgrade_institution_plan(
        institution_id=ctx.institution_id,
        plan_code=payload.plan_code,
        actor_user_id=ctx.user.id,
        external_billing_ref=payload.external_billing_ref,
        status_override="active",
        duration_days=30,
        action_name="subscription.self_upgraded",
    )
    return quota_service.get_subscription_overview(ctx.institution_id)
