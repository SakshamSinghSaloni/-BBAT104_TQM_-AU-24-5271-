"""
Authentication and identity service.
Handles password hashing (bcrypt), user registration, and credential validation.
"""

from __future__ import annotations

from typing import Optional
import bcrypt
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from backend.db_models import InstitutionMembership, User
from backend.models import MembershipSummary, UserCreate, UserProfileUpdate, UserResponse
from backend.repositories.institution_repo import InstitutionRepository
from backend.repositories.user_repo import UserRepository


def hash_password(password: str) -> str:
    """Hash a plaintext password using bcrypt."""
    pwd_bytes = password.encode("utf-8")
    salt = bcrypt.gensalt(rounds=12)
    return bcrypt.hashpw(pwd_bytes, salt).decode("utf-8")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a plaintext password against a bcrypt hash."""
    try:
        return bcrypt.checkpw(
            plain_password.encode("utf-8"),
            hashed_password.encode("utf-8"),
        )
    except Exception:
        return False


class AuthService:
    def __init__(self, db: Session):
        self.db = db
        self.repo = UserRepository(db)

    def register_user(self, data: UserCreate) -> User:
        """
        Register a new educator account with duplicate email validation
        and provision a 1-seat Solo Educator workspace for uniform tenant scoping.
        """
        email = data.email.strip().lower()

        # Check for existing account
        existing = self.repo.get_by_email(email)
        if existing:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"An account with email '{email}' already exists.",
            )

        password_hash = hash_password(data.password)
        user = self.repo.create(
            email=email,
            password_hash=password_hash,
            name=data.name.strip(),
            role="teacher",
        )
        # Lazy import avoids circular dependency with InstitutionService password helpers
        from backend.services.institution_service import InstitutionService

        InstitutionService(self.db).provision_solo_workspace(user)
        return user

    def build_user_response(
        self, user: User, active_institution_id: Optional[int] = None
    ) -> UserResponse:
        """Build a UserResponse enriched with multi-tenant workspace and membership context."""
        inst_repo = InstitutionRepository(self.db)
        memberships = inst_repo.list_memberships_for_user(user.id)

        active_mem: Optional[InstitutionMembership] = None
        if active_institution_id is not None:
            for mem in memberships:
                if mem.institution_id == active_institution_id:
                    active_mem = mem
                    break
        if active_mem is None:
            for mem in memberships:
                if mem.status == "active":
                    active_mem = mem
                    break
        if active_mem is None and memberships:
            active_mem = memberships[0]

        summaries = [
            MembershipSummary(
                id=m.id,
                institution_id=m.institution_id,
                institution_name=m.institution.name if m.institution else f"Institution #{m.institution_id}",
                institution_slug=m.institution.slug if m.institution else f"inst-{m.institution_id}",
                inst_type=m.institution.inst_type if m.institution else "school",
                role=m.role,
                status=m.status,
            )
            for m in memberships
        ]

        return UserResponse(
            id=user.id,
            email=user.email,
            name=user.name,
            role=user.role,
            platform_role=getattr(user, "platform_role", "user") or "user",
            login_count=getattr(user, "login_count", 0),
            active_institution_id=active_mem.institution_id if active_mem else None,
            active_institution_name=(
                active_mem.institution.name if active_mem and active_mem.institution else None
            ),
            active_role=active_mem.role if active_mem else None,
            active_membership_status=active_mem.status if active_mem else None,
            memberships=summaries,
            created_at=user.created_at,
        )

    def authenticate_user(self, email: str, password: str) -> User | None:
        """Verify user credentials; returns User object if valid, None otherwise."""
        user = self.repo.get_by_email(email.strip().lower())
        if not user:
            return None
        if not verify_password(password, user.password_hash):
            return None
        user.login_count = getattr(user, "login_count", 0) + 1
        self.db.commit()
        self.db.refresh(user)
        return user

    def get_user_by_id(self, user_id: int) -> User | None:
        """Retrieve user by ID."""
        return self.repo.get_by_id(user_id)

    def update_profile(self, user_id: int, data: UserProfileUpdate) -> User:
        """Update user display name with sanitization and Tier 2 validation."""
        name = data.name.strip()
        if not name:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Display name cannot be empty or whitespace only.",
            )
        user = self.repo.update_profile(user_id, name)
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found.",
            )
        # Keep any owned Solo workspace name synchronized so Super Admin/API never sees stale names
        solo_inst = InstitutionRepository(self.db).get_by_canonical_name(
            f"solo:{user.email.strip().lower()}"
        )
        if solo_inst is not None and solo_inst.inst_type == "solo":
            solo_inst.name = f"{name} (Solo)"
            self.db.commit()
        return user

    def change_password(self, user_id: int, current_pwd: str, new_pwd: str) -> bool:
        """Change user password after verifying current credentials."""
        user = self.repo.get_by_id(user_id)
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found.",
            )
        if not verify_password(current_pwd, user.password_hash):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Current password is incorrect.",
            )
        if len(new_pwd) < 6:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="New password must be at least 6 characters long.",
            )
        new_hash = hash_password(new_pwd)
        self.repo.update_password(user_id, new_hash)
        return True
