"""
Pydantic schemas and data validation models for the Online Quiz System.

Enforces:
- Input sanitization, bounds checking, and data validation
- Structural MCQ consistency checks before data reaches the storage layer.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
import re
from typing import Any, List, Literal, Optional, Union
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from backend.services.grading_service import (
    MAX_QUESTION_TOPIC_LENGTH,
    MAX_SHORT_ANSWER_ALIASES,
    normalize_accepted_answers,
    normalize_answer_text,
    normalize_question_topic,
)
from backend.utils.money import format_currency


# Supported question types & quiz delivery modes
QuestionType = Literal["mcq", "true_false", "short_answer"]
QuizMode = Literal["learning", "class_test", "cbt"]
DEFAULT_QUIZ_MODE: QuizMode = "class_test"

# Multi-Institutional SaaS & RBAC constants
OrgRegistrationType = Literal["school", "university", "coaching", "corporate"]
InstitutionType = Literal["school", "university", "coaching", "corporate", "solo"]
MembershipRole = Literal["institution_admin", "instructor", "exam_controller", "proctor", "cbt_candidate"]
MembershipStatus = Literal["pending", "active", "suspended", "rejected"]
StaffManageableRole = Literal["institution_admin", "instructor", "exam_controller", "proctor", "cbt_candidate"]

CONSUMER_EMAIL_DOMAINS = frozenset({
    "gmail.com",
    "yahoo.com",
    "yahoo.co.in",
    "outlook.com",
    "hotmail.com",
    "live.com",
    "icloud.com",
    "aol.com",
    "proton.me",
    "protonmail.com",
})


def canonicalize_institution_name(name: str) -> str:
    """Normalize institution names case-insensitively and strip punctuation to catch near-duplicate tenants."""
    cleaned = re.sub(r"[^a-z0-9\s]", " ", (name or "").lower())
    return " ".join(cleaned.split())


def slugify_institution(name: str) -> str:
    """Generate a clean lowercase hyphenated slug from an institution name."""
    slug = re.sub(r"[^a-z0-9]+", "-", (name or "").lower()).strip("-")
    return slug[:100] or "institution"


def normalize_official_domain(domain: Optional[str]) -> Optional[str]:
    """Normalize an optional official institution domain and reject free consumer domains."""
    if domain is None:
        return None
    cleaned = domain.strip().lower()
    if not cleaned:
        return None
    cleaned = re.sub(r"^https?://", "", cleaned)
    cleaned = cleaned.split("/")[0].split(":")[0].strip()
    if cleaned.startswith("www."):
        cleaned = cleaned[4:]
    if not cleaned or "." not in cleaned or " " in cleaned:
        raise ValueError("Invalid official domain format (e.g. university.edu).")
    if cleaned in CONSUMER_EMAIL_DOMAINS:
        raise ValueError(
            f"Public email domain '{cleaned}' cannot be registered as an institutional domain."
        )
    return cleaned


def normalize_quiz_mode(
    value: Optional[str], *, default: Optional[str] = DEFAULT_QUIZ_MODE
) -> Optional[str]:
    """Canonicalize quiz mode strings, aliasing legacy 'assessment' to 'class_test'."""
    if value is None:
        return default
    cleaned = str(value).strip().lower()
    if not cleaned:
        return default
    if cleaned == "assessment":
        return "class_test"
    return cleaned


# ==========================================
# QUIZ SCHEMAS
# ==========================================

class QuizCreate(BaseModel):
    """Payload for creating a new quiz."""
    title: str = Field(..., max_length=200, description="Title of the quiz")
    description: Optional[str] = Field(None, max_length=1000, description="Optional description")
    mode: QuizMode = Field(
        default=DEFAULT_QUIZ_MODE,
        description="Delivery mode: class_test, learning, or cbt (legacy 'assessment' aliases to 'class_test')",
    )
    creator_id: Optional[int] = Field(None, description="Optional ID of instructor who created this quiz")
    institution_id: Optional[int] = Field(None, description="Optional owning institution ID")

    @field_validator("mode", mode="before")
    @classmethod
    def validate_mode(cls, v: Any) -> str:
        normalized = normalize_quiz_mode(v, default=DEFAULT_QUIZ_MODE)
        return normalized  # type: ignore[return-value]

    @field_validator("title")
    @classmethod
    def validate_title(cls, v: str) -> str:
        cleaned = " ".join(v.split())
        if not cleaned:
            raise ValueError("Quiz title cannot be empty or whitespace only.")
        return cleaned

    @field_validator("description")
    @classmethod
    def validate_description(cls, v: Optional[str]) -> Optional[str]:
        if v is not None:
            cleaned = v.strip()
            return cleaned if cleaned else None
        return None


class QuizUpdate(BaseModel):
    """Payload for modifying an existing quiz."""
    title: Optional[str] = Field(None, max_length=200)
    description: Optional[str] = Field(None, max_length=1000)
    mode: Optional[QuizMode] = Field(
        None,
        description="Delivery mode: class_test, learning, or cbt (legacy 'assessment' aliases to 'class_test')",
    )

    @field_validator("mode", mode="before")
    @classmethod
    def validate_mode(cls, v: Any) -> Optional[str]:
        if v is None:
            return None
        cleaned = normalize_quiz_mode(v, default=None)
        return cleaned if cleaned is not None else ""

    @field_validator("title")
    @classmethod
    def validate_title(cls, v: Optional[str]) -> Optional[str]:
        if v is not None:
            cleaned = " ".join(v.split())
            if not cleaned:
                raise ValueError("Quiz title cannot be empty or whitespace only.")
            return cleaned
        return None


class QuizResponse(BaseModel):
    """Quiz representation returned to clients."""
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    description: Optional[str] = None
    mode: str = DEFAULT_QUIZ_MODE
    institution_id: Optional[int] = None
    creator_id: Optional[int] = None
    question_count: int = 0
    created_at: str
    updated_at: str


# ==========================================
# QUESTION SCHEMAS
# ==========================================

class QuestionCreate(BaseModel):
    """Payload for creating a question."""
    question_text: str = Field(..., max_length=2000, description="The prompt of the question")
    question_type: QuestionType = Field(default="mcq", description="Question category")
    topic: Optional[str] = Field(
        default=None,
        max_length=100,
        description="Optional topic or concept tag used for diagnostic analytics",
    )
    options: Optional[List[str]] = Field(default=None, description="List of options for MCQ")
    correct_answer: str = Field(..., max_length=500, description="Correct answer text")
    accepted_answers: Optional[List[str]] = Field(
        default=None,
        description="Optional additional accepted answer variants for short_answer questions",
    )
    points: int = Field(default=1, ge=1, le=100, description="Points awarded")
    order_index: int = Field(default=0, ge=0, description="Ordering index in the quiz")

    @field_validator("topic")
    @classmethod
    def validate_topic(cls, v: Optional[str]) -> Optional[str]:
        cleaned = normalize_question_topic(v)
        if cleaned and len(cleaned) > MAX_QUESTION_TOPIC_LENGTH:
            raise ValueError(f"Topic tag cannot exceed {MAX_QUESTION_TOPIC_LENGTH} characters.")
        return cleaned

    @field_validator("question_text", "correct_answer")
    @classmethod
    def validate_non_empty(cls, v: str) -> str:
        cleaned = normalize_answer_text(v)
        if not cleaned:
            raise ValueError("Field cannot be empty or whitespace only.")
        return cleaned

    @field_validator("accepted_answers")
    @classmethod
    def validate_accepted_answers(cls, v: Optional[List[str]]) -> Optional[List[str]]:
        if v is None:
            return None
        cleaned: List[str] = []
        for item in v:
            norm = normalize_answer_text(item)
            if not norm:
                continue
            if len(norm) > 500:
                raise ValueError("Each accepted answer variant must be 500 characters or fewer.")
            cleaned.append(norm)
        return cleaned or None

    @field_validator("options")
    @classmethod
    def validate_mcq_options(cls, v: Optional[List[str]], info) -> Optional[List[str]]:
        if v is not None:
            cleaned_options = [" ".join(opt.split()) for opt in v if opt.split()]
            if len(cleaned_options) < 2:
                raise ValueError("Multiple choice questions must have at least 2 non-empty options.")
            if len(cleaned_options) > 6:
                raise ValueError("Multiple choice questions cannot exceed 6 options.")
            return cleaned_options
        return v

    def model_post_init(self, __context) -> None:
        """Validate MCQ options/key consistency and short_answer alias rules."""
        if self.question_type == "mcq":
            if not self.options:
                raise ValueError("Options list is required for MCQ questions.")
            if self.correct_answer not in self.options:
                raise ValueError(
                    f"Correct answer '{self.correct_answer}' must be present in the options: {self.options}"
                )
        if self.question_type != "short_answer" and self.accepted_answers:
            raise ValueError("Multiple accepted answers are only supported for short_answer questions.")
        if self.question_type == "short_answer":
            merged = normalize_accepted_answers(self.correct_answer, self.accepted_answers)
            if len(merged) > MAX_SHORT_ANSWER_ALIASES:
                raise ValueError(
                    f"Short answer questions cannot exceed {MAX_SHORT_ANSWER_ALIASES} accepted answer variants."
                )
            self.accepted_answers = merged


class QuestionUpdate(BaseModel):
    """Payload for editing a question."""
    question_text: Optional[str] = Field(None, max_length=2000)
    topic: Optional[str] = Field(None, max_length=100)
    options: Optional[List[str]] = None
    correct_answer: Optional[str] = Field(None, max_length=500)
    accepted_answers: Optional[List[str]] = None
    points: Optional[int] = Field(None, ge=1, le=100)
    order_index: Optional[int] = Field(None, ge=0)

    @field_validator("topic")
    @classmethod
    def validate_topic(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return None
        cleaned = normalize_question_topic(v)
        if cleaned and len(cleaned) > MAX_QUESTION_TOPIC_LENGTH:
            raise ValueError(f"Topic tag cannot exceed {MAX_QUESTION_TOPIC_LENGTH} characters.")
        # Preserve explicit empty string so callers can clear an existing topic to NULL.
        return cleaned if cleaned is not None else ""

    @field_validator("question_text", "correct_answer")
    @classmethod
    def validate_non_empty(cls, v: Optional[str]) -> Optional[str]:
        if v is not None:
            cleaned = normalize_answer_text(v)
            if not cleaned:
                raise ValueError("Field cannot be empty or whitespace only.")
            return cleaned
        return v

    @field_validator("accepted_answers")
    @classmethod
    def validate_accepted_answers(cls, v: Optional[List[str]]) -> Optional[List[str]]:
        if v is None:
            return None
        cleaned: List[str] = []
        seen: set[str] = set()
        for item in v:
            norm = normalize_answer_text(item)
            if not norm:
                continue
            if len(norm) > 500:
                raise ValueError("Each accepted answer variant must be 500 characters or fewer.")
            key = norm.casefold()
            if key not in seen:
                seen.add(key)
                cleaned.append(norm)
        if len(cleaned) > MAX_SHORT_ANSWER_ALIASES:
            raise ValueError(
                f"Short answer questions cannot exceed {MAX_SHORT_ANSWER_ALIASES} accepted answer variants."
            )
        return cleaned

    @field_validator("options")
    @classmethod
    def validate_mcq_options(cls, v: Optional[List[str]]) -> Optional[List[str]]:
        if v is not None:
            cleaned_options = [opt.strip() for opt in v if opt.strip()]
            if len(cleaned_options) < 2:
                raise ValueError("Multiple choice questions must have at least 2 non-empty options.")
            if len(cleaned_options) > 6:
                raise ValueError("Multiple choice questions cannot exceed 6 options.")
            return cleaned_options
        return v


class QuestionResponse(BaseModel):
    """Question representation returned to clients."""
    model_config = ConfigDict(from_attributes=True)

    id: int
    quiz_id: int
    question_text: str
    question_type: str
    topic: Optional[str] = None
    options: Optional[List[str]] = None
    correct_answer: str
    accepted_answers: Optional[List[str]] = None
    points: int
    order_index: int
    created_at: str



# ==========================================
# USER & AUTH SCHEMAS
# ==========================================

class UserCreate(BaseModel):
    """Payload for registering a new teacher account."""
    email: str = Field(..., max_length=255, description="Unique email address")
    password: str = Field(..., min_length=6, max_length=128, description="Account password")
    name: str = Field(..., min_length=1, max_length=200, description="Display name")

    @field_validator("email")
    @classmethod
    def validate_email(cls, v: str) -> str:
        cleaned = v.strip().lower()
        if "@" not in cleaned or "." not in cleaned.split("@")[-1]:
            raise ValueError("Invalid email format.")
        return cleaned

    @field_validator("name")
    @classmethod
    def validate_name(cls, v: str) -> str:
        cleaned = v.strip()
        if not cleaned:
            raise ValueError("Name cannot be blank.")
        return cleaned


class UserLogin(BaseModel):
    """Payload for logging into a teacher account."""
    email: str
    password: str

    @field_validator("email")
    @classmethod
    def validate_email(cls, v: str) -> str:
        return v.strip().lower()


class MembershipSummary(BaseModel):
    """Compact membership context embedded on authenticated user responses."""
    model_config = ConfigDict(from_attributes=True)

    id: int
    institution_id: int
    institution_name: str
    institution_slug: str
    inst_type: str
    role: str
    status: str


class UserResponse(BaseModel):
    """User representation returned on successful authentication."""
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str
    name: str
    role: str
    platform_role: str = "user"
    login_count: int = 0
    active_institution_id: Optional[int] = None
    active_institution_name: Optional[str] = None
    active_role: Optional[str] = None
    active_membership_status: Optional[str] = None
    memberships: List[MembershipSummary] = Field(default_factory=list)
    created_at: str


class InstitutionRegisterRequest(BaseModel):
    """Payload for registering a new Institution + its initial Institution Admin."""
    institution_name: str = Field(..., min_length=2, max_length=200)
    inst_type: OrgRegistrationType = Field(default="school")
    official_domain: Optional[str] = Field(None, max_length=255)
    admin_name: str = Field(..., min_length=1, max_length=200)
    admin_email: str = Field(..., max_length=255)
    password: str = Field(..., min_length=6, max_length=128)

    @field_validator("institution_name", "admin_name")
    @classmethod
    def validate_non_blank(cls, v: str) -> str:
        cleaned = " ".join(v.split())
        if not cleaned:
            raise ValueError("Name cannot be blank.")
        return cleaned

    @field_validator("official_domain")
    @classmethod
    def validate_domain(cls, v: Optional[str]) -> Optional[str]:
        return normalize_official_domain(v)

    @field_validator("admin_email")
    @classmethod
    def validate_admin_email(cls, v: str) -> str:
        cleaned = v.strip().lower()
        if "@" not in cleaned or "." not in cleaned.split("@")[-1]:
            raise ValueError("Invalid email format.")
        return cleaned


class InstitutionResponse(BaseModel):
    """Public/admin summary of an Institution."""
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    slug: str
    inst_type: str
    official_domain: Optional[str] = None
    join_code: Optional[str] = None
    verification_status: str
    created_at: str


class InstitutionInviteCreate(BaseModel):
    """Payload for inviting a user into the active institution."""
    email: str = Field(..., max_length=255)
    intended_role: MembershipRole = Field(default="instructor")

    @field_validator("email")
    @classmethod
    def validate_email(cls, v: str) -> str:
        cleaned = v.strip().lower()
        if "@" not in cleaned or "." not in cleaned.split("@")[-1]:
            raise ValueError("Invalid email format.")
        return cleaned


class AcceptInviteRequest(BaseModel):
    """Payload for accepting an institution invitation token."""
    token: str = Field(..., min_length=10, max_length=256)
    name: Optional[str] = Field(None, max_length=200)
    password: Optional[str] = Field(None, min_length=6, max_length=128)

    @field_validator("name")
    @classmethod
    def validate_name(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return None
        cleaned = v.strip()
        return cleaned if cleaned else None


class JoinByCodeRequest(BaseModel):
    """Payload for joining an institution via its staff Join Code."""
    join_code: str = Field(..., min_length=4, max_length=32)
    name: Optional[str] = Field(None, max_length=200)
    email: Optional[str] = Field(None, max_length=255)
    password: Optional[str] = Field(None, min_length=6, max_length=128)

    @field_validator("join_code")
    @classmethod
    def validate_code(cls, v: str) -> str:
        cleaned = v.strip().upper()
        if not cleaned:
            raise ValueError("Join code cannot be empty.")
        return cleaned

    @field_validator("email")
    @classmethod
    def validate_email(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return None
        cleaned = v.strip().lower()
        if not cleaned:
            return None
        if "@" not in cleaned or "." not in cleaned.split("@")[-1]:
            raise ValueError("Invalid email format.")
        return cleaned


class MembershipReviewRequest(BaseModel):
    """Payload for an Institution Admin updating a member's role or status."""
    role: Optional[MembershipRole] = None
    status: Optional[MembershipStatus] = None


