"""
Subscription Plan Quota Enforcement & Entitlement Guard Service.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Optional
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from backend.db_models import Institution, Subscription, SubscriptionPlan
from backend.models import (
    InstitutionSubscriptionResponse,
    SubscriptionPlanResponse,
    UsageQuotaSummary,
)
from backend.repositories.institution_repo import InstitutionRepository
from backend.repositories.subscription_repo import STAFF_SEAT_ROLES, SubscriptionRepository

OPERATIONAL_SUBSCRIPTION_STATUSES = frozenset({"trialing", "active"})


class PlanQuotaService:
    def __init__(self, db: Session):
        self.db = db
        self.repo = SubscriptionRepository(db)
        self.inst_repo = InstitutionRepository(db)

    def ensure_institution_subscription(self, institution: Institution) -> Subscription:
        """Ensure an institution always holds a baseline subscription row."""
        existing = self.repo.get_subscription_by_institution(institution.id)
        if existing:
            return existing

        is_solo = institution.inst_type == "solo"
        plan_code = "solo" if is_solo else "free_trial"
        plan = self.repo.get_plan_by_code(plan_code)
        assert plan is not None

        now_dt = datetime.now(timezone.utc)
        return self.repo.upsert_subscription(
            institution_id=institution.id,
            plan_id=plan.id,
            status="active" if is_solo else "trialing",
            starts_at=now_dt.isoformat(),
            ends_at=None if is_solo else (now_dt + timedelta(days=14)).isoformat(),
        )

    def _get_org_and_subscription(self, institution_id: int) -> tuple[Institution, Subscription, SubscriptionPlan]:
        inst = self.inst_repo.get_by_id(institution_id)
        if not inst:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Institution not found.")
        sub = self.ensure_institution_subscription(inst)
        plan = sub.plan or self.repo.get_plan_by_code("free_trial")
        assert plan is not None
        return inst, sub, plan

    def get_cbt_eligibility(self, institution_id: int) -> tuple[bool, Optional[str], int]:
        """Evaluate whether an institution satisfies both KYB verification and plan CBT entitlement."""
        inst, sub, plan = self._get_org_and_subscription(institution_id)
        if inst.verification_status == "suspended":
            return False, "Institution workspace is currently suspended by Platform Administration.", status.HTTP_403_FORBIDDEN
        if sub.status not in OPERATIONAL_SUBSCRIPTION_STATUSES:
            return False, f"Subscription is '{sub.status}'. Activate a plan to continue.", status.HTTP_402_PAYMENT_REQUIRED
        if inst.verification_status != "verified":
            return (
                False,
                f"Institution KYB verification is required before hosting Real CBT exams (current status: '{inst.verification_status}').",
                status.HTTP_403_FORBIDDEN,
            )
        if not plan.allow_cbt_mode:
            return (
                False,
                f"Your current plan ('{plan.name}') does not include Real CBT Assessments. Upgrade to Institutional Pro or Enterprise.",
                status.HTTP_402_PAYMENT_REQUIRED,
            )
        return True, None, status.HTTP_200_OK

    def assert_cbt_eligible(self, institution_id: int) -> None:
        eligible, reason, code = self.get_cbt_eligibility(institution_id)
        if not eligible:
            raise HTTPException(status_code=code, detail=reason)

    def assert_operational_tenant(self, institution_id: int) -> tuple[Institution, Subscription, SubscriptionPlan]:
        inst, sub, plan = self._get_org_and_subscription(institution_id)
        if inst.verification_status == "suspended":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="This institution workspace has been suspended by Platform Administration.",
            )
        if sub.status not in OPERATIONAL_SUBSCRIPTION_STATUSES:
            raise HTTPException(
                status_code=status.HTTP_402_PAYMENT_REQUIRED,
                detail=f"Subscription status is '{sub.status}'. Renew or upgrade your plan under Billing to continue.",
            )
        return inst, sub, plan

    def assert_can_create_quiz(self, institution_id: int) -> None:
        _inst, _sub, plan = self.assert_operational_tenant(institution_id)
        used = self.repo.count_quizzes(institution_id)
        if used >= plan.max_quizzes:
            raise HTTPException(
                status_code=status.HTTP_402_PAYMENT_REQUIRED,
                detail=f"Plan quiz quota reached ({used}/{plan.max_quizzes} quizzes on {plan.name}). Upgrade your plan to add more quizzes.",
            )

    def assert_can_add_staff_seat(
        self, institution_id: int, role: str, *, is_rotation: bool = False
    ) -> None:
        _inst, _sub, plan = self.assert_operational_tenant(institution_id)
        if is_rotation or role not in STAFF_SEAT_ROLES:
            return
        used = self.repo.count_staff_seats_used(institution_id)
        if used >= plan.max_instructors:
            raise HTTPException(
                status_code=status.HTTP_402_PAYMENT_REQUIRED,
                detail=f"Plan staff seat limit reached ({used}/{plan.max_instructors} seats on {plan.name}). Upgrade your plan to add more staff.",
            )

    def assert_can_join_session(self, institution_id: int) -> None:
        _inst, _sub, plan = self.assert_operational_tenant(institution_id)
        used = self.repo.count_concurrent_candidates(institution_id)
        if used >= plan.max_concurrent_candidates:
            raise HTTPException(
                status_code=status.HTTP_402_PAYMENT_REQUIRED,
                detail=(
                    f"Concurrent candidate capacity reached ({used}/{plan.max_concurrent_candidates} on {plan.name}). "
                    "Please contact your institution administrator to upgrade."
                ),
            )

    def get_subscription_overview(self, institution_id: int) -> InstitutionSubscriptionResponse:
        inst, sub, plan = self._get_org_and_subscription(institution_id)
        cbt_ok, cbt_reason, _code = self.get_cbt_eligibility(institution_id)
        usage = UsageQuotaSummary(
            staff_seats_used=self.repo.count_staff_seats_used(institution_id),
            staff_seats_limit=plan.max_instructors,
            quizzes_used=self.repo.count_quizzes(institution_id),
            quizzes_limit=plan.max_quizzes,
            concurrent_candidates_used=self.repo.count_concurrent_candidates(institution_id),
            concurrent_candidates_limit=plan.max_concurrent_candidates,
            cbt_eligible=cbt_ok,
            cbt_block_reason=cbt_reason,
        )
        return InstitutionSubscriptionResponse(
            institution_id=inst.id,
            institution_name=inst.name,
            verification_status=inst.verification_status,
            subscription_status=sub.status,
            starts_at=sub.starts_at,
            ends_at=sub.ends_at,
            external_billing_ref=sub.external_billing_ref,
            plan=SubscriptionPlanResponse.model_validate(plan),
            usage=usage,
        )

    def upgrade_institution_plan(
        self,
        *,
        institution_id: int,
        plan_code: str,
        actor_user_id: Optional[int],
        external_billing_ref: Optional[str] = None,
        status_override: str = "active",
        duration_days: Optional[int] = 30,
        idempotency_key: Optional[str] = None,
        action_name: str = "subscription.plan_changed",
    ) -> Subscription:
        inst = self.inst_repo.get_by_id(institution_id)
        if not inst:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Institution not found.")

        plan = self.repo.get_plan_by_code(plan_code)
        if not plan:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Subscription plan '{plan_code}' does not exist.",
            )

        now_dt = datetime.now(timezone.utc)
        ends_at = (now_dt + timedelta(days=duration_days)).isoformat() if duration_days else None
        sub = self.repo.upsert_subscription(
            institution_id=institution_id,
            plan_id=plan.id,
            status=status_override,
            starts_at=now_dt.isoformat(),
            ends_at=ends_at,
            external_billing_ref=external_billing_ref,
            commit=False,
        )
        self.repo.create_audit_log(
            actor_user_id=actor_user_id,
            institution_id=institution_id,
            action=action_name,
            target_type="subscription",
            target_id=str(sub.id),
            idempotency_key=idempotency_key,
            details={"plan_code": plan.code, "status": status_override, "billing_ref": external_billing_ref},
            commit=False,
        )
        self.db.commit()
        self.db.refresh(sub)
        return sub
