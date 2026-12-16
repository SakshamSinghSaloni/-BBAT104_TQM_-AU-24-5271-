"""
SQLAlchemy 2.0 Data Access Repository for Institutions, Memberships, and Invites.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import List, Optional
from sqlalchemy import case, func, select
from sqlalchemy.orm import Session

from backend.db_models import Institution, InstitutionInvite, InstitutionMembership, User


class InstitutionRepository:
    def __init__(self, db: Session):
        self.db = db

    # =========================================================================
    # Institution Operations
    # =========================================================================
    def get_by_id(self, institution_id: int) -> Optional[Institution]:
        return self.db.get(Institution, institution_id)

    def get_by_slug(self, slug: str) -> Optional[Institution]:
        stmt = select(Institution).where(Institution.slug == slug.strip().lower())
        return self.db.execute(stmt).scalar_one_or_none()

    def get_by_canonical_name(self, canonical_name: str) -> Optional[Institution]:
        stmt = select(Institution).where(Institution.canonical_name == canonical_name.strip().lower())
        return self.db.execute(stmt).scalar_one_or_none()

    def get_by_official_domain(self, domain: str) -> Optional[Institution]:
        stmt = select(Institution).where(Institution.official_domain == domain.strip().lower())
        return self.db.execute(stmt).scalar_one_or_none()

    def get_by_join_code(self, join_code: str) -> Optional[Institution]:
        stmt = select(Institution).where(Institution.join_code == join_code.strip().upper())
        return self.db.execute(stmt).scalar_one_or_none()

    def create_institution(
        self,
        *,
        name: str,
        canonical_name: str,
        slug: str,
        inst_type: str,
        official_domain: Optional[str] = None,
        join_code: Optional[str] = None,
        verification_status: str = "pending",
        commit: bool = True,
    ) -> Institution:
        now = datetime.now(timezone.utc).isoformat()
        inst = Institution(
            name=name.strip(),
            canonical_name=canonical_name.strip().lower(),
            slug=slug.strip().lower(),
            official_domain=official_domain.strip().lower() if official_domain else None,
            inst_type=inst_type.strip().lower(),
            join_code=join_code.strip().upper() if join_code else None,
            verification_status=verification_status.strip().lower(),
            created_at=now,
            updated_at=now,
        )
        self.db.add(inst)
        if commit:
            self.db.commit()
            self.db.refresh(inst)
        else:
            self.db.flush()
        return inst

    def update_join_code(self, institution_id: int, join_code: str) -> Optional[Institution]:
        inst = self.get_by_id(institution_id)
        if not inst:
            return None
        inst.join_code = join_code.strip().upper()
        inst.updated_at = datetime.now(timezone.utc).isoformat()
        self.db.commit()
        self.db.refresh(inst)
        return inst

    # =========================================================================
    # Membership Operations
    # =========================================================================
    def get_membership(self, user_id: int, institution_id: int) -> Optional[InstitutionMembership]:
        stmt = select(InstitutionMembership).where(
            InstitutionMembership.user_id == user_id,
            InstitutionMembership.institution_id == institution_id,
        )
        return self.db.execute(stmt).scalar_one_or_none()

    def get_membership_by_id(self, membership_id: int) -> Optional[InstitutionMembership]:
        return self.db.get(InstitutionMembership, membership_id)

    def list_memberships_for_user(
        self, user_id: int, *, active_only: bool = False
    ) -> List[InstitutionMembership]:
        stmt = (
            select(InstitutionMembership)
            .where(InstitutionMembership.user_id == user_id)
            .order_by(InstitutionMembership.id.asc())
        )
        if active_only:
            stmt = stmt.where(InstitutionMembership.status == "active")
        return list(self.db.execute(stmt).scalars().all())

    def list_memberships_for_institution(self, institution_id: int) -> List[InstitutionMembership]:
        status_priority = case(
            (InstitutionMembership.status == "pending", 0),
            (InstitutionMembership.status == "active", 1),
            else_=2,
        )
        secondary_order = case(
            (InstitutionMembership.status == "pending", -InstitutionMembership.id),
            else_=InstitutionMembership.id,
        )
        stmt = (
            select(InstitutionMembership)
            .where(InstitutionMembership.institution_id == institution_id)
            .order_by(status_priority.asc(), secondary_order.asc())
        )
        return list(self.db.execute(stmt).scalars().all())

    def list_pending_memberships(self, institution_id: int) -> List[InstitutionMembership]:
        """List pending join requests for an institution ordered newest-first."""
        stmt = (
            select(InstitutionMembership)
            .where(
                InstitutionMembership.institution_id == institution_id,
                InstitutionMembership.status == "pending",
            )
            .order_by(InstitutionMembership.id.desc())
        )
        return list(self.db.execute(stmt).scalars().all())

    def count_pending_memberships(self, institution_id: int) -> int:
        """Count memberships awaiting admin approval for an institution."""
        stmt = select(func.count(InstitutionMembership.id)).where(
            InstitutionMembership.institution_id == institution_id,
            InstitutionMembership.status == "pending",
        )
        return int(self.db.execute(stmt).scalar() or 0)

    def count_active_admins(self, institution_id: int) -> int:
        stmt = select(InstitutionMembership).where(
            InstitutionMembership.institution_id == institution_id,
            InstitutionMembership.role == "institution_admin",
            InstitutionMembership.status == "active",
        )
        return len(self.db.execute(stmt).scalars().all())

    def create_membership(
        self,
        *,
        user_id: int,
        institution_id: int,
        role: str,
        status: str = "active",
        invited_by_user_id: Optional[int] = None,
        commit: bool = True,
    ) -> InstitutionMembership:
        now = datetime.now(timezone.utc).isoformat()
        membership = InstitutionMembership(
            user_id=user_id,
            institution_id=institution_id,
            role=role.strip().lower(),
            status=status.strip().lower(),
            invited_by_user_id=invited_by_user_id,
            created_at=now,
            updated_at=now,
        )
        self.db.add(membership)
        if commit:
            self.db.commit()
            self.db.refresh(membership)
        else:
            self.db.flush()
        return membership

    def delete_membership(self, membership: InstitutionMembership, *, commit: bool = True) -> None:
        self.db.delete(membership)
        if commit:
            self.db.commit()
        else:
            self.db.flush()

    def update_membership(
        self,
        membership: InstitutionMembership,
        *,
        role: Optional[str] = None,
        status: Optional[str] = None,
        commit: bool = True,
    ) -> InstitutionMembership:
        if role is not None:
            membership.role = role.strip().lower()
        if status is not None:
            membership.status = status.strip().lower()
        membership.updated_at = datetime.now(timezone.utc).isoformat()
        if commit:
            self.db.commit()
            self.db.refresh(membership)
        else:
            self.db.flush()
        return membership

    def delete_membership(self, membership: InstitutionMembership, *, commit: bool = True) -> None:
        self.db.delete(membership)
        if commit:
            self.db.commit()
        else:
            self.db.flush()

    # =========================================================================
    # Invitation Operations
    # =========================================================================
    def get_invite_by_token_hash(self, token_hash: str) -> Optional[InstitutionInvite]:
        stmt = select(InstitutionInvite).where(InstitutionInvite.token_hash == token_hash)
        return self.db.execute(stmt).scalar_one_or_none()

    def get_invite_by_org_and_email(
        self, institution_id: int, email: str
    ) -> Optional[InstitutionInvite]:
        stmt = select(InstitutionInvite).where(
            InstitutionInvite.institution_id == institution_id,
            InstitutionInvite.email == email.strip().lower(),
        )
        return self.db.execute(stmt).scalar_one_or_none()

    def list_invites_for_institution(self, institution_id: int) -> List[InstitutionInvite]:
        stmt = (
            select(InstitutionInvite)
            .where(InstitutionInvite.institution_id == institution_id)
            .order_by(InstitutionInvite.id.desc())
        )
        return list(self.db.execute(stmt).scalars().all())

    def upsert_invite(
        self,
        *,
        institution_id: int,
        email: str,
        intended_role: str,
        token_hash: str,
        invited_by_user_id: Optional[int],
        expires_at: str,
    ) -> InstitutionInvite:
        """
        Q06: Enforce one invite row per (institution_id, email) by rotating token and resetting acceptance on resend.
        """
        clean_email = email.strip().lower()
        existing = self.get_invite_by_org_and_email(institution_id, clean_email)
        now = datetime.now(timezone.utc).isoformat()
        if existing:
            existing.intended_role = intended_role.strip().lower()
            existing.token_hash = token_hash
            existing.invited_by_user_id = invited_by_user_id
            existing.expires_at = expires_at
            existing.accepted_at = None
            existing.created_at = now
            self.db.commit()
            self.db.refresh(existing)
            return existing

        invite = InstitutionInvite(
            institution_id=institution_id,
            email=clean_email,
            intended_role=intended_role.strip().lower(),
            token_hash=token_hash,
            invited_by_user_id=invited_by_user_id,
            expires_at=expires_at,
            accepted_at=None,
            created_at=now,
        )
        self.db.add(invite)
        self.db.commit()
        self.db.refresh(invite)
        return invite

    def mark_invite_accepted(self, invite: InstitutionInvite, *, commit: bool = True) -> InstitutionInvite:
        invite.accepted_at = datetime.now(timezone.utc).isoformat()
        if commit:
            self.db.commit()
            self.db.refresh(invite)
        else:
            self.db.flush()
        return invite