class WorkspaceSwitchRequest(BaseModel):
    """Payload to switch active institution workspace in session cookie."""
    institution_id: int = Field(..., ge=1)


class UserProfileUpdate(BaseModel):
    """Payload for updating user profile display name."""
    name: str = Field(..., min_length=1, max_length=100, description="Updated display name")

    @field_validator("name")
    @classmethod
    def validate_name(cls, v: str) -> str:
        cleaned = v.strip()
        if not cleaned:
            raise ValueError("Display name cannot be empty or whitespace only.")
        return cleaned


class UserPasswordChange(BaseModel):
    """Payload for changing instructor account password."""
    current_password: str = Field(..., min_length=1, description="Current password")
    new_password: str = Field(..., min_length=6, max_length=100, description="New password")
    confirm_password: Optional[str] = Field(None, description="Password confirmation")

    @field_validator("new_password")
    @classmethod
    def validate_new_password(cls, v: str) -> str:
        if len(v) < 6:
            raise ValueError("New password must be at least 6 characters.")
        return v


# ==========================================
# SESSION & PARTICIPANT SCHEMAS
# ==========================================

class SessionCreate(BaseModel):
    """Payload to initiate a new quiz session."""
    quiz_id: int = Field(..., ge=1, description="Quiz to launch")


class SessionResponse(BaseModel):
    """Live assessment session representation."""
    model_config = ConfigDict(from_attributes=True)

    id: int
    quiz_id: int
    session_code: str
    status: str
    started_at: str
    ended_at: Optional[str] = None
    quiz_title: Optional[str] = None
    mode: str = DEFAULT_QUIZ_MODE
    participant_count: int = 0


