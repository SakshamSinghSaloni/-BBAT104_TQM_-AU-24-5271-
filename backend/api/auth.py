"""
REST API endpoints for Teacher/Educator Authentication & Workspace Context Switching.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.middleware.auth import (
    TenantContext,
    clear_session_cookie,
    get_tenant_context,
    set_session_cookie,
)
from backend.models import (
    UserCreate,
    UserLogin,
    UserPasswordChange,
    UserProfileUpdate,
    UserResponse,
    WorkspaceSwitchRequest,
)
from backend.services.auth_service import AuthService
from backend.services.institution_service import InstitutionService

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def register(payload: UserCreate, response: Response, db: Session = Depends(get_db)):
    """
    Register a new educator account (Solo Educator 1-seat workspace).
    Enforces unique email verification and binds active workspace into session cookie.
    """
    service = AuthService(db)
    user = service.register_user(payload)
    user_resp = service.build_user_response(user)
    set_session_cookie(response, user.id, institution_id=user_resp.active_institution_id)
    return user_resp


@router.post("/login", response_model=UserResponse)
def login(payload: UserLogin, response: Response, db: Session = Depends(get_db)):
    """
    Log into an educator/staff account using email and password.
    Sets signed HTTP-only session cookie with user_id and resolved active institution_id.
    """
    service = AuthService(db)
    user = service.authenticate_user(payload.email, payload.password)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )
    user_resp = service.build_user_response(user)
    set_session_cookie(response, user.id, institution_id=user_resp.active_institution_id)
    return user_resp


@router.post("/logout")
def logout(response: Response):
    """Clear session cookie and log out."""
    clear_session_cookie(response)
    return {"message": "Successfully logged out."}


@router.get("/me", response_model=UserResponse)
def get_me(ctx: TenantContext = Depends(get_tenant_context), db: Session = Depends(get_db)):
    """Retrieve currently authenticated user profile and active institution workspace."""
    return AuthService(db).build_user_response(ctx.user, active_institution_id=ctx.institution_id)


@router.post("/switch-workspace", response_model=UserResponse)
def switch_workspace(
    payload: WorkspaceSwitchRequest,
    response: Response,
    ctx: TenantContext = Depends(get_tenant_context),
    db: Session = Depends(get_db),
):
    """Switch active institution context for multi-organization members and re-sign cookie."""
    inst_service = InstitutionService(db)
    target = inst_service.repo.get_membership(ctx.user.id, payload.institution_id)
    if not target or target.status != "active":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have an active membership in the requested institution.",
        )
    set_session_cookie(response, ctx.user.id, institution_id=target.institution_id)
    return AuthService(db).build_user_response(ctx.user, active_institution_id=target.institution_id)


@router.put("/profile", response_model=UserResponse)
def update_profile(
    payload: UserProfileUpdate,
    ctx: TenantContext = Depends(get_tenant_context),
    db: Session = Depends(get_db),
):
    """
    Update authenticated user's display name.
    Applies whitespace trimming and validation.
    """
    service = AuthService(db)
    updated_user = service.update_profile(ctx.user.id, payload)
    return service.build_user_response(updated_user, active_institution_id=ctx.institution_id)


@router.put("/change-password")
def change_password(
    payload: UserPasswordChange,
    ctx: TenantContext = Depends(get_tenant_context),
    db: Session = Depends(get_db),
):
    """
    Change authenticated user's account password.
    Requires verification of current password.
    """
    service = AuthService(db)
    service.change_password(ctx.user.id, payload.current_password, payload.new_password)
    return {"message": "Password updated successfully."}
