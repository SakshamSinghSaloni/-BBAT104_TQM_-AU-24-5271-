"""
SQLAlchemy 2.0 Data Access Repository for Real CBT Exam Configs & Candidate Registrations.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend.db_models import CBTExamConfig, CBTRegistration, CBTResponse, ProctorEvent, Quiz, Session as QuizSession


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

    # =========================================================================
    # Live CBT Draft Responses (NTA 5-State Palette + Q06 Atomic UPSERT)
    # =========================================================================
    def get_response(self, participant_id: int, question_id: int) -> Optional[CBTResponse]:
        stmt = select(CBTResponse).where(
            CBTResponse.participant_id == participant_id,
            CBTResponse.question_id == question_id,
        )
        return self.db.execute(stmt).scalar_one_or_none()

    def list_responses_by_participant(self, participant_id: int) -> List[CBTResponse]:
        stmt = (
            select(CBTResponse)
            .where(CBTResponse.participant_id == participant_id)
            .order_by(CBTResponse.id.asc())
        )
        return list(self.db.execute(stmt).scalars().all())

    def seed_initial_responses(
        self, participant_id: int, question_ids: List[int], *, commit: bool = False
    ) -> List[CBTResponse]:
        """Idempotently initialize not_visited rows for every question in the exam."""
        existing = {r.question_id for r in self.list_responses_by_participant(participant_id)}
        now = datetime.now(timezone.utc).isoformat()
        created: List[CBTResponse] = []
        for q_id in question_ids:
            if q_id not in existing:
                row = CBTResponse(
                    participant_id=participant_id,
                    question_id=q_id,
                    selected_answer=None,
                    palette_state="not_visited",
                    time_spent_sec=0,
                    updated_at=now,
                )
                self.db.add(row)
                created.append(row)
        if created:
            if commit:
                self.db.commit()
            else:
                self.db.flush()
        return self.list_responses_by_participant(participant_id)

    def upsert_response(
        self,
        participant_id: int,
        question_id: int,
        *,
        selected_answer: Optional[str],
        palette_state: str,
        time_spent_sec: int,
        commit: bool = True,
    ) -> CBTResponse:
        """Q06-safe UPSERT honoring UNIQUE(participant_id, question_id)."""
        now = datetime.now(timezone.utc).isoformat()
        existing = self.get_response(participant_id, question_id)
        if existing is not None:
            existing.selected_answer = selected_answer
            existing.palette_state = palette_state
            existing.time_spent_sec = max(0, int(time_spent_sec))
            existing.updated_at = now
            if commit:
                self.db.commit()
                self.db.refresh(existing)
            else:
                self.db.flush()
            return existing

        row = CBTResponse(
            participant_id=participant_id,
            question_id=question_id,
            selected_answer=selected_answer,
            palette_state=palette_state,
            time_spent_sec=max(0, int(time_spent_sec)),
            updated_at=now,
        )
        try:
            self.db.add(row)
            if commit:
                self.db.commit()
                self.db.refresh(row)
            else:
                self.db.flush()
            return row
        except IntegrityError:
            self.db.rollback()
            existing_retry = self.get_response(participant_id, question_id)
            if existing_retry is None:
                raise
            existing_retry.selected_answer = selected_answer
            existing_retry.palette_state = palette_state
            existing_retry.time_spent_sec = max(0, int(time_spent_sec))
            existing_retry.updated_at = now
            if commit:
                self.db.commit()
                self.db.refresh(existing_retry)
            else:
                self.db.flush()
            return existing_retry

    # =========================================================================
    # Live Browser-Telemetry & Proctor Moderation Events (Phase 6)
    # =========================================================================
    def create_proctor_event(
        self,
        *,
        session_id: int,
        participant_id: int,
        event_type: str,
        details: Optional[Dict[str, Any]] = None,
        occurred_at: Optional[str] = None,
        commit: bool = True,
    ) -> ProctorEvent:
        now = occurred_at or datetime.now(timezone.utc).isoformat()
        ev = ProctorEvent(
            session_id=session_id,
            participant_id=participant_id,
            event_type=event_type.strip().lower(),
            details_json=json.dumps(details) if details is not None else None,
            occurred_at=now,
        )
        self.db.add(ev)
        if commit:
            self.db.commit()
            self.db.refresh(ev)
        else:
            self.db.flush()
        return ev

    def list_proctor_events_by_session(self, session_id: int) -> List[ProctorEvent]:
        stmt = (
            select(ProctorEvent)
            .where(ProctorEvent.session_id == session_id)
            .order_by(ProctorEvent.id.desc())
        )
        return list(self.db.execute(stmt).scalars().all())

    def list_proctor_events_by_participant(self, participant_id: int) -> List[ProctorEvent]:
        stmt = (
            select(ProctorEvent)
            .where(ProctorEvent.participant_id == participant_id)
            .order_by(ProctorEvent.id.asc())
        )
        return list(self.db.execute(stmt).scalars().all())