class ParticipantJoin(BaseModel):
    """Student entry payload for joining an active session."""
    student_name: str = Field(..., min_length=1, max_length=200, description="Student's name")
    student_identifier: str = Field(..., min_length=1, max_length=100, description="Roll Number / ID")

    @field_validator("student_name", "student_identifier")
    @classmethod
    def validate_non_empty(cls, v: str) -> str:
        cleaned = v.strip()
        if not cleaned:
            raise ValueError("Student name and identifier cannot be blank.")
        return cleaned


class ParticipantResponse(BaseModel):
    """Participant record returned to student upon entry."""
    model_config = ConfigDict(from_attributes=True)

    id: int
    session_id: int
    student_name: str
    student_identifier: str
    joined_at: str
    game_state: Optional[dict] = None


class AnswerSubmission(BaseModel):
    """Single answer submission within a quiz."""
    question_id: int = Field(..., ge=1)
    answer_text: str = Field(..., max_length=2000)

    @field_validator("answer_text")
    @classmethod
    def clean_answer(cls, v: str) -> str:
        return v.strip()


class QuizSubmissionPayload(BaseModel):
    """Batch answers submitted by a participant at the conclusion of a quiz."""
    participant_id: int = Field(..., ge=1)
    answers: List[AnswerSubmission] = Field(..., min_length=1)


