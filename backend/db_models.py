"""
SQLAlchemy 2.0 ORM Declarative Models for the Online Quiz System.

Enforces:
- Foreign key cascading deletes (ON DELETE CASCADE)
- Storage-level Unique Constraints (PKs, UNIQUE columns, composite unique constraints)
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import List, Optional

from backend.utils.money import format_currency

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class Institution(Base):
    """
    Multi-tenant organization entity (school, university, coaching, corporate, or 1-seat solo workspace).
    Enforces Q06 canonical_name, slug, official_domain, and join_code uniqueness.
    """
    __tablename__ = "institutions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    canonical_name: Mapped[str] = mapped_column(String(200), unique=True, nullable=False, index=True)
    slug: Mapped[str] = mapped_column(String(120), unique=True, nullable=False, index=True)
    official_domain: Mapped[Optional[str]] = mapped_column(String(255), unique=True, nullable=True, index=True)
    inst_type: Mapped[str] = mapped_column(String(30), nullable=False, default="school")
    join_code: Mapped[Optional[str]] = mapped_column(String(32), unique=True, nullable=True, index=True)
    verification_status: Mapped[str] = mapped_column(
        String(30), nullable=False, default="pending", server_default="pending"
    )
    created_at: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default=lambda: datetime.now(timezone.utc).isoformat(),
    )
    updated_at: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default=lambda: datetime.now(timezone.utc).isoformat(),
    )

    memberships: Mapped[List[InstitutionMembership]] = relationship(
        "InstitutionMembership",
        back_populates="institution",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    invites: Mapped[List[InstitutionInvite]] = relationship(
        "InstitutionInvite",
        back_populates="institution",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    quizzes: Mapped[List[Quiz]] = relationship(
        "Quiz",
        back_populates="institution",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    subscription: Mapped[Optional[Subscription]] = relationship(
        "Subscription",
        back_populates="institution",
        uselist=False,
        cascade="all, delete-orphan",
        passive_deletes=True,
    )


class User(Base):
    """
    Global human account identity.
    Tenant-specific roles live in InstitutionMembership; platform_role governs Super Admin access.
    Note: Ephemeral learning/class-test students join via Participant without creating User accounts.
    """
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    role: Mapped[str] = mapped_column(String(20), nullable=False, default="teacher")
    platform_role: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="user",
        server_default="user",
    )
    login_count: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        server_default="0",
    )
    created_at: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default=lambda: datetime.now(timezone.utc).isoformat(),
    )

    # Relationships
    quizzes: Mapped[List[Quiz]] = relationship(
        "Quiz",
        back_populates="creator",
        foreign_keys="[Quiz.creator_id]",
    )
    memberships: Mapped[List[InstitutionMembership]] = relationship(
        "InstitutionMembership",
        back_populates="user",
        foreign_keys="[InstitutionMembership.user_id]",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )


class InstitutionMembership(Base):
    """
    Scoped membership linking a global User to an Institution with a specific role and status.
    CONSTRAINT uq_user_institution_membership UNIQUE (user_id, institution_id).
    """
    __tablename__ = "institution_memberships"
    __table_args__ = (
        UniqueConstraint("user_id", "institution_id", name="uq_user_institution_membership"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    institution_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("institutions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    role: Mapped[str] = mapped_column(String(30), nullable=False, default="instructor")
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="active")
    invited_by_user_id: Mapped[Optional[int]] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    created_at: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default=lambda: datetime.now(timezone.utc).isoformat(),
    )
    updated_at: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default=lambda: datetime.now(timezone.utc).isoformat(),
    )

    user: Mapped[User] = relationship(
        "User",
        back_populates="memberships",
        foreign_keys=[user_id],
    )
    institution: Mapped[Institution] = relationship("Institution", back_populates="memberships")


class InstitutionInvite(Base):
    """
    Admin-issued invitation for staff or candidates to join an existing Institution.
    Q06: UNIQUE(institution_id, email) rotates existing invite tokens rather than creating duplicate rows.
    """
    __tablename__ = "institution_invites"
    __table_args__ = (
        UniqueConstraint("institution_id", "email", name="uq_institution_invite_email"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    institution_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("institutions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    email: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    intended_role: Mapped[str] = mapped_column(String(30), nullable=False, default="instructor")
    token_hash: Mapped[str] = mapped_column(String(128), unique=True, nullable=False, index=True)
    invited_by_user_id: Mapped[Optional[int]] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    expires_at: Mapped[str] = mapped_column(String(50), nullable=False)
    accepted_at: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    created_at: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default=lambda: datetime.now(timezone.utc).isoformat(),
    )

    institution: Mapped[Institution] = relationship("Institution", back_populates="invites")


class Quiz(Base):
    """
    Quiz entity scoped to an Institution (or unscoped when institution_id IS NULL in standalone API tests).
    Enforces tenant-scoped uniqueness (institution_id, title) plus unscoped partial unique title.
    """
    __tablename__ = "quizzes"
    __table_args__ = (
        UniqueConstraint("institution_id", "title", name="uq_institution_quiz_title"),
        Index(
            "uq_unscoped_quiz_title",
            "title",
            unique=True,
            sqlite_where=text("institution_id IS NULL"),
            postgresql_where=text("institution_id IS NULL"),
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    mode: Mapped[str] = mapped_column(String(20), nullable=False, default="class_test")
    institution_id: Mapped[Optional[int]] = mapped_column(
        Integer,
        ForeignKey("institutions.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )
    creator_id: Mapped[Optional[int]] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    created_at: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default=lambda: datetime.now(timezone.utc).isoformat(),
    )
    updated_at: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default=lambda: datetime.now(timezone.utc).isoformat(),
    )

    # Relationships
    institution: Mapped[Optional[Institution]] = relationship(
        "Institution",
        back_populates="quizzes",
    )
    creator: Mapped[Optional[User]] = relationship(
        "User",
        back_populates="quizzes",
        foreign_keys=[creator_id],
    )

    # Relationships with cascading deletes
    questions: Mapped[List[Question]] = relationship(
        "Question",
        back_populates="quiz",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    sessions: Mapped[List[Session]] = relationship(
        "Session",
        back_populates="quiz",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )


class Question(Base):
    """
    Question entity within a Quiz.
    CONSTRAINT uq_quiz_question_text UNIQUE (quiz_id, question_text).
    """
    __tablename__ = "questions"
    __table_args__ = (
        UniqueConstraint("quiz_id", "question_text", name="uq_quiz_question_text"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    quiz_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("quizzes.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    question_text: Mapped[str] = mapped_column(Text(), nullable=False)
    question_type: Mapped[str] = mapped_column(String(50), nullable=False, default="mcq")
    topic: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    options_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    correct_answer: Mapped[str] = mapped_column(String(500), nullable=False)
    accepted_answers_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    points: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    order_index: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    created_at: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default=lambda: datetime.now(timezone.utc).isoformat(),
    )

    quiz: Mapped[Quiz] = relationship("Quiz", back_populates="questions")
    submissions: Mapped[List[Submission]] = relationship(
        "Submission",
        back_populates="question",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )

    @property
    def options(self) -> Optional[List[str]]:
        if self.options_json:
            try:
                return json.loads(self.options_json)
            except Exception:
                return None
        return None

    @options.setter
    def options(self, val: Optional[List[str]]):
        if val is not None:
            self.options_json = json.dumps(val)
        else:
            self.options_json = None

    @property
    def accepted_answers(self) -> Optional[List[str]]:
        if self.accepted_answers_json:
            try:
                parsed = json.loads(self.accepted_answers_json)
                if isinstance(parsed, list):
                    return parsed
            except Exception:
                return None
        return None

    @accepted_answers.setter
    def accepted_answers(self, val: Optional[List[str]]):
        if val is not None:
            self.accepted_answers_json = json.dumps(val)
        else:
            self.accepted_answers_json = None


class Session(Base):
    """
    Active or completed Quiz evaluation session.
    Unique constraint on session_code.
    """
    __tablename__ = "sessions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    quiz_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("quizzes.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    session_code: Mapped[str] = mapped_column(String(50), unique=True, nullable=False, index=True)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="active")
    started_at: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default=lambda: datetime.now(timezone.utc).isoformat(),
    )
    ended_at: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)

    quiz: Mapped[Quiz] = relationship("Quiz", back_populates="sessions")
    participants: Mapped[List[Participant]] = relationship(
        "Participant",
        back_populates="session",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    cbt_config: Mapped[Optional[CBTExamConfig]] = relationship(
        "CBTExamConfig",
        back_populates="session",
        uselist=False,
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    cbt_registrations: Mapped[List[CBTRegistration]] = relationship(
        "CBTRegistration",
        back_populates="session",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    proctor_events: Mapped[List[ProctorEvent]] = relationship(
        "ProctorEvent",
        back_populates="session",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )


class Participant(Base):
    """
    Student participant in a Quiz session.
    CONSTRAINT uq_session_participant UNIQUE (session_id, student_identifier).
    """
    __tablename__ = "participants"
    __table_args__ = (
        UniqueConstraint("session_id", "student_identifier", name="uq_session_participant"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    session_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("sessions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    user_id: Mapped[Optional[int]] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    student_name: Mapped[str] = mapped_column(String(200), nullable=False)
    student_identifier: Mapped[str] = mapped_column(String(100), nullable=False)
    joined_at: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default=lambda: datetime.now(timezone.utc).isoformat(),
    )
    game_state_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True, default=None)
    server_deadline_utc: Mapped[Optional[str]] = mapped_column(String(50), nullable=True, default=None)
    last_heartbeat_at: Mapped[Optional[str]] = mapped_column(String(50), nullable=True, default=None)
    attempt_status: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        default="active",
        server_default="active",
    )
    time_extension_minutes: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        server_default="0",
    )

    @property
    def game_state(self) -> Optional[dict]:
        if self.game_state_json:
            try:
                return json.loads(self.game_state_json)
            except Exception:
                return None
        return None

    @game_state.setter
    def game_state(self, val: Optional[dict]):
        if val is not None:
            self.game_state_json = json.dumps(val)
        else:
            self.game_state_json = None

    session: Mapped[Session] = relationship("Session", back_populates="participants")
    user: Mapped[Optional[User]] = relationship("User")
    submissions: Mapped[List[Submission]] = relationship(
        "Submission",
        back_populates="participant",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    cbt_responses: Mapped[List[CBTResponse]] = relationship(
        "CBTResponse",
        back_populates="participant",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )


class Submission(Base):
    """
    Student answer submission for a Question.
    CONSTRAINT uq_participant_question UNIQUE (participant_id, question_id).
    """
    __tablename__ = "submissions"
    __table_args__ = (
        UniqueConstraint("participant_id", "question_id", name="uq_participant_question"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    participant_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("participants.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    question_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("questions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    answer_text: Mapped[str] = mapped_column(Text, nullable=False)
    is_correct: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)  # 1 = correct, 0 = incorrect
    points_awarded: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    submitted_at: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default=lambda: datetime.now(timezone.utc).isoformat(),
    )

    participant: Mapped[Participant] = relationship("Participant", back_populates="submissions")
    question: Mapped[Question] = relationship("Question", back_populates="submissions")


class SubscriptionPlan(Base):
    """
    Commercial subscription tier definitions governing quotas and feature entitlements.
    """
    __tablename__ = "subscription_plans"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    code: Mapped[str] = mapped_column(String(40), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    currency: Mapped[str] = mapped_column(String(3), nullable=False, default="INR", server_default="INR")
    price_monthly_cents: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    max_instructors: Mapped[int] = mapped_column(Integer, nullable=False, default=3)
    max_quizzes: Mapped[int] = mapped_column(Integer, nullable=False, default=25)
    max_concurrent_candidates: Mapped[int] = mapped_column(Integer, nullable=False, default=50)
    allow_cbt_mode: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    allow_proctoring: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    @property
    def price_monthly_minor(self) -> int:
        """Return monthly plan price in integer minor units (e.g., paise for INR)."""
        return int(self.price_monthly_cents)

    @property
    def formatted_price(self) -> str:
        """Return localized monthly price string using ISO 4217 currency formatting."""
        return format_currency(self.price_monthly_cents, self.currency)
    created_at: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default=lambda: datetime.now(timezone.utc).isoformat(),
    )

    subscriptions: Mapped[List[Subscription]] = relationship("Subscription", back_populates="plan")


class Subscription(Base):
    """
    Active/historical subscription state for an Institution.
    Enforces Q06 UNIQUE(institution_id) so each tenant has strictly one active subscription binding.
    """
    __tablename__ = "subscriptions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    institution_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("institutions.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
        index=True,
    )
    plan_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("subscription_plans.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    status: Mapped[str] = mapped_column(String(30), nullable=False, default="trialing")
    starts_at: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default=lambda: datetime.now(timezone.utc).isoformat(),
    )
    ends_at: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    external_billing_ref: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    updated_at: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default=lambda: datetime.now(timezone.utc).isoformat(),
    )

    institution: Mapped[Institution] = relationship("Institution", back_populates="subscription")
    plan: Mapped[SubscriptionPlan] = relationship("SubscriptionPlan", back_populates="subscriptions")


class AuditLog(Base):
    """
    Immutable governance & billing event log.
    Enforces Q06 UNIQUE(idempotency_key) to block duplicate webhook activations and repeated ops mutations.
    """
    __tablename__ = "audit_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    actor_user_id: Mapped[Optional[int]] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    institution_id: Mapped[Optional[int]] = mapped_column(
        Integer,
        ForeignKey("institutions.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )
    action: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    target_type: Mapped[str] = mapped_column(String(50), nullable=False)
    target_id: Mapped[Optional[str]] = mapped_column(String(80), nullable=True)
    idempotency_key: Mapped[Optional[str]] = mapped_column(String(120), unique=True, nullable=True, index=True)
    details_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default=lambda: datetime.now(timezone.utc).isoformat(),
    )

    @property
    def details(self) -> Optional[dict]:
        if self.details_json:
            try:
                return json.loads(self.details_json)
            except Exception:
                return None
        return None


class CBTExamConfig(Base):
    """
    Scheduling, timing, negative marking, paper-lock, and publishing config for a Real CBT session.
    """
    __tablename__ = "cbt_exam_configs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    session_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("sessions.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
        index=True,
    )
    scheduled_start_utc: Mapped[str] = mapped_column(String(50), nullable=False)
    scheduled_end_utc: Mapped[str] = mapped_column(String(50), nullable=False)
    duration_minutes: Mapped[int] = mapped_column(Integer, nullable=False, default=60)
    late_join_cutoff_minutes: Mapped[int] = mapped_column(Integer, nullable=False, default=15)
    negative_marking_ratio: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    paper_locked: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    open_registration_enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    results_published: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    approved_by_controller_id: Mapped[Optional[int]] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    published_at: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    created_at: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default=lambda: datetime.now(timezone.utc).isoformat(),
    )
    updated_at: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default=lambda: datetime.now(timezone.utc).isoformat(),
    )

    session: Mapped[Session] = relationship("Session", back_populates="cbt_config")


class CBTRegistration(Base):
    """
    Verified Candidate allocation and Hall Ticket / Admit Code for a Real CBT session.
    Enforces Q06 UNIQUE(session_id, user_id), UNIQUE(session_id, roll_number), and UNIQUE(admit_code).
    """
    __tablename__ = "cbt_registrations"
    __table_args__ = (
        UniqueConstraint("session_id", "user_id", name="uq_cbt_session_user"),
        UniqueConstraint("session_id", "roll_number", name="uq_cbt_session_roll"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    session_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("sessions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    institution_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("institutions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    user_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    roll_number: Mapped[str] = mapped_column(String(100), nullable=False)
    admit_code: Mapped[str] = mapped_column(String(40), unique=True, nullable=False, index=True)
    eligibility_status: Mapped[str] = mapped_column(String(30), nullable=False, default="enrolled")
    created_at: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default=lambda: datetime.now(timezone.utc).isoformat(),
    )
    updated_at: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default=lambda: datetime.now(timezone.utc).isoformat(),
    )

    session: Mapped[Session] = relationship("Session", back_populates="cbt_registrations")
    user: Mapped[User] = relationship("User")
    institution: Mapped[Institution] = relationship("Institution")


class CBTResponse(Base):
    """
    Live working draft response buffer for Real CBT Exam Runner (NTA 5-state palette & autosave).
    Isolated from immutable finalized Submission rows; enforces Q06 UNIQUE(participant_id, question_id).
    """
    __tablename__ = "cbt_responses"
    __table_args__ = (
        UniqueConstraint("participant_id", "question_id", name="uq_cbt_participant_question"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    participant_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("participants.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    question_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("questions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    selected_answer: Mapped[Optional[str]] = mapped_column(Text, nullable=True, default=None)
    palette_state: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        default="not_visited",
        server_default="not_visited",
    )
    time_spent_sec: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        server_default="0",
    )
    updated_at: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default=lambda: datetime.now(timezone.utc).isoformat(),
    )

    participant: Mapped[Participant] = relationship("Participant", back_populates="cbt_responses")
    question: Mapped[Question] = relationship("Question")


class ProctorEvent(Base):
    """
    Monotonic browser-telemetry and Proctor moderation event stream for active Real CBT sessions.
    """
    __tablename__ = "proctor_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    session_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("sessions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    participant_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("participants.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    event_type: Mapped[str] = mapped_column(String(40), nullable=False, index=True)
    details_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True, default=None)
    occurred_at: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        index=True,
        default=lambda: datetime.now(timezone.utc).isoformat(),
    )

    session: Mapped[Session] = relationship("Session", back_populates="proctor_events")
    participant: Mapped[Participant] = relationship("Participant")

    @property
    def details(self) -> Optional[dict]:
        if self.details_json:
            try:
                return json.loads(self.details_json)
            except Exception:
                return None
        return None


# Cross-database case-insensitive functional indexes (SQLite + PostgreSQL parity, replacing NOCASE)
Index(
    "uq_institution_quiz_title_ci",
    Quiz.institution_id,
    func.lower(Quiz.title),
    unique=True,
    sqlite_where=text("institution_id IS NOT NULL"),
    postgresql_where=text("institution_id IS NOT NULL"),
)
Index(
    "uq_unscoped_quiz_title_ci",
    func.lower(Quiz.title),
    unique=True,
    sqlite_where=text("institution_id IS NULL"),
    postgresql_where=text("institution_id IS NULL"),
)
Index(
    "uq_quiz_question_text_ci",
    Question.quiz_id,
    func.lower(Question.question_text),
    unique=True,
)



