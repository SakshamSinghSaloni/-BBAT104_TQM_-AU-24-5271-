"""
Domain service for Multi-Institutional Onboarding, Solo Workspaces, Invitations, and Membership RBAC.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
import hashlib
import secrets
from typing import Any, Dict, List, Optional, Tuple

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from backend.db_models import Institution, InstitutionInvite, InstitutionMembership, User
from backend.models import (
    AcceptInviteRequest,
    CONSUMER_EMAIL_DOMAINS,
    InstitutionRegisterRequest,
    JoinByCodeRequest,
    canonicalize_institution_name,
    slugify_institution,
)
from backend.repositories.institution_repo import InstitutionRepository
from backend.repositories.user_repo import UserRepository
from backend.services.auth_service import hash_password, verify_password
from backend.services.quota_service import PlanQuotaService


def _hash_token(raw_token: str) -> str:
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def _generate_join_code() -> str:
    charset = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
    return "".join(secrets.choice(charset) for _ in range(8))


class InstitutionService:
    def __init__(self, db: Session):
        self.db = db
        self.repo = InstitutionRepository(db)
        self.user_repo = UserRepository(db)

    def _unique_slug(self, base_name: str) -> str:
        base = slugify_institution(base_name)
        candidate = base
        counter = 1
        while self.repo.get_by_slug(candidate):
            counter += 1
            candidate = f"{base[:90]}-{counter}"
        return candidate

    def _unique_join_code(self) -> str:
        for _ in range(15):
            code = _generate_join_code()
            if not self.repo.get_by_join_code(code):
                return code
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to generate a unique institution join code.",
        )

    def register_institution(
        self, payload: InstitutionRegisterRequest
    ) -> Tuple[Institution, User, InstitutionMembership]:
        """
        Atomically provision a new Institution and its initial Institution Admin User.
        Enforces Q06 canonical org uniqueness, email uniqueness, and domain deduplication.
        """
        clean_name = " ".join(payload.institution_name.split())
        canonical = canonicalize_institution_name(clean_name)
        if not canonical or len(canonical) < 2:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Institution name must contain alphanumeric characters.",
            )

        existing_org = self.repo.get_by_canonical_name(canonical)
        if existing_org:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    f"An institution matching '{existing_org.name}' is already registered. "
                    "Please request an invite or use its Join Code instead of creating a duplicate organization."
                ),
            )

        if payload.official_domain:
            domain_org = self.repo.get_by_official_domain(payload.official_domain)
            if domain_org:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=(
                        f"Domain '{payload.official_domain}' is already registered to '{domain_org.name}'. "
                        "Request an invite or join that existing institution."
                    ),
                )

        admin_email = payload.admin_email.strip().lower()
        if self.user_repo.get_by_email(admin_email):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"An account with email '{admin_email}' already exists.",
            )

        now = datetime.now(timezone.utc).isoformat()
        slug = self._unique_slug(clean_name)
        join_code = self._unique_join_code()

        try:
            inst = self.repo.create_institution(
                name=clean_name,
                canonical_name=canonical,
                slug=slug,
                inst_type=payload.inst_type,
                official_domain=payload.official_domain,
                join_code=join_code,
                verification_status="pending",
                commit=False,
            )
            user = User(
                email=admin_email,
                password_hash=hash_password(payload.password),
                name=payload.admin_name.strip(),
                role="teacher",
                platform_role="user",
                login_count=0,
                created_at=now,
            )
            self.db.add(user)
            self.db.flush()

            membership = self.repo.create_membership(
                user_id=user.id,
                institution_id=inst.id,
                role="institution_admin",
                status="active",
                commit=False,
            )
            self.db.commit()
            self.db.refresh(inst)
            self.db.refresh(user)
            self.db.refresh(membership)
            PlanQuotaService(self.db).ensure_institution_subscription(inst)
            return inst, user, membership
        except Exception:
            self.db.rollback()
            raise

    def provision_solo_workspace(self, user: User) -> Tuple[Institution, InstitutionMembership]:
        """Provision a single-seat Solo Educator institution tenant for an educator user."""
        canonical = f"solo:{user.email.strip().lower()}"
        existing = self.repo.get_by_canonical_name(canonical)
        if existing:
            membership = self.repo.get_membership(user.id, existing.id)
            if membership:
                return existing, membership
            membership = self.repo.create_membership(
                user_id=user.id,
                institution_id=existing.id,
                role="institution_admin",
                status="active",
            )
            return existing, membership

        display_name = f"{user.name.strip()} (Solo)"
        slug = self._unique_slug(f"solo-{user.id}-{user.name}")
        inst = self.repo.create_institution(
            name=display_name,
            canonical_name=canonical,
            slug=slug,
            inst_type="solo",
            official_domain=None,
            join_code=None,
            verification_status="verified",
            commit=False,
        )
        membership = self.repo.create_membership(
            user_id=user.id,
            institution_id=inst.id,
            role="institution_admin",
            status="active",
            commit=False,
        )
        self.db.commit()
        self.db.refresh(inst)
        self.db.refresh(membership)
        PlanQuotaService(self.db).ensure_institution_subscription(inst)
        return inst, membership

    def suggest_org_by_email(self, email: str) -> Optional[Institution]:
        """Check whether an email's institutional domain matches an existing organization."""
        clean = (email or "").strip().lower()
        if "@" not in clean:
            return None
        domain = clean.split("@", 1)[1]
        if domain in CONSUMER_EMAIL_DOMAINS:
            return None
        return self.repo.get_by_official_domain(domain)

    # =========================================================================
    # Invite & Join-By-Code Workflows
    # =========================================================================
    def create_invite(
        self,
        *,
        institution_id: int,
        email: str,
        intended_role: str,
        invited_by: User,
    ) -> Dict[str, Any]:
        """Create or rotate an active staff/candidate invitation for an institution."""
        inst = self.repo.get_by_id(institution_id)
        if not inst:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Institution not found.")
        if inst.inst_type == "solo":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Solo workspaces do not support multi-member invites. Register as an Institution to invite members.",
            )

        clean_email = email.strip().lower()
        existing_user = self.user_repo.get_by_email(clean_email)
        if existing_user:
            existing_mem = self.repo.get_membership(existing_user.id, institution_id)
            if existing_mem and existing_mem.status == "active":
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=f"User '{clean_email}' is already an active member of '{inst.name}'.",
                )

        existing_invite = self.repo.get_invite_by_org_and_email(institution_id, clean_email)
        is_rotation = existing_invite is not None and existing_invite.accepted_at is None
        PlanQuotaService(self.db).assert_can_add_staff_seat(
            institution_id, intended_role, is_rotation=is_rotation
        )

        raw_token = secrets.token_urlsafe(32)
        token_hash = _hash_token(raw_token)
        expires_at = (datetime.now(timezone.utc) + timedelta(hours=72)).isoformat()

        invite = self.repo.upsert_invite(
            institution_id=institution_id,
            email=clean_email,
            intended_role=intended_role,
            token_hash=token_hash,
            invited_by_user_id=invited_by.id,
            expires_at=expires_at,
        )
        return {
            "invite": invite,
            "raw_token": raw_token,
            "institution": inst,
        }

    def validate_invite_token(self, raw_token: str) -> Tuple[InstitutionInvite, Institution]:
        token_hash = _hash_token((raw_token or "").strip())
        invite = self.repo.get_invite_by_token_hash(token_hash)
        if not invite:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Invalid invitation token.")
        if invite.accepted_at is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="This invitation has already been accepted.",
            )
        expires_dt = datetime.fromisoformat(invite.expires_at)
        if expires_dt < datetime.now(timezone.utc):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="This invitation link has expired. Ask your Institution Admin to resend it.",
            )
        inst = self.repo.get_by_id(invite.institution_id)
        if not inst:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Institution no longer exists.")
        return invite, inst

    def accept_invite(
        self,
        payload: AcceptInviteRequest,
        *,
        current_user: Optional[User] = None,
    ) -> Tuple[User, Institution, InstitutionMembership]:
        """Accept an institution invite for either a brand-new user or an existing multi-org user."""
        invite, inst = self.validate_invite_token(payload.token)
        target_email = invite.email.strip().lower()
        existing_user = self.user_repo.get_by_email(target_email)

        if current_user is not None:
            if current_user.email.strip().lower() != target_email:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail=(
                        f"You are currently signed in as '{current_user.email}', but this invite is for '{target_email}'. "
                        "Log out first or sign in with the invited email."
                    ),
                )
            user = current_user
        elif existing_user is not None:
            if not payload.password or not verify_password(payload.password, existing_user.password_hash):
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="An account already exists for this email. Enter your current password to accept the invite.",
                )
            user = existing_user
        else:
            if not payload.name or not payload.name.strip():
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail="Full name is required to create your account.",
                )
            if not payload.password or len(payload.password) < 6:
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail="Password must be at least 6 characters long.",
                )
            now = datetime.now(timezone.utc).isoformat()
            user = User(
                email=target_email,
                password_hash=hash_password(payload.password),
                name=payload.name.strip(),
                role="teacher",
                platform_role="user",
                login_count=0,
                created_at=now,
            )
            self.db.add(user)
            self.db.flush()

        existing_mem = self.repo.get_membership(user.id, inst.id)
        if existing_mem:
            membership = self.repo.update_membership(
                existing_mem,
                role=invite.intended_role,
                status="active",
                commit=False,
            )
        else:
            membership = self.repo.create_membership(
                user_id=user.id,
                institution_id=inst.id,
                role=invite.intended_role,
                status="active",
                invited_by_user_id=invite.invited_by_user_id,
                commit=False,
            )

        self.repo.mark_invite_accepted(invite, commit=False)
        self.db.commit()
        self.db.refresh(user)
        self.db.refresh(membership)
        return user, inst, membership

    def join_by_code(
        self,
        payload: JoinByCodeRequest,
        *,
        current_user: Optional[User] = None,
    ) -> Tuple[User, Institution, InstitutionMembership]:
        """Request to join an existing organization using its Join Code (enters Admin approval queue)."""
        inst = self.repo.get_by_join_code(payload.join_code)
        if not inst or inst.inst_type == "solo":
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Invalid institution join code.",
            )

        PlanQuotaService(self.db).assert_can_add_staff_seat(inst.id, "instructor")

        if current_user is not None:
            user = current_user
        else:
            if not payload.email:
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail="Email address is required.",
                )
            clean_email = payload.email.strip().lower()
            existing_user = self.user_repo.get_by_email(clean_email)
            if existing_user is not None:
                if not payload.password or not verify_password(payload.password, existing_user.password_hash):
                    raise HTTPException(
                        status_code=status.HTTP_401_UNAUTHORIZED,
                        detail="An account already exists for this email. Enter your current password to request membership.",
                    )
                user = existing_user
            else:
                if not payload.name or not payload.name.strip():
                    raise HTTPException(
                        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                        detail="Full name is required.",
                    )
                if not payload.password or len(payload.password) < 6:
                    raise HTTPException(
                        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                        detail="Password must be at least 6 characters long.",
                    )
                now = datetime.now(timezone.utc).isoformat()
                user = User(
                    email=clean_email,
                    password_hash=hash_password(payload.password),
                    name=payload.name.strip(),
                    role="teacher",
                    platform_role="user",
                    login_count=0,
                    created_at=now,
                )
                self.db.add(user)
                self.db.flush()

        existing_mem = self.repo.get_membership(user.id, inst.id)
        if existing_mem:
            if existing_mem.status in ("active", "pending"):
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=f"You already have a '{existing_mem.status}' membership in '{inst.name}'.",
                )
            membership = self.repo.update_membership(
                existing_mem,
                role="instructor",
                status="pending",
                commit=False,
            )
        else:
            membership = self.repo.create_membership(
                user_id=user.id,
                institution_id=inst.id,
                role="instructor",
                status="pending",
                commit=False,
            )

        self.db.commit()
        self.db.refresh(user)
        self.db.refresh(membership)
        return user, inst, membership

    # =========================================================================
    # Member Administration (Institution Admin Only)
    # =========================================================================
    def list_members_and_invites(self, institution_id: int) -> Dict[str, Any]:
        inst = self.repo.get_by_id(institution_id)
        if not inst:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Institution not found.")
        memberships = self.repo.list_memberships_for_institution(institution_id)
        invites = self.repo.list_invites_for_institution(institution_id)
        pending_count = sum(1 for m in memberships if m.status == "pending")
        return {
            "institution": inst,
            "memberships": memberships,
            "invites": invites,
            "pending_count": pending_count,
        }

    def get_pending_summary(self, institution_id: int) -> Dict[str, Any]:
        """Return pending approval count and newest pending applicant metadata for admin alerts."""
        pending = self.repo.list_pending_memberships(institution_id)
        latest = pending[0] if pending else None
        return {
            "pending_count": len(pending),
            "latest_pending": (
                {
                    "id": latest.id,
                    "user_id": latest.user_id,
                    "name": latest.user.name if latest.user else f"User #{latest.user_id}",
                    "email": latest.user.email if latest.user else "",
                    "role": latest.role,
                    "created_at": latest.created_at,
                }
                if latest is not None
                else None
            ),
        }

    def review_membership(
        self,
        *,
        institution_id: int,
        membership_id: int,
        new_role: Optional[str] = None,
        new_status: Optional[str] = None,
    ) -> InstitutionMembership:
        membership = self.repo.get_membership_by_id(membership_id)
        if not membership or membership.institution_id != institution_id:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Membership record not found in this institution.",
            )

        # Protect the last active Institution Admin from accidental self-lockout/demotion
        removing_admin_role = (
            membership.role == "institution_admin"
            and membership.status == "active"
            and (
                (new_role is not None and new_role != "institution_admin")
                or (new_status is not None and new_status != "active")
            )
        )
        if removing_admin_role and self.repo.count_active_admins(institution_id) <= 1:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Cannot demote or suspend the sole active Institution Admin.",
            )

        from backend.repositories.subscription_repo import STAFF_SEAT_ROLES

        becoming_active = new_status == "active" and membership.status not in ("active", "pending")
        becoming_staff = (
            new_role in STAFF_SEAT_ROLES and membership.role not in STAFF_SEAT_ROLES
        )
        if becoming_active or becoming_staff:
            PlanQuotaService(self.db).assert_can_add_staff_seat(
                institution_id, new_role or membership.role
            )

        return self.repo.update_membership(membership, role=new_role, status=new_status)

    def remove_membership(self, *, institution_id: int, membership_id: int) -> None:
        """Remove a non-active (suspended or rejected) membership row from an institution."""
        membership = self.repo.get_membership_by_id(membership_id)
        if not membership or membership.institution_id != institution_id:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Membership record not found in this institution.",
            )
        if membership.status == "active":
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Suspend an active member before removing them from the institution.",
            )
        self.repo.delete_membership(membership)

    def rotate_join_code(self, institution_id: int) -> Institution:
        inst = self.repo.get_by_id(institution_id)
        if not inst:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Institution not found.")
        if inst.inst_type == "solo":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Solo workspaces do not use join codes.",
            )
        new_code = self._unique_join_code()
        updated = self.repo.update_join_code(institution_id, new_code)
        assert updated is not None
        return updated

    def resolve_active_membership(
        self, user: User, requested_institution_id: Optional[int] = None
    ) -> Optional[InstitutionMembership]:
        """Resolve a user's active membership for cookie/token binding or context checks."""
        memberships = self.repo.list_memberships_for_user(user.id)
        if requested_institution_id is not None:
            for mem in memberships:
                if mem.institution_id == requested_institution_id:
                    return mem
        for mem in memberships:
            if mem.status == "active":
                return mem
        return memberships[0] if memberships else None