class SingleAnswerPayload(BaseModel):
    """Payload for submitting an individual question answer in learning/interactive mode."""
    participant_id: int = Field(..., ge=1)
    question_id: int = Field(..., ge=1)
    answer_text: str = Field(..., max_length=2000)
    question_index: int = Field(default=0, ge=0)
    is_retry: bool = Field(default=False)


class PowerupActivationPayload(BaseModel):
    """Payload for activating a powerup from inventory."""
    participant_id: int = Field(..., ge=1)
    powerup: str = Field(..., max_length=50)
    current_question_id: Optional[int] = None
    current_question_index: int = Field(default=0, ge=0)
    is_final_round: bool = Field(default=False)


class SubmissionDetailResponse(BaseModel):
    """Graded result for a single question."""
    question_id: int
    question_text: str
    submitted_answer: str
    correct_answer: str
    accepted_answers: Optional[List[str]] = None
    is_correct: bool
    points_awarded: Union[int, float]
    max_points: int


class StudentQuizResult(BaseModel):
    """Summary result returned to student after grading."""
    participant_id: int
    student_name: str
    student_identifier: str
    total_score: Union[int, float]
    max_score: int
    percentage: float
    details: List[SubmissionDetailResponse]


# ==========================================
# SUBSCRIPTION, QUOTA & SUPER ADMIN SCHEMAS (Phase 3)
# ==========================================

