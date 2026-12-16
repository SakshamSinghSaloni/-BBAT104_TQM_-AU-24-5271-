"""
Authentication middleware, signed session cookies, and multi-tenant RBAC context resolution.
Uses itsdangerous URLSafeTimedSerializer to bind user_id and active institution_id in tamper-proof cookies.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, List, Optional
from fastapi import Depends, HTTPException, Request, Response, status
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer
from sqlalchemy.orm import Session

from backend.config import COOKIE_SECURE, SECRET_KEY, SESSION_COOKIE_NAME, ACCESS_TOKEN_EXPIRE_MINUTES
from backend.database import get_db
from backend.db_models import Institution, InstitutionMembership, User
from backend.repositories.institution_repo import InstitutionRepository
from backend.repositories.user_repo import UserRepository

_serializer = URLSafeTimedSerializer(SECRET_KEY, salt="quiz-web-session")
_cbt_serializer = URLSafeTimedSerializer(SECRET_KEY, salt="quiz-cbt-candidate-session")
CBT_COOKIE_NAME = "quizzup_cbt_session"
_COOKIE_MAX_AGE = ACCESS_TOKEN_EXPIRE_MINUTES * 60  # in seconds

EDUCATOR_ROLES = frozenset({"institution_admin", "instructor", "exam_controller"})


@dataclass
class TenantContext:
    """Resolved authentication + active institution workspace context for the current request."""

    user: User
    active_membership: Optional[InstitutionMembership] = None
    institution: Optional[Institution] = None
    memberships: List[InstitutionMembership] = field(default_factory=list)
    active_plan: Optional[Any] = None
    allow_cbt_mode: bool = False
    allow_proctoring: bool = False
    pending_member_count: int = 0

    def __post_init__(self) -> None:
        if self.active_plan is not None:
            self.allow_cbt_mode = bool(self.active_plan.allow_cbt_mode)
            self.allow_proctoring = bool(self.active_plan.allow_proctoring)

    @property
    def is_solo(self) -> bool:
        return bool(self.institution and self.institution.inst_type == "solo")

    @property
    def workspace_badge_label(self) -> Optional[str]:
        """Return clean navbar badge label: account type ('Solo') or org name for institutions."""
        if self.institution is None:
            return None
        if self.institution.inst_type == "solo":
            return "Solo"
        return self.institution.name

    @property
    def plan_code(self) -> str:
        if self.active_plan is not None:
            return str(self.active_plan.code)
        return "solo" if self.is_solo else "free_trial"

    @property
    def plan_name(self) -> str:
        if self.active_plan is not None:
            return str(self.active_plan.name)
        return "Solo Educator" if self.is_solo else "Free Trial"

    @property
    def institution_id(self) -> Optional[int]:
        return self.active_membership.institution_id if self.active_membership else None

    @property
    def role(self) -> Optional[str]:
        return self.active_membership.role if self.active_membership else None

    @property
    def membership_status(self) -> Optional[str]:
        return self.active_membership.status if self.active_membership else None

    @property
    def is_active_member(self) -> bool:
        return bool(self.active_membership and self.active_membership.status == "active")


def create_session_token(user_id: int, institution_id: Optional[int] = None) -> str:
    """Issue a signed session token binding user_id and optional active institution_id."""
    payload = {"user_id": user_id}
    if institution_id is not None:
        payload["institution_id"] = institution_id
    return _serializer.dumps(payload)


def verify_session_payload(token: str) -> Optional[dict]:
    """Verify and unpack a signed session token payload; returns dict or None if invalid/expired."""
    try:
        data = _serializer.loads(token, max_age=_COOKIE_MAX_AGE)
        if not isinstance(data, dict) or data.get("user_id") is None:
            return None
        return data
    except (BadSignature, SignatureExpired, Exception):
        return None


def verify_session_token(token: str) -> Optional[int]:
    """Verify and unpack a session token; returns user_id or None if invalid/expired."""
    data = verify_session_payload(token)
    return data.get("user_id") if data else None


def set_session_cookie(
    response: Response, user_id: int, institution_id: Optional[int] = None
) -> None:
    """Set signed HTTP-only session cookie on the outgoing response."""
    token = create_session_token(user_id, institution_id=institution_id)
    response.set_cookie(
        key=SESSION_COOKIE_NAME,
        value=token,
        max_age=_COOKIE_MAX_AGE,
        httponly=True,
        samesite="lax",
        secure=COOKIE_SECURE,
    )


def clear_session_cookie(response: Response) -> None:
    """Delete session cookie to log out user."""
    response.delete_cookie(
        key=SESSION_COOKIE_NAME,
        path="/",
        httponly=True,
        samesite="lax",
    )


def _extract_token(request: Request) -> Optional[str]:
    token = request.cookies.get(SESSION_COOKIE_NAME)
    if not token:
        auth_header = request.headers.get("Authorization")
        if auth_header and auth_header.startswith("Bearer "):
            token = auth_header[7:].strip()
    return token or None


def get_tenant_context_optional(
    request: Request,
    db: Session = Depends(get_db),
) -> Optional[TenantContext]:
    """Resolve authenticated User and active InstitutionMembership if present; else None."""
    token = _extract_token(request)
    if not token:
        return None

    payload = verify_session_payload(token)
    if not payload:
        return None

    user = UserRepository(db).get_by_id(payload["user_id"])
    if not user:
        return None

    inst_repo = InstitutionRepository(db)
    memberships = inst_repo.list_memberships_for_user(user.id)
    requested_inst_id = payload.get("institution_id")

    active_mem: Optional[InstitutionMembership] = None
    if requested_inst_id is not None:
        for mem in memberships:
            if mem.institution_id == requested_inst_id:
                active_mem = mem
                break
    if active_mem is None:
        for mem in memberships:
            if mem.status == "active":
                active_mem = mem
                break
    if active_mem is None and memberships:
        active_mem = memberships[0]

    inst = active_mem.institution if active_mem else None
    active_plan = None
    if inst is not None:
        from backend.repositories.subscription_repo import SubscriptionRepository

        sub_repo = SubscriptionRepository(db)
        sub = sub_repo.get_subscription_by_institution(inst.id)
        if sub is not None and sub.plan is not None:
            active_plan = sub.plan
        else:
            fallback_code = "solo" if inst.inst_type == "solo" else "free_trial"
            active_plan = sub_repo.get_plan_by_code(fallback_code)
    pending_member_count = 0
    if (
        inst is not None
        and inst.inst_type != "solo"
        and active_mem is not None
        and active_mem.status == "active"
        and active_mem.role == "institution_admin"
    ):
        pending_member_count = inst_repo.count_pending_memberships(inst.id)

    return TenantContext(
        user=user,
        active_membership=active_mem,
        institution=inst,
        memberships=memberships,
        active_plan=active_plan,
        pending_member_count=pending_member_count,
    )


def get_tenant_context(
    ctx: Optional[TenantContext] = Depends(get_tenant_context_optional),
) -> TenantContext:
    """Mandatory dependency returning the authenticated user's TenantContext or 401."""
    if ctx is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required. Please log in.",
            headers={"WWW-Authenticate": "Cookie"},
        )
    return ctx


