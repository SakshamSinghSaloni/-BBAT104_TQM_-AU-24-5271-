"""
SQLAlchemy 2.0 Data Access Repository for Subscription Plans, Tenant Subscriptions, Quotas, and Audit Logs.
"""

from __future__ import annotations

from datetime import datetime, timezone
import json
from typing import Any, Dict, List, Optional
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from backend.db_models import (
    AuditLog,
    Institution,
    InstitutionInvite,
    InstitutionMembership,
    Participant,
    Quiz,
    Session as QuizSession,
    Subscription,
    SubscriptionPlan,
)

STAFF_SEAT_ROLES = ("institution_admin", "instructor", "exam_controller", "proctor")

DEFAULT_PLAN_CATALOG: List[Dict[str, Any]] = [
    {
        "code": "free_trial",
        "name": "Free Trial",
        "currency": "INR",
        "price_monthly_cents": 0,
        "max_instructors": 3,
        "max_quizzes": 25,
        "max_concurrent_candidates": 50,
        "allow_cbt_mode": False,
        "allow_proctoring": False,
    },
    {
        "code": "solo",
        "name": "Solo Educator",
        "currency": "INR",
        "price_monthly_cents": 49900,
        "max_instructors": 1,
        "max_quizzes": 25,
        "max_concurrent_candidates": 50,
        "allow_cbt_mode": False,
        "allow_proctoring": False,
    },
    {
        "code": "starter",
        "name": "Starter Institution",
        "currency": "INR",
        "price_monthly_cents": 199900,
        "max_instructors": 10,
        "max_quizzes": 100,
        "max_concurrent_candidates": 200,
        "allow_cbt_mode": False,
        "allow_proctoring": False,
    },
    {
        "code": "institutional_pro",
        "name": "Institutional Pro",
        "currency": "INR",
        "price_monthly_cents": 599900,
        "max_instructors": 50,
        "max_quizzes": 500,
        "max_concurrent_candidates": 1000,
        "allow_cbt_mode": True,
        "allow_proctoring": True,
    },
    {
        "code": "enterprise",
        "name": "Enterprise Exam Board",
        "currency": "INR",
        "price_monthly_cents": 1999900,
        "max_instructors": 500,
        "max_quizzes": 5000,
        "max_concurrent_candidates": 10000,
        "allow_cbt_mode": True,
        "allow_proctoring": True,
    },
]