SubscriptionStatus = Literal["trialing", "active", "past_due", "canceled", "expired"]
VerificationDecision = Literal["verified", "rejected"]
TenantOperationalStatus = Literal["verified", "pending", "suspended", "rejected"]


class SubscriptionPlanResponse(BaseModel):
    """Commercial subscription tier metadata."""
    model_config = ConfigDict(from_attributes=True)

    id: int
    code: str
    name: str
    currency: str = "INR"
    price_monthly_cents: int
    price_monthly_minor: Optional[int] = None
    formatted_price: Optional[str] = None
    max_instructors: int
    max_quizzes: int
    max_concurrent_candidates: int
    allow_cbt_mode: bool
    allow_proctoring: bool

    @model_validator(mode="after")
    def _populate_money_fields(self) -> "SubscriptionPlanResponse":
        if self.price_monthly_minor is None:
            self.price_monthly_minor = int(self.price_monthly_cents)
        if self.formatted_price is None:
            self.formatted_price = format_currency(self.price_monthly_cents, self.currency)
        return self


class UsageQuotaSummary(BaseModel):
    """Live quota meters consumed by an institution."""
    staff_seats_used: int
    staff_seats_limit: int
    quizzes_used: int
    quizzes_limit: int
    concurrent_candidates_used: int
    concurrent_candidates_limit: int
    cbt_eligible: bool
    cbt_block_reason: Optional[str] = None