def get_current_user_optional(
    ctx: Optional[TenantContext] = Depends(get_tenant_context_optional),
) -> Optional[User]:
    """Retrieve the logged-in User if session cookie is present and valid; else None."""
    return ctx.user if ctx else None


def get_current_user(
    user: Optional[User] = Depends(get_current_user_optional),
) -> User:
    """
    Mandatory dependency for protected routes.
    Raises HTTP 401 for API requests if unauthenticated.
    """
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required. Please log in.",
            headers={"WWW-Authenticate": "Cookie"},
        )
    return user


def assert_active_role(ctx: TenantContext, allowed_roles: frozenset[str] | set[str] | tuple[str, ...]) -> None:
    """Validate that the context holds an active membership in one of the allowed roles."""
    if not ctx.active_membership:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No institution workspace membership found for this account.",
        )
    if ctx.active_membership.status != "active":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Your workspace membership status is '{ctx.active_membership.status}'. Approval by an Institution Admin is required.",
        )
    if ctx.active_membership.role not in allowed_roles:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Role '{ctx.active_membership.role}' does not have permission for this action.",
        )


def require_roles(*allowed_roles: str) -> Callable[[TenantContext], TenantContext]:
    """FastAPI dependency factory enforcing active tenant membership and role allow-list."""
    allowed = frozenset(allowed_roles)

    def _dependency(ctx: TenantContext = Depends(get_tenant_context)) -> TenantContext:
        assert_active_role(ctx, allowed)
        return ctx

    return _dependency


