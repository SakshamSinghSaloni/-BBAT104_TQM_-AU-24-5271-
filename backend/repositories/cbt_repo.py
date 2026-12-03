"""
SQLAlchemy 2.0 Data Access Repository for Real CBT Exam Configs & Candidate Registrations.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import List, Optional
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.db_models import CBTExamConfig, CBTRegistration, Quiz, Session as QuizSession


class CBTRepository:
    def __init__(self, db: Session):
        self.db = db

    # =========================================================================
    # Exam Scheduling & Paper Lock Queries
    # =========================================================================
    def get_config_by_session_id(self, session_id: int) -> Optional[CBTExamConfig]:
        stmt = select(CBTExamConfig).where(CBTExamConfig.session_id == session_id)
        return self.db.execute(stmt).scalar_one_or_none()

    def get_locked_cbt_session_for_quiz(self, quiz_id: int) -> Optional[QuizSession]:
        """Return an un-ended, paper-locked CBT session for this quiz if one exists."""
        stmt = (
            select(QuizSession)
            .join(CBTExamConfig, CBTExamConfig.session_id == QuizSession.id)
            .where(
                QuizSession.quiz_id == quiz_id,
                CBTExamConfig.paper_locked.is_(True),
                QuizSession.status != "ended",
            )
            .order_by(QuizSession.id.asc())
        )
        return self.db.execute(stmt).scalars().first()

    def list_cbt_sessions_by_institution(self, institution_id: int) -> List[QuizSession]:
        """List all scheduled/active/ended CBT sessions belonging to an institution."""
        stmt = (
            select(QuizSession)
            .join(Quiz, QuizSession.quiz_id == Quiz.id)
            .join(CBTExamConfig, CBTExamConfig.session_id == QuizSession.id)
            .where(Quiz.institution_id == institution_id)
            .order_by(QuizSession.id.desc())
        )
        return list(self.db.execute(stmt).scalars().all())

    def create_exam_config(
        self,
        *,
        session_id: int,
        scheduled_start_utc: str,
        scheduled_end_utc: str,
        duration_minutes: int,
        late_join_cutoff_minutes: int,
        negative_marking_ratio: float,
        paper_locked: bool,
        open_registration_enabled: bool,
        approved_by_controller_id: Optional[int],
        commit: bool = True,
    ) -> CBTExamConfig:
        now = datetime.now(timezone.utc).isoformat()
        cfg = CBTExamConfig(
            session_id=session_id,
            scheduled_start_utc=scheduled_start_utc,
            scheduled_end_utc=scheduled_end_utc,
            duration_minutes=duration_minutes,
            late_join_cutoff_minutes=late_join_cutoff_minutes,
            negative_marking_ratio=negative_marking_ratio,
            paper_locked=paper_locked,
            open_registration_enabled=open_registration_enabled,
            results_published=False,
            approved_by_controller_id=approved_by_controller_id,
            created_at=now,
            updated_at=now,
        )
        self.db.add(cfg)
        if commit:
            self.db.commit()
            self.db.refresh(cfg)
        else:
            self.db.flush()
        return cfg

    # =========================================================================
    # Candidate Roster Registrations
    # =========================================================================
    def get_registration_by_id(self, registration_id: int) -> Optional[CBTRegistration]:
        return self.db.get(CBTRegistration, registration_id)

    def get_registration_by_admit_code(self, admit_code: str) -> Optional[CBTRegistration]:
        stmt = select(CBTRegistration).where(
            CBTRegistration.admit_code == admit_code.strip().upper()
        )
        return self.db.execute(stmt).scalar_one_or_none()

    def get_registration_by_session_and_user(
        self, session_id: int, user_id: int
    ) -> Optional[CBTRegistration]:
        stmt = select(CBTRegistration).where(
            CBTRegistration.session_id == session_id,
            CBTRegistration.user_id == user_id,
        )
        return self.db.execute(stmt).scalar_one_or_none()

    def get_registration_by_session_and_roll(
        self, session_id: int, roll_number: str
    ) -> Optional[CBTRegistration]:
        stmt = select(CBTRegistration).where(
            CBTRegistration.session_id == session_id,
            CBTRegistration.roll_number == roll_number.strip().upper(),
        )
        return self.db.execute(stmt).scalar_one_or_none()

    def list_registrations_by_session(self, session_id: int) -> List[CBTRegistration]:
        stmt = (
            select(CBTRegistration)
            .where(CBTRegistration.session_id == session_id)
            .order_by(CBTRegistration.id.asc())
        )
        return list(self.db.execute(stmt).scalars().all())

    def create_registration(
        self,
        *,
        session_id: int,
        institution_id: int,
        user_id: int,
        roll_number: str,
        admit_code: str,
        eligibility_status: str = "enrolled",
        commit: bool = True,
    ) -> CBTRegistration:
        now = datetime.now(timezone.utc).isoformat()
        reg = CBTRegistration(
            session_id=session_id,
            institution_id=institution_id,
            user_id=user_id,
            roll_number=roll_number.strip().upper(),
            admit_code=admit_code.strip().upper(),
            eligibility_status=eligibility_status.strip().lower(),
            created_at=now,
            updated_at=now,
        )
        self.db.add(reg)
        if commit:
            self.db.commit()
            self.db.refresh(reg)
        else:
            self.db.flush()
        return reg

    def update_registration_status(
        self, reg: CBTRegistration, eligibility_status: str, *, commit: bool = True
    ) -> CBTRegistration:
        reg.eligibility_status = eligibility_status.strip().lower()
        reg.updated_at = datetime.now(timezone.utc).isoformat()
        if commit:
            self.db.commit()
            self.db.refresh(reg)
        else:
            self.db.flush()
        return reg