class InstitutionSubscriptionResponse(BaseModel):
    """Subscription, verification, and quota summary for an institution."""
    institution_id: int
    institution_name: str
    verification_status: str
    subscription_status: str
    starts_at: str
    ends_at: Optional[str] = None
    external_billing_ref: Optional[str] = None
    plan: SubscriptionPlanResponse
    usage: UsageQuotaSummary


class SuperAdminVerifyRequest(BaseModel):
    """KYB decision payload submitted by Super Admin."""
    verification_status: VerificationDecision
    reason: Optional[str] = Field(None, max_length=500)


class SuperAdminStatusRequest(BaseModel):
    """Tenant activation / suspension payload submitted by Super Admin."""
    verification_status: TenantOperationalStatus
    reason: Optional[str] = Field(None, max_length=500)


class SuperAdminAllocatePlanRequest(BaseModel):
    """Manual subscription plan allocation / override payload."""
    plan_code: str = Field(..., min_length=2, max_length=40)
    status: SubscriptionStatus = Field(default="active")
    duration_days: Optional[int] = Field(default=30, ge=1, le=3650)
    external_billing_ref: Optional[str] = Field(None, max_length=120)
    idempotency_key: Optional[str] = Field(None, max_length=120)


class BillingWebhookPayload(BaseModel):
    """Idempotent external payment webhook payload."""
    idempotency_key: str = Field(..., min_length=4, max_length=120)
    institution_id: int = Field(..., ge=1)
    plan_code: str = Field(..., min_length=2, max_length=40)
    payment_status: Literal["paid", "failed", "refunded"] = Field(default="paid")
    external_billing_ref: str = Field(..., min_length=2, max_length=120)
    duration_days: int = Field(default=30, ge=1, le=3650)