class SubscriptionRepository:
    def __init__(self, db: Session):
        self.db = db

    def ensure_default_plans(self) -> None:
        """Idempotently ensure default commercial plan catalog exists."""
        existing_codes = set(self.db.scalars(select(SubscriptionPlan.code)).all())
        missing = [p for p in DEFAULT_PLAN_CATALOG if p["code"] not in existing_codes]
        if not missing:
            return
        now = datetime.now(timezone.utc).isoformat()
        for spec in missing:
            self.db.add(SubscriptionPlan(**spec, created_at=now))
        self.db.commit()

    def list_plans(self) -> List[SubscriptionPlan]:
        self.ensure_default_plans()
        stmt = select(SubscriptionPlan).order_by(SubscriptionPlan.price_monthly_cents.asc(), SubscriptionPlan.id.asc())
        return list(self.db.execute(stmt).scalars().all())

    def get_plan_by_code(self, code: str) -> Optional[SubscriptionPlan]:
        self.ensure_default_plans()
        stmt = select(SubscriptionPlan).where(SubscriptionPlan.code == code.strip().lower())
        return self.db.execute(stmt).scalar_one_or_none()

    def get_subscription_by_institution(self, institution_id: int) -> Optional[Subscription]:
        stmt = select(Subscription).where(Subscription.institution_id == institution_id)
        return self.db.execute(stmt).scalar_one_or_none()

    def upsert_subscription(
        self,
        *,
        institution_id: int,
        plan_id: int,
        status: str,
        starts_at: str,
        ends_at: Optional[str] = None,
        external_billing_ref: Optional[str] = None,
        commit: bool = True,
    ) -> Subscription:
        now = datetime.now(timezone.utc).isoformat()
        existing = self.get_subscription_by_institution(institution_id)
        if existing:
            existing.plan_id = plan_id
            existing.status = status.strip().lower()
            existing.starts_at = starts_at
            existing.ends_at = ends_at
            if external_billing_ref is not None:
                existing.external_billing_ref = external_billing_ref
            existing.updated_at = now
            if commit:
                self.db.commit()
                self.db.refresh(existing)
            else:
                self.db.flush()
            return existing

        sub = Subscription(
            institution_id=institution_id,
            plan_id=plan_id,
            status=status.strip().lower(),
            starts_at=starts_at,
            ends_at=ends_at,
            external_billing_ref=external_billing_ref,
            updated_at=now,
        )
        self.db.add(sub)
        if commit:
            self.db.commit()
            self.db.refresh(sub)
        else:
            self.db.flush()
        return sub

    # =========================================================================
    # Quota Usage Counters
    # =========================================================================
    def count_staff_seats_used(self, institution_id: int) -> int:
        """Count active/pending staff memberships plus unaccepted pending staff invites."""
        mem_count = self.db.execute(
            select(func.count(InstitutionMembership.id)).where(
                InstitutionMembership.institution_id == institution_id,
                InstitutionMembership.role.in_(STAFF_SEAT_ROLES),
                InstitutionMembership.status.in_(("active", "pending")),
            )
        ).scalar_one()

        pending_invites = self.db.execute(
            select(func.count(InstitutionInvite.id)).where(
                InstitutionInvite.institution_id == institution_id,
                InstitutionInvite.intended_role.in_(STAFF_SEAT_ROLES),
                InstitutionInvite.accepted_at.is_(None),
            )
        ).scalar_one()
        return int(mem_count or 0) + int(pending_invites or 0)

    def count_quizzes(self, institution_id: int) -> int:
        count = self.db.execute(
            select(func.count(Quiz.id)).where(Quiz.institution_id == institution_id)
        ).scalar_one()
        return int(count or 0)

    def count_concurrent_candidates(self, institution_id: int) -> int:
        """Count enrolled participants across currently active sessions belonging to an institution."""
        count = self.db.execute(
            select(func.count(Participant.id))
            .join(QuizSession, Participant.session_id == QuizSession.id)
            .join(Quiz, QuizSession.quiz_id == Quiz.id)
            .where(
                Quiz.institution_id == institution_id,
                QuizSession.status == "active",
            )
        ).scalar_one()
        return int(count or 0)

    def list_all_institutions(self, verification_status: Optional[str] = None) -> List[Institution]:
        stmt = select(Institution).order_by(Institution.id.asc())
        if verification_status:
            stmt = stmt.where(Institution.verification_status == verification_status.strip().lower())
        return list(self.db.execute(stmt).scalars().all())

    # =========================================================================
    # AuditLog Persistence (Q06 Webhook & Mutation Idempotency)
    # =========================================================================
    def get_audit_by_idempotency_key(self, idempotency_key: str) -> Optional[AuditLog]:
        stmt = select(AuditLog).where(AuditLog.idempotency_key == idempotency_key.strip())
        return self.db.execute(stmt).scalar_one_or_none()

    def create_audit_log(
        self,
        *,
        actor_user_id: Optional[int],
        institution_id: Optional[int],
        action: str,
        target_type: str,
        target_id: Optional[str] = None,
        idempotency_key: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None,
        commit: bool = True,
    ) -> AuditLog:
        now = datetime.now(timezone.utc).isoformat()
        entry = AuditLog(
            actor_user_id=actor_user_id,
            institution_id=institution_id,
            action=action.strip(),
            target_type=target_type.strip(),
            target_id=str(target_id) if target_id is not None else None,
            idempotency_key=idempotency_key.strip() if idempotency_key else None,
            details_json=json.dumps(details) if details is not None else None,
            created_at=now,
        )
        self.db.add(entry)
        if commit:
            self.db.commit()
            self.db.refresh(entry)
        else:
            self.db.flush()
        return entry

    def list_audit_logs(self, limit: int = 100) -> List[AuditLog]:
        stmt = select(AuditLog).order_by(AuditLog.id.desc()).limit(limit)
        return list(self.db.execute(stmt).scalars().all())
