"""
Super Software Admin Control Plane & Billing Webhook Reconciliation Service.
All Super Admin operations verify platform_role == 'super_admin' at the route guard and log AuditLog rows.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from fastapi import HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend.db_models import AuditLog, Institution, User
from backend.models import (
    BillingWebhookPayload,
    SuperAdminAllocatePlanRequest,
)
from backend.repositories.institution_repo import InstitutionRepository
from backend.repositories.subscription_repo import SubscriptionRepository
from backend.repositories.user_repo import UserRepository
from backend.services.auth_service import hash_password
from backend.services.quota_service import PlanQuotaService


def ensure_super_admin(db: Session, *, email: str, name: str, password: str) -> User:
    """
    Out-of-band CLI / provisioning helper to create or elevate a Platform Super Admin.
    Public web/API signup forms never expose platform_role assignment.
    """
    clean_email = email.strip().lower()
    user_repo = UserRepository(db)
    existing = user_repo.get_by_email(clean_email)
    if existing:
        existing.platform_role = "super_admin"
        existing.name = name.strip()
        existing.password_hash = hash_password(password)
        db.commit()
        db.refresh(existing)
        return existing

    now = datetime.now(timezone.utc).isoformat()
    admin = User(
        email=clean_email,
        password_hash=hash_password(password),
        name=name.strip(),
        role="super_admin",
        platform_role="super_admin",
        login_count=0,
        created_at=now,
    )
    db.add(admin)
    db.commit()
    db.refresh(admin)
    return admin


class SuperAdminService:
    def __init__(self, db: Session):
        self.db = db
        self.inst_repo = InstitutionRepository(db)
        self.sub_repo = SubscriptionRepository(db)
        self.quota_service = PlanQuotaService(db)

    def list_institutions_overview(self, status_filter: Optional[str] = None) -> List[Dict[str, Any]]:
        """Summarize every registered tenant, its subscription plan, and active usage meters."""
        orgs = self.sub_repo.list_all_institutions(verification_status=status_filter)
        rows: List[Dict[str, Any]] = []
        for org in orgs:
            overview = self.quota_service.get_subscription_overview(org.id)
            rows.append({
                "id": org.id,
                "name": org.name,
                "slug": org.slug,
                "inst_type": org.inst_type,
                "official_domain": org.official_domain,
                "verification_status": org.verification_status,
                "plan_code": overview.plan.code,
                "plan_name": overview.plan.name,
                "subscription_status": overview.subscription_status,
                "staff_seats_used": overview.usage.staff_seats_used,
                "staff_seats_limit": overview.usage.staff_seats_limit,
                "quizzes_used": overview.usage.quizzes_used,
                "quizzes_limit": overview.usage.quizzes_limit,
                "cbt_eligible": overview.usage.cbt_eligible,
                "created_at": org.created_at,
            })
        return rows

    def verify_institution(
        self,
        *,
        actor: User,
        institution_id: int,
        decision: str,
        reason: Optional[str] = None,
    ) -> Institution:
        """Approve or reject KYB verification (required for Real CBT eligibility)."""
        inst = self.inst_repo.get_by_id(institution_id)
        if not inst:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Institution not found.")

        previous = inst.verification_status
        inst.verification_status = decision.strip().lower()
        inst.updated_at = datetime.now(timezone.utc).isoformat()
        self.sub_repo.create_audit_log(
            actor_user_id=actor.id,
            institution_id=inst.id,
            action=f"institution.kyb_{inst.verification_status}",
            target_type="institution",
            target_id=str(inst.id),
            details={"previous_status": previous, "new_status": inst.verification_status, "reason": reason},
            commit=False,
        )
        self.db.commit()
        self.db.refresh(inst)
        return inst

    def set_institution_status(
        self,
        *,
        actor: User,
        institution_id: int,
        new_status: str,
        reason: Optional[str] = None,
    ) -> Institution:
        """Suspend or reactivate an institution tenant cleanly."""
        inst = self.inst_repo.get_by_id(institution_id)
        if not inst:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Institution not found.")

        previous = inst.verification_status
        inst.verification_status = new_status.strip().lower()
        inst.updated_at = datetime.now(timezone.utc).isoformat()
        self.sub_repo.create_audit_log(
            actor_user_id=actor.id,
            institution_id=inst.id,
            action="institution.status_updated",
            target_type="institution",
            target_id=str(inst.id),
            details={"previous_status": previous, "new_status": inst.verification_status, "reason": reason},
            commit=False,
        )
        self.db.commit()
        self.db.refresh(inst)
        return inst

    def allocate_plan(
        self,
        *,
        actor: User,
        institution_id: int,
        payload: SuperAdminAllocatePlanRequest,
    ) -> Dict[str, Any]:
        """Allocate or override an institution's subscription plan with optional idempotency key."""
        if payload.idempotency_key:
            existing_audit = self.sub_repo.get_audit_by_idempotency_key(payload.idempotency_key)
            if existing_audit:
                return {"deduplicated": True, "audit_id": existing_audit.id}

        sub = self.quota_service.upgrade_institution_plan(
            institution_id=institution_id,
            plan_code=payload.plan_code,
            actor_user_id=actor.id,
            external_billing_ref=payload.external_billing_ref,
            status_override=payload.status,
            duration_days=payload.duration_days,
            idempotency_key=payload.idempotency_key,
            action_name="subscription.admin_allocated",
        )
        return {
            "deduplicated": False,
            "subscription_id": sub.id,
            "institution_id": sub.institution_id,
            "plan_code": sub.plan.code,
            "status": sub.status,
        }

    def process_payment_webhook(self, payload: BillingWebhookPayload) -> Dict[str, Any]:
        """
        Idempotently process payment gateway webhooks using Q06 AuditLog.idempotency_key.
        Replays with identical key return deduplicated=True without re-applying updates.
        """
        existing = self.sub_repo.get_audit_by_idempotency_key(payload.idempotency_key)
        if existing:
            return {
                "processed": False,
                "deduplicated": True,
                "audit_id": existing.id,
                "idempotency_key": payload.idempotency_key,
            }

        target_status = {
            "paid": "active",
            "failed": "past_due",
            "refunded": "canceled",
        }[payload.payment_status]

        try:
            sub = self.quota_service.upgrade_institution_plan(
                institution_id=payload.institution_id,
                plan_code=payload.plan_code,
                actor_user_id=None,
                external_billing_ref=payload.external_billing_ref,
                status_override=target_status,
                duration_days=payload.duration_days if target_status == "active" else None,
                idempotency_key=payload.idempotency_key,
                action_name=f"billing.webhook_{payload.payment_status}",
            )
            return {
                "processed": True,
                "deduplicated": False,
                "institution_id": sub.institution_id,
                "plan_code": sub.plan.code,
                "subscription_status": sub.status,
                "idempotency_key": payload.idempotency_key,
            }
        except IntegrityError:
            # Tier 1 concurrent duplicate delivery defense fallback
            self.db.rollback()
            existing_concurrent = self.sub_repo.get_audit_by_idempotency_key(payload.idempotency_key)
            return {
                "processed": False,
                "deduplicated": True,
                "audit_id": existing_concurrent.id if existing_concurrent else None,
                "idempotency_key": payload.idempotency_key,
            }

    def list_audit_logs(self, limit: int = 100) -> List[AuditLog]:
        return self.sub_repo.list_audit_logs(limit=limit)