class SelfUpgradePlanRequest(BaseModel):
    """Plan selection request from Institution Admin billing screen."""
    plan_code: str = Field(..., min_length=2, max_length=40)
    external_billing_ref: Optional[str] = Field(None, max_length=120)


class AuditLogResponse(BaseModel):
    """Immutable audit log entry returned on Super Admin console."""
    model_config = ConfigDict(from_attributes=True)

    id: int
    actor_user_id: Optional[int] = None
    institution_id: Optional[int] = None
    action: str
    target_type: str
    target_id: Optional[str] = None
    idempotency_key: Optional[str] = None
    details: Optional[dict] = None
    created_at: str


# ==========================================
# REAL CBT ROSTER, SCHEDULING & PAPER LOCK (Phase 4)
# ==========================================

CBTVerificationEligibility = Literal[
    "pending_approval",
    "enrolled",
    "checked_in",
    "in_progress",
    "submitted",
    "disqualified",
    "force_submitted",
    "rejected",
]


def parse_utc_iso_string(value: str) -> datetime:
    """Parse an ISO-8601 timestamp string (naive defaults to UTC) into timezone-aware UTC datetime."""
    raw = (value or "").strip()
    if raw.endswith("Z"):
        raw = raw[:-1] + "+00:00"
    dt = datetime.fromisoformat(raw)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


class CBTScheduleCreate(BaseModel):
    """Exam Controller schedule request for a Real CBT exam."""
    quiz_id: int = Field(..., ge=1)
    scheduled_start_utc: str = Field(..., min_length=10, max_length=50)
    scheduled_end_utc: str = Field(..., min_length=10, max_length=50)
    duration_minutes: int = Field(..., ge=1, le=600)
    late_join_cutoff_minutes: int = Field(default=15, ge=0, le=300)
    negative_marking_ratio: float = Field(default=0.0, ge=0.0, le=1.0)
    open_registration_enabled: bool = Field(default=False)

    @field_validator("scheduled_start_utc", "scheduled_end_utc")
    @classmethod
    def normalize_utc(cls, v: str) -> str:
        return parse_utc_iso_string(v).isoformat()

    @model_validator(mode="after")
    def validate_window(self) -> "CBTScheduleCreate":
        start_dt = parse_utc_iso_string(self.scheduled_start_utc)
        end_dt = parse_utc_iso_string(self.scheduled_end_utc)
        if end_dt <= start_dt:
            raise ValueError("Scheduled end time must be strictly after scheduled start time.")
        return self


class CBTCSVImportRequest(BaseModel):
    """Bulk CSV candidate roster payload with optional Q06 dry-run preview mode."""
    csv_content: str = Field(..., min_length=1)
    dry_run: bool = Field(default=False)


class CBTOpenRegisterRequest(BaseModel):
    """Optional candidate self-registration request for open CBT portals."""
    name: Optional[str] = Field(None, max_length=200)
    email: Optional[str] = Field(None, max_length=255)
    roll_number: str = Field(..., min_length=1, max_length=100)
    password: Optional[str] = Field(None, min_length=6, max_length=128)

    @field_validator("roll_number")
    @classmethod
    def normalize_roll(cls, v: str) -> str:
        cleaned = v.strip().upper()
        if not cleaned:
            raise ValueError("Roll number cannot be empty.")
        return cleaned


class CBTRegistrationReviewRequest(BaseModel):
    """Controller decision on an open-registered CBT candidate."""
    eligibility_status: Literal["enrolled", "rejected", "disqualified"]


class CBTCheckinRequest(BaseModel):
    """Candidate verification payload for entering a scheduled CBT exam window."""
    admit_code: str = Field(..., min_length=4, max_length=40)
    roll_number: Optional[str] = Field(None, max_length=100)

    @field_validator("admit_code")
    @classmethod
    def normalize_admit(cls, v: str) -> str:
        cleaned = v.strip().upper()
        if not cleaned:
            raise ValueError("Admit code cannot be empty.")
        return cleaned