def require_super_admin(ctx: TenantContext = Depends(get_tenant_context)) -> TenantContext:
    """FastAPI dependency enforcing platform-wide Super Software Admin authority."""
    if getattr(ctx.user, "platform_role", "user") != "super_admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Platform Super Admin privileges required.",
        )
    return ctx


def create_cbt_session_token(session_code: str, admit_code: str, registration_id: int) -> str:
    """Issue signed candidate session token binding verified CBT session_code + admit_code."""
    return _cbt_serializer.dumps({
        "session_code": session_code.strip().upper(),
        "admit_code": admit_code.strip().upper(),
        "registration_id": registration_id,
    })


def verify_cbt_session_token(token: str) -> Optional[dict]:
    """Verify and unpack a signed candidate CBT token; returns payload or None."""
    try:
        data = _cbt_serializer.loads(token, max_age=86400)
        if isinstance(data, dict) and data.get("admit_code") and data.get("session_code"):
            return data
        return None
    except (BadSignature, SignatureExpired, Exception):
        return None


def assert_plan_entitled(ctx: TenantContext, feature: str) -> None:
    """Enforce commercial plan feature entitlement (HTTP 402 Payment Required) for CBT/proctoring."""
    normalized = (feature or "").strip().lower()
    if normalized == "cbt":
        if not ctx.allow_cbt_mode:
            raise HTTPException(
                status_code=status.HTTP_402_PAYMENT_REQUIRED,
                detail=(
                    f"Real CBT mode is not included in your current plan ('{ctx.plan_name}'). "
                    "Upgrade to Institutional Pro or Enterprise to unlock Real CBT assessments."
                ),
            )
    elif normalized in ("proctor", "proctoring"):
        if not ctx.allow_proctoring:
            raise HTTPException(
                status_code=status.HTTP_402_PAYMENT_REQUIRED,
                detail=(
                    f"Live Proctoring is not included in your current plan ('{ctx.plan_name}'). "
                    "Upgrade to Institutional Pro or Enterprise to unlock the Proctor Console."
                ),
            )
    else:
        raise ValueError(f"Unsupported entitlement feature: {feature}")


def require_entitled_roles(feature: str, *allowed_roles: str):
    """FastAPI dependency enforcing auth, active role membership (403), and plan entitlement (402)."""
    role_dep = require_roles(*allowed_roles)

    def _dependency(ctx: TenantContext = Depends(role_dep)) -> TenantContext:
        assert_plan_entitled(ctx, feature)
        return ctx

    return _dependency


def set_cbt_session_cookie(
    response: Response, session_code: str, admit_code: str, registration_id: int
) -> None:
    """Set HTTP-only signed cookie identifying the verified CBT exam candidate."""
    token = create_cbt_session_token(session_code, admit_code, registration_id)
    response.set_cookie(
        key=CBT_COOKIE_NAME,
        value=token,
        max_age=86400,
        httponly=True,
        samesite="lax",
        secure=COOKIE_SECURE,
    )


def resolve_admit_code_from_request(
    request: Request,
    *,
    session_code: Optional[str] = None,
    explicit_admit_code: Optional[str] = None,
) -> Optional[str]:
    """Extract normalized CBT admit_code from explicit value, header, query, or signed cookie."""
    if explicit_admit_code and explicit_admit_code.strip():
        return explicit_admit_code.strip().upper()
    header_code = request.headers.get("X-Admit-Code")
    if header_code and header_code.strip():
        return header_code.strip().upper()
    query_code = request.query_params.get("admit_code")
    if query_code and query_code.strip():
        return query_code.strip().upper()
    raw_cookie = request.cookies.get(CBT_COOKIE_NAME)
    if raw_cookie:
        payload = verify_cbt_session_token(raw_cookie)
        if payload:
            cookie_session = str(payload.get("session_code", "")).strip().upper()
            if session_code is None or cookie_session == session_code.strip().upper():
                return str(payload["admit_code"]).strip().upper()
    return None

