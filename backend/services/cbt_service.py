"""
Domain Service for Real CBT Scheduling, Paper Locking, CSV Q06 Roster Imports, Admit Cards, and Window Check-In.
"""

from __future__ import annotations

import csv
from datetime import datetime, timedelta, timezone
import io
import re
import secrets
from typing import Any, Dict, List, Optional, Tuple
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from backend.db_models import CBTExamConfig, CBTRegistration, Quiz, Session as QuizSession, User
from backend.middleware.auth import TenantContext
from backend.models import (
    CBTCheckinRequest,
    CBTOpenRegisterRequest,
    CBTScheduleCreate,
    normalize_quiz_mode,
    parse_utc_iso_string,
)
from backend.repositories.cbt_repo import CBTRepository
from backend.repositories.institution_repo import InstitutionRepository
from backend.repositories.question_repo import QuestionRepository
from backend.repositories.quiz_repo import QuizRepository
from backend.repositories.session_repo import SessionRepository
from backend.repositories.subscription_repo import SubscriptionRepository
from backend.repositories.user_repo import UserRepository
from backend.services.auth_service import hash_password, verify_password
from backend.services.quiz_service import QuizService
from backend.services.quota_service import PlanQuotaService
from backend.services.session_service import generate_session_code

_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _generate_admit_code(session_code: str) -> str:
    suffix = secrets.token_hex(3).upper()
    return f"ADM-{session_code.upper()}-{suffix}"