# ==========================================
# REAL CBT EXAM RUNNER & AUTOSAVE (Phase 5)
# ==========================================

AttemptStatus = Literal["active", "submitted", "expired_auto_submitted", "force_submitted"]
CBTPaletteState = Literal[
    "not_visited",
    "not_answered",
    "answered",
    "marked_review",
    "answered_marked_review",
]


class CBTAttemptStartRequest(BaseModel):
    """Optional Admit Code payload to initialize or resume a CBT candidate attempt."""
    admit_code: Optional[str] = Field(None, min_length=4, max_length=40)

    @field_validator("admit_code")
    @classmethod
    def normalize_optional_admit(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return None
        cleaned = v.strip().upper()
        return cleaned if cleaned else None


class CBTResponseUpsertRequest(BaseModel):
    """Q06-safe live autosave UPSERT payload for one question in the NTA 5-state runner."""
    question_id: int = Field(..., ge=1)
    selected_answer: Optional[str] = Field(None, max_length=2000)
    palette_state: CBTPaletteState = Field(default="not_answered")
    time_spent_sec: int = Field(default=0, ge=0, le=36000)
    admit_code: Optional[str] = Field(None, min_length=4, max_length=40)

    @field_validator("admit_code")
    @classmethod
    def normalize_admit_opt(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return None
        cleaned = v.strip().upper()
        return cleaned if cleaned else None


class CBTSubmitAttemptRequest(BaseModel):
    """Explicit final submission trigger for a CBT candidate."""
    admit_code: Optional[str] = Field(None, min_length=4, max_length=40)

    @field_validator("admit_code")
    @classmethod
    def normalize_submit_admit(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return None
        cleaned = v.strip().upper()
        return cleaned if cleaned else None


# ==========================================
# PROCTOR TELEMETRY & RESULT PUBLISH (Phase 6)
# ==========================================

TelemetryClientEventType = Literal[
    "tab_blur",
    "fullscreen_exit",
    "copy_attempt",
    "disconnected",
    "reconnected",
]
ProctorEventType = Literal[
    "tab_blur",
    "fullscreen_exit",
    "copy_attempt",
    "disconnected",
    "reconnected",
    "warning_issued",
    "time_extended",
    "force_submitted",
]


class ProctorTelemetryRequest(BaseModel):
    """Browser integrity telemetry payload recorded for active Real CBT attempts."""
    event_type: TelemetryClientEventType
    details: Optional[dict] = None
    admit_code: Optional[str] = Field(None, min_length=4, max_length=40)

    @field_validator("admit_code")
    @classmethod
    def normalize_tel_admit(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return None
        cleaned = v.strip().upper()
        return cleaned if cleaned else None


class ProctorWarningRequest(BaseModel):
    """Proctor warning message pushed cleanly to a live CBT candidate."""
    message: str = Field(..., min_length=2, max_length=500)

    @field_validator("message")
    @classmethod
    def strip_msg(cls, v: str) -> str:
        cleaned = " ".join(v.split())
        if len(cleaned) < 2:
            raise ValueError("Warning message cannot be empty.")
        return cleaned


class ProctorExtendTimeRequest(BaseModel):
    """Audited Proctor individual time extension payload."""
    extra_minutes: int = Field(..., ge=1, le=120)
    reason: str = Field(..., min_length=4, max_length=500)

    @field_validator("reason")
    @classmethod
    def strip_reason(cls, v: str) -> str:
        cleaned = " ".join(v.split())
        if len(cleaned) < 4:
            raise ValueError("Audit reason must be at least 4 characters.")
        return cleaned


class ProctorForceSubmitRequest(BaseModel):
    """Audited Proctor force-submit or disqualification payload."""
    reason: str = Field(..., min_length=4, max_length=500)
    disqualify: bool = Field(default=False)

    @field_validator("reason")
    @classmethod
    def strip_force_reason(cls, v: str) -> str:
        cleaned = " ".join(v.split())
        if len(cleaned) < 4:
            raise ValueError("Audit reason must be at least 4 characters.")
        return cleaned