class CBTService:
    def __init__(self, db: Session):
        self.db = db
        self.cbt_repo = CBTRepository(db)
        self.session_repo = SessionRepository(db)
        self.quiz_repo = QuizRepository(db)
        self.question_repo = QuestionRepository(db)
        self.user_repo = UserRepository(db)
        self.inst_repo = InstitutionRepository(db)
        self.sub_repo = SubscriptionRepository(db)

    def _unique_session_code(self) -> str:
        for _ in range(15):
            code = generate_session_code()
            if not self.session_repo.get_session_by_code(code):
                return code
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to generate a unique CBT session code.",
        )

    def _unique_admit_code(self, session_code: str) -> str:
        for _ in range(15):
            code = _generate_admit_code(session_code)
            if not self.cbt_repo.get_registration_by_admit_code(code):
                return code
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to generate a unique Admit Code.",
        )

    def _get_cbt_session_and_config(
        self, session_id: int, ctx: Optional[TenantContext] = None
    ) -> Tuple[QuizSession, CBTExamConfig, Dict[str, Any]]:
        session = self.session_repo.get_session_by_id(session_id)
        if not session:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="CBT session not found.")
        cfg = self.cbt_repo.get_config_by_session_id(session.id)
        if not cfg:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Session is not configured as a scheduled Real CBT exam.",
            )
        quiz = self.quiz_repo.get_by_id(session.quiz_id)
        if not quiz:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Parent quiz not found.")
        if ctx is not None:
            QuizService.assert_quiz_access(quiz, ctx)
        return session, cfg, quiz

    # =========================================================================
    # Scheduling & Paper Locking (Exam Controller / Institution Admin)
    # =========================================================================
    def schedule_cbt_exam(
        self, ctx: TenantContext, payload: CBTScheduleCreate
    ) -> Tuple[QuizSession, CBTExamConfig]:
        """Schedule a Real CBT exam with server window, timing, and automatic Paper Lock."""
        assert ctx.institution_id is not None
        PlanQuotaService(self.db).assert_cbt_eligible(ctx.institution_id)

        quiz = self.quiz_repo.get_by_id(payload.quiz_id)
        if not quiz:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Quiz not found.")
        QuizService.assert_quiz_access(quiz, ctx)

        if normalize_quiz_mode(quiz.get("mode")) != "cbt":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Only quizzes in 'cbt' (Real CBT Assessment) mode can be scheduled by the Exam Controller.",
            )

        questions = self.question_repo.list_by_quiz(payload.quiz_id)
        if len(questions) < 1:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot schedule a Real CBT exam for an empty quiz. Add at least 1 question first.",
            )

        now = datetime.now(timezone.utc).isoformat()
        code = self._unique_session_code()

        session = QuizSession(
            quiz_id=payload.quiz_id,
            session_code=code,
            status="scheduled",
            started_at=now,
        )
        self.db.add(session)
        self.db.flush()

        cfg = self.cbt_repo.create_exam_config(
            session_id=session.id,
            scheduled_start_utc=payload.scheduled_start_utc,
            scheduled_end_utc=payload.scheduled_end_utc,
            duration_minutes=payload.duration_minutes,
            late_join_cutoff_minutes=payload.late_join_cutoff_minutes,
            negative_marking_ratio=payload.negative_marking_ratio,
            paper_locked=True,
            open_registration_enabled=payload.open_registration_enabled,
            approved_by_controller_id=ctx.user.id,
            commit=False,
        )

        self.sub_repo.create_audit_log(
            actor_user_id=ctx.user.id,
            institution_id=ctx.institution_id,
            action="cbt.exam_scheduled",
            target_type="session",
            target_id=str(session.id),
            details={
                "quiz_id": payload.quiz_id,
                "session_code": code,
                "scheduled_start_utc": payload.scheduled_start_utc,
                "scheduled_end_utc": payload.scheduled_end_utc,
                "duration_minutes": payload.duration_minutes,
                "paper_locked": True,
            },
            commit=False,
        )
        self.db.commit()
        self.db.refresh(session)
        self.db.refresh(cfg)
        return session, cfg

    # =========================================================================
    # Bulk CSV Candidate Import with Q06 Dry-Run Validation
    # =========================================================================
    def preview_csv_roster(self, session_id: int, csv_content: str) -> Dict[str, Any]:
        """Parse candidate CSV without writing to DB; flag all Q06 duplicates and invalid entries."""
        raw = (csv_content or "").strip()
        if not raw:
            return {
                "valid_count": 0,
                "error_count": 1,
                "valid_rows": [],
                "errors": [{"row_num": 0, "roll_number": "", "email": "", "reason": "CSV content is empty."}],
                "can_commit": False,
            }

        reader = csv.DictReader(io.StringIO(raw))
        if not reader.fieldnames:
            return {
                "valid_count": 0,
                "error_count": 1,
                "valid_rows": [],
                "errors": [{"row_num": 1, "roll_number": "", "email": "", "reason": "Missing CSV header row (roll_number, name, email)."}],
                "can_commit": False,
            }

        # Map trimmed lowercase headers -> actual csv header
        field_map = {h.strip().lower(): h for h in reader.fieldnames if h}
        required = {"roll_number", "name", "email"}
        missing_cols = sorted(required - set(field_map.keys()))
        if missing_cols:
            return {
                "valid_count": 0,
                "error_count": 1,
                "valid_rows": [],
                "errors": [
                    {
                        "row_num": 1,
                        "roll_number": "",
                        "email": "",
                        "reason": f"Missing required CSV columns: {', '.join(missing_cols)}. Expected: roll_number, name, email.",
                    }
                ],
                "can_commit": False,
            }

        existing_regs = self.cbt_repo.list_registrations_by_session(session_id)
        existing_rolls = {r.roll_number.strip().upper() for r in existing_regs}
        existing_user_ids = {r.user_id for r in existing_regs}

        seen_rolls: set[str] = set()
        seen_emails: set[str] = set()
        valid_rows: List[Dict[str, str]] = []
        errors: List[Dict[str, Any]] = []

        for idx, raw_row in enumerate(reader, start=2):
            roll = (raw_row.get(field_map["roll_number"]) or "").strip().upper()
            name = " ".join((raw_row.get(field_map["name"]) or "").split())
            email = (raw_row.get(field_map["email"]) or "").strip().lower()

            row_errors: List[str] = []
            if not roll:
                row_errors.append("Blank roll_number")
            if not name:
                row_errors.append("Blank name")
            if not email or not _EMAIL_RE.match(email):
                row_errors.append("Invalid or blank email")

            if roll:
                if roll in seen_rolls:
                    row_errors.append(f"Duplicate roll_number '{roll}' inside CSV")
                elif roll in existing_rolls:
                    row_errors.append(f"Roll number '{roll}' is already enrolled in this CBT session")

            if email:
                if email in seen_emails:
                    row_errors.append(f"Duplicate email '{email}' inside CSV")
                else:
                    existing_user = self.user_repo.get_by_email(email)
                    if existing_user and existing_user.id in existing_user_ids:
                        row_errors.append(f"Candidate '{email}' is already enrolled in this CBT session")

            if row_errors:
                errors.append({
                    "row_num": idx,
                    "roll_number": roll,
                    "email": email,
                    "reason": "; ".join(row_errors),
                })
            else:
                seen_rolls.add(roll)
                seen_emails.add(email)
                valid_rows.append({"roll_number": roll, "name": name, "email": email})

        if not valid_rows and not errors:
            errors.append({"row_num": 0, "roll_number": "", "email": "", "reason": "No candidate rows found in CSV."})

        return {
            "valid_count": len(valid_rows),
            "error_count": len(errors),
            "valid_rows": valid_rows,
            "errors": errors,
            "can_commit": len(errors) == 0 and len(valid_rows) > 0,
        }

    def import_csv_roster(
        self, ctx: TenantContext, session_id: int, csv_content: str, *, dry_run: bool = False
    ) -> Dict[str, Any]:
        """Validate candidate CSV roster and atomically provision Candidate users & Admit Cards."""
        session, _cfg, quiz = self._get_cbt_session_and_config(session_id, ctx)
        preview = self.preview_csv_roster(session.id, csv_content)

        if dry_run:
            return preview

        if not preview["can_commit"]:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={
                    "message": "CSV roster contains validation or Q06 duplicate errors. Fix before importing.",
                    "errors": preview["errors"],
                },
            )

        institution_id = quiz["institution_id"]
        assert institution_id is not None
        now = datetime.now(timezone.utc).isoformat()
        created_records: List[Dict[str, Any]] = []

        for item in preview["valid_rows"]:
            user = self.user_repo.get_by_email(item["email"])
            if user is None:
                user = User(
                    email=item["email"],
                    password_hash=hash_password(secrets.token_urlsafe(12)),
                    name=item["name"],
                    role="cbt_candidate",
                    platform_role="user",
                    login_count=0,
                    created_at=now,
                )
                self.db.add(user)
                self.db.flush()

            existing_mem = self.inst_repo.get_membership(user.id, institution_id)
            if existing_mem is None:
                self.inst_repo.create_membership(
                    user_id=user.id,
                    institution_id=institution_id,
                    role="cbt_candidate",
                    status="active",
                    invited_by_user_id=ctx.user.id,
                    commit=False,
                )

            admit_code = self._unique_admit_code(session.session_code)
            reg = self.cbt_repo.create_registration(
                session_id=session.id,
                institution_id=institution_id,
                user_id=user.id,
                roll_number=item["roll_number"],
                admit_code=admit_code,
                eligibility_status="enrolled",
                commit=False,
            )
            created_records.append({
                "registration_id": reg.id,
                "roll_number": reg.roll_number,
                "name": user.name,
                "email": user.email,
                "admit_code": reg.admit_code,
                "eligibility_status": reg.eligibility_status,
            })

        self.sub_repo.create_audit_log(
            actor_user_id=ctx.user.id,
            institution_id=institution_id,
            action="cbt.roster_imported",
            target_type="session",
            target_id=str(session.id),
            details={"imported_count": len(created_records)},
            commit=False,
        )
        self.db.commit()
        return {
            "imported_count": len(created_records),
            "registrations": created_records,
            "can_commit": True,
            "error_count": 0,
            "errors": [],
        }

    # =========================================================================
    # Open Candidate Self-Registration & Exam Controller Approval
    # =========================================================================
    def open_register_candidate(
        self,
        session_code: str,
        payload: CBTOpenRegisterRequest,
        *,
        current_user: Optional[User] = None,
    ) -> CBTRegistration:
        """Allow verified candidate enrollment for CBT exams configured with open_registration_enabled."""
        session = self.session_repo.get_session_by_code(session_code)
        if not session:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="CBT session not found.")
        cfg = self.cbt_repo.get_config_by_session_id(session.id)
        if not cfg:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Not a Real CBT session.")
        if not cfg.open_registration_enabled:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Open candidate registration is closed for this CBT exam. Contact your Exam Controller.",
            )

        now_dt = datetime.now(timezone.utc)
        if now_dt >= parse_utc_iso_string(cfg.scheduled_start_utc):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Candidate registration window closed when the exam started.",
            )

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
                        detail="Account already exists for this email. Supply your password to enroll.",
                    )
                user = existing_user
            else:
                if not payload.name or not payload.name.strip():
                    raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Full name is required.")
                if not payload.password or len(payload.password) < 6:
                    raise HTTPException(
                        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                        detail="Password must be at least 6 characters.",
                    )
                user = User(
                    email=clean_email,
                    password_hash=hash_password(payload.password),
                    name=payload.name.strip(),
                    role="cbt_candidate",
                    platform_role="user",
                    login_count=0,
                    created_at=now_dt.isoformat(),
                )
                self.db.add(user)
                self.db.flush()

        # Q06 duplicate checks per CBT session
        if self.cbt_repo.get_registration_by_session_and_user(session.id, user.id):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="You are already registered for this CBT session.",
            )
        if self.cbt_repo.get_registration_by_session_and_roll(session.id, payload.roll_number):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Roll number '{payload.roll_number}' is already registered in this CBT session.",
            )

        quiz = self.quiz_repo.get_by_id(session.quiz_id)
        assert quiz and quiz["institution_id"] is not None
        institution_id = quiz["institution_id"]

        if not self.inst_repo.get_membership(user.id, institution_id):
            self.inst_repo.create_membership(
                user_id=user.id,
                institution_id=institution_id,
                role="cbt_candidate",
                status="active",
                commit=False,
            )

        reg = self.cbt_repo.create_registration(
            session_id=session.id,
            institution_id=institution_id,
            user_id=user.id,
            roll_number=payload.roll_number,
            admit_code=self._unique_admit_code(session.session_code),
            eligibility_status="pending_approval",
            commit=False,
        )
        self.db.commit()
        self.db.refresh(reg)
        return reg

    def review_registration(
        self,
        ctx: TenantContext,
        session_id: int,
        registration_id: int,
        eligibility_status: str,
    ) -> CBTRegistration:
        session, _cfg, quiz = self._get_cbt_session_and_config(session_id, ctx)
        reg = self.cbt_repo.get_registration_by_id(registration_id)
        if not reg or reg.session_id != session.id:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Candidate registration not found.")

        updated = self.cbt_repo.update_registration_status(reg, eligibility_status, commit=False)
        self.sub_repo.create_audit_log(
            actor_user_id=ctx.user.id,
            institution_id=quiz["institution_id"],
            action="cbt.registration_reviewed",
            target_type="cbt_registration",
            target_id=str(reg.id),
            details={"roll_number": reg.roll_number, "eligibility_status": eligibility_status},
            commit=False,
        )
        self.db.commit()
        self.db.refresh(updated)
        return updated

    # =========================================================================
    # Admit Cards & Time-Window Check-In Verification
    # =========================================================================
    def get_admit_card(self, admit_code: str) -> Dict[str, Any]:
        reg = self.cbt_repo.get_registration_by_admit_code(admit_code)
        if not reg:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Admit Card not found.")
        session = self.session_repo.get_session_by_id(reg.session_id)
        cfg = self.cbt_repo.get_config_by_session_id(reg.session_id)
        quiz = self.quiz_repo.get_by_id(session.quiz_id) if session else None
        inst = self.inst_repo.get_by_id(reg.institution_id)
        if not session or not cfg or not quiz or not inst:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Admit Card exam context unavailable.")
        return {
            "registration": reg,
            "candidate": reg.user,
            "session": session,
            "config": cfg,
            "quiz": quiz,
            "institution": inst,
        }

    def verify_candidate_checkin(
        self,
        session_code: str,
        payload: CBTCheckinRequest,
        *,
        current_user: Optional[User] = None,
        now_utc: Optional[datetime] = None,
    ) -> Dict[str, Any]:
        """
        Verify candidate authorization, Admit Code, eligibility status, and strict server UTC exam window.
        Raises HTTP 403 on unauthorized candidates, before start_utc, past late_join_cutoff, or past end_utc.
        """
        session = self.session_repo.get_session_by_code(session_code)
        if not session:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="CBT session not found.")
        cfg = self.cbt_repo.get_config_by_session_id(session.id)
        if not cfg:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Not a Real CBT session.")

        if session.status == "ended":
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="This CBT session has been closed.")

        reg = self.cbt_repo.get_registration_by_admit_code(payload.admit_code)
        if not reg or reg.session_id != session.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Invalid Admit Code or you are not registered on this CBT roster.",
            )

        if current_user is not None and reg.user_id != current_user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="This Admit Code belongs to a different candidate account.",
            )

        if payload.roll_number and payload.roll_number.strip().upper() != reg.roll_number:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Roll number does not match the Admit Code on roster.",
            )

        if reg.eligibility_status in ("pending_approval", "rejected", "disqualified", "submitted", "force_submitted"):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Candidate check-in blocked (current eligibility status: '{reg.eligibility_status}').",
            )

        current_time = now_utc or datetime.now(timezone.utc)
        start_dt = parse_utc_iso_string(cfg.scheduled_start_utc)
        end_dt = parse_utc_iso_string(cfg.scheduled_end_utc)
        cutoff_dt = start_dt + timedelta(minutes=cfg.late_join_cutoff_minutes)

        if current_time < start_dt:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Exam window has not opened yet. Scheduled start: {cfg.scheduled_start_utc}.",
            )
        if current_time > end_dt:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Exam window has closed.",
            )
        if reg.eligibility_status == "enrolled" and current_time > cutoff_dt:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Late entry cutoff ({cfg.late_join_cutoff_minutes} min after start) has passed.",
            )

        if reg.eligibility_status == "enrolled":
            reg = self.cbt_repo.update_registration_status(reg, "checked_in")

        return {
            "checked_in": True,
            "session_id": session.id,
            "session_code": session.session_code,
            "registration_id": reg.id,
            "roll_number": reg.roll_number,
            "admit_code": reg.admit_code,
            "eligibility_status": reg.eligibility_status,
            "duration_minutes": cfg.duration_minutes,
            "scheduled_end_utc": cfg.scheduled_end_utc,
            "negative_marking_ratio": cfg.negative_marking_ratio,
            "message": "Candidate roster and exam window verified. Real CBT 5-State Exam Runner activates in Phase 5.",
        }
