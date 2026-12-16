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
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend.db_models import CBTExamConfig, CBTRegistration, CBTResponse, Participant, Quiz, Session as QuizSession, Submission, User
from backend.middleware.auth import TenantContext
from backend.models import (
    CBTCheckinRequest,
    CBTOpenRegisterRequest,
    CBTResponseUpsertRequest,
    CBTScheduleCreate,
    ProctorTelemetryRequest,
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
from backend.services.diagnostic_service import build_assessment_diagnostics, export_diagnostic_report
from backend.services.game_service import get_shuffled_options
from backend.services.grading_service import CBT_EVALUATED_STATES, GradingService, clean_score_value
from backend.services.quiz_service import QuizService
from backend.services.quota_service import PlanQuotaService
from backend.services.session_service import generate_session_code
from backend.utils.pdf_export import generate_gradesheet_pdf

_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
CBT_WRITE_GRACE_SECONDS = 5
_ANOMALY_EVENT_TYPES = frozenset({"tab_blur", "fullscreen_exit", "copy_attempt", "disconnected"})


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
        self,
        session_id: int,
        ctx: Optional[TenantContext] = None,
        *,
        allow_proctor: bool = False,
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
            if allow_proctor:
                if not ctx.is_active_member:
                    raise HTTPException(
                        status_code=status.HTTP_403_FORBIDDEN,
                        detail="Active institution membership is required.",
                    )
                if ctx.role not in ("institution_admin", "exam_controller", "proctor"):
                    raise HTTPException(
                        status_code=status.HTTP_403_FORBIDDEN,
                        detail=f"Role '{ctx.role}' is not permitted to access Proctor controls.",
                    )
                if quiz.get("institution_id") != ctx.institution_id:
                    raise HTTPException(
                        status_code=status.HTTP_403_FORBIDDEN,
                        detail="Access denied: this CBT session belongs to another institution.",
                    )
            else:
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
            "message": "Candidate roster and exam window verified. You may now enter the CBT exam console.",
        }

    # =========================================================================
    # Phase 5: Real CBT 5-State Exam Runner, Timer, Autosave & Evaluation
    # =========================================================================
    def _resolve_candidate_session_and_reg(
        self,
        session_code: str,
        *,
        admit_code: Optional[str] = None,
        current_user: Optional[User] = None,
    ) -> Tuple[QuizSession, CBTExamConfig, CBTRegistration]:
        session = self.session_repo.get_session_by_code(session_code)
        if not session:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="CBT session not found.")
        cfg = self.cbt_repo.get_config_by_session_id(session.id)
        if not cfg:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Session is not configured as Real CBT.")

        reg: Optional[CBTRegistration] = None
        if admit_code and admit_code.strip():
            reg = self.cbt_repo.get_registration_by_admit_code(admit_code)
            if not reg or reg.session_id != session.id:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Invalid Admit Code or candidate not registered for this CBT session.",
                )
            if current_user is not None and reg.user_id != current_user.id:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="This Admit Code belongs to a different candidate account.",
                )
        elif current_user is not None:
            reg = self.cbt_repo.get_registration_by_session_and_user(session.id, current_user.id)
            if not reg:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Your account is not registered on this CBT roster.",
                )
        else:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Verified Admit Code or candidate login is required to access this CBT exam.",
            )

        if reg.eligibility_status in ("pending_approval", "rejected", "disqualified"):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Candidate entry blocked (eligibility status: '{reg.eligibility_status}').",
            )
        return session, cfg, reg

    def _compute_timer_bounds(
        self,
        cfg: CBTExamConfig,
        participant: Participant,
        now_utc: Optional[datetime] = None,
    ) -> Tuple[datetime, datetime, int]:
        current_time = now_utc or datetime.now(timezone.utc)
        ext_min = int(getattr(participant, "time_extension_minutes", 0) or 0)
        end_dt = parse_utc_iso_string(cfg.scheduled_end_utc) + timedelta(minutes=ext_min)
        p_deadline = (
            parse_utc_iso_string(participant.server_deadline_utc)
            if participant.server_deadline_utc
            else end_dt
        )
        effective_deadline = min(p_deadline, end_dt)
        remaining = max(0, int((effective_deadline - current_time).total_seconds()))
        return current_time, effective_deadline, remaining

    @staticmethod
    def _build_palette_counts(responses: List[CBTResponse], total_questions: int) -> Dict[str, int]:
        counts = {
            "not_visited": 0,
            "not_answered": 0,
            "answered": 0,
            "marked_review": 0,
            "answered_marked_review": 0,
        }
        seen = 0
        for r in responses:
            seen += 1
            st = r.palette_state if r.palette_state in counts else "not_visited"
            counts[st] += 1
        if seen < total_questions:
            counts["not_visited"] += total_questions - seen
        counts["total"] = total_questions
        counts["attempted_for_evaluation"] = counts["answered"] + counts["answered_marked_review"]
        return counts

    def _format_receipt(
        self,
        session: QuizSession,
        cfg: CBTExamConfig,
        reg: CBTRegistration,
        participant: Participant,
        responses: List[CBTResponse],
        total_questions: int,
        *,
        already_submitted: bool,
    ) -> Dict[str, Any]:
        counts = self._build_palette_counts(responses, total_questions)
        subs = self.session_repo.list_submissions_by_participant(participant.id)
        submitted_at = subs[0].submitted_at if subs else (participant.last_heartbeat_at or participant.joined_at)
        quiz = self.quiz_repo.get_by_id(session.quiz_id)
        return {
            "submitted": True,
            "already_submitted": already_submitted,
            "session_id": session.id,
            "session_code": session.session_code,
            "quiz_title": quiz["title"] if quiz else "",
            "participant_id": participant.id,
            "roll_number": reg.roll_number,
            "admit_code": reg.admit_code,
            "candidate_name": participant.student_name,
            "attempt_status": participant.attempt_status,
            "submitted_at": submitted_at,
            "total_questions": total_questions,
            "attempted_count": counts["attempted_for_evaluation"],
            "marked_review_count": counts["marked_review"],
            "unattempted_count": total_questions - counts["attempted_for_evaluation"],
            "palette_counts": counts,
            "results_published": bool(cfg.results_published),
            "message": (
                "Official exam results have been published by the Exam Controller."
                if cfg.results_published
                else "Exam submitted and locked safely. Marks and answer keys remain withheld until Exam Controller verification."
            ),
        }

    def _finalize_cbt_attempt(
        self,
        session: QuizSession,
        cfg: CBTExamConfig,
        reg: CBTRegistration,
        participant: Participant,
        *,
        attempt_status: str,
        finalized_at: datetime,
    ) -> Tuple[Dict[str, Any], bool]:
        questions = self.question_repo.list_by_quiz(session.quiz_id)
        responses = self.cbt_repo.list_responses_by_participant(participant.id)

        existing_subs = self.session_repo.list_submissions_by_participant(participant.id)
        if participant.attempt_status != "active" or existing_subs:
            return (
                self._format_receipt(
                    session, cfg, reg, participant, responses, len(questions), already_submitted=True
                ),
                True,
            )

        resp_map = {r.question_id: r for r in responses}
        now_iso = finalized_at.isoformat()
        attempted_count = 0

        for q in questions:
            r = resp_map.get(q["id"])
            palette_state = r.palette_state if r else "not_visited"
            selected_answer = r.selected_answer if r else None

            is_correct, awarded, _ = GradingService.evaluate_cbt_response(
                question_type=q["question_type"],
                points=q["points"],
                negative_marking_ratio=cfg.negative_marking_ratio,
                selected_answer=selected_answer,
                correct_answer=q["correct_answer"],
                palette_state=palette_state,
                accepted_answers=q.get("accepted_answers"),
            )

            evaluated_text = (
                (selected_answer or "").strip()
                if palette_state in CBT_EVALUATED_STATES and (selected_answer or "").strip()
                else ""
            )
            if evaluated_text:
                attempted_count += 1

            self.db.add(
                Submission(
                    participant_id=participant.id,
                    question_id=q["id"],
                    answer_text=evaluated_text,
                    is_correct=(1 if is_correct is True else (0 if is_correct is False else None)),
                    points_awarded=float(awarded),
                    submitted_at=now_iso,
                )
            )

        participant.attempt_status = attempt_status
        participant.last_heartbeat_at = now_iso
        if reg.eligibility_status not in ("disqualified", "force_submitted"):
            reg.eligibility_status = "force_submitted" if attempt_status == "force_submitted" else "submitted"
            reg.updated_at = now_iso

        quiz = self.quiz_repo.get_by_id(session.quiz_id)
        if quiz and quiz.get("institution_id") is not None:
            self.sub_repo.create_audit_log(
                actor_user_id=reg.user_id,
                institution_id=quiz["institution_id"],
                action="cbt.attempt_finalized",
                target_type="participant",
                target_id=str(participant.id),
                details={
                    "session_code": session.session_code,
                    "roll_number": reg.roll_number,
                    "attempt_status": attempt_status,
                    "attempted_count": attempted_count,
                    "total_questions": len(questions),
                },
                commit=False,
            )

        try:
            self.db.commit()
            self.db.refresh(participant)
            self.db.refresh(reg)
        except IntegrityError:
            self.db.rollback()
            fresh_participant = self.session_repo.get_participant_by_id(participant.id) or participant
            fresh_reg = self.cbt_repo.get_registration_by_id(reg.id) or reg
            fresh_resps = self.cbt_repo.list_responses_by_participant(fresh_participant.id)
            return (
                self._format_receipt(
                    session, cfg, fresh_reg, fresh_participant, fresh_resps, len(questions), already_submitted=True
                ),
                True,
            )

        return (
            self._format_receipt(
                session, cfg, reg, participant, responses, len(questions), already_submitted=False
            ),
            False,
        )

    def start_or_resume_cbt_attempt(
        self,
        session_code: str,
        *,
        admit_code: Optional[str] = None,
        current_user: Optional[User] = None,
        now_utc: Optional[datetime] = None,
    ) -> Dict[str, Any]:
        """Start a fresh CBT participant session or resume an existing attempt with exact remaining time."""
        session, cfg, reg = self._resolve_candidate_session_and_reg(
            session_code, admit_code=admit_code, current_user=current_user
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

        questions = self.question_repo.list_by_quiz(session.quiz_id)
        question_ids = [q["id"] for q in questions]
        participant = self.session_repo.get_participant_by_session_and_identifier(
            session.id, reg.roll_number
        )

        if participant is None:
            if session.status == "ended" or current_time > end_dt:
                raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Exam window has closed.")
            if reg.eligibility_status in ("submitted", "force_submitted"):
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Your CBT attempt has already been submitted.",
                )
            if reg.eligibility_status == "enrolled" and current_time > cutoff_dt:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail=f"Late entry cutoff ({cfg.late_join_cutoff_minutes} min after start) has passed.",
                )

            PlanQuotaService(self.db).assert_can_join_session(reg.institution_id)
            candidate_deadline = min(current_time + timedelta(minutes=cfg.duration_minutes), end_dt)
            participant = self.session_repo.create_participant(
                session_id=session.id,
                student_name=reg.user.name if reg.user else reg.roll_number,
                student_identifier=reg.roll_number,
                user_id=reg.user_id,
                server_deadline_utc=candidate_deadline.isoformat(),
                last_heartbeat_at=current_time.isoformat(),
                attempt_status="active",
                commit=False,
            )
            self.db.flush()
            self.cbt_repo.seed_initial_responses(participant.id, question_ids, commit=False)
            self.cbt_repo.update_registration_status(reg, "in_progress", commit=False)
            self.db.commit()
            self.db.refresh(participant)
            self.db.refresh(reg)
        else:
            self.cbt_repo.seed_initial_responses(participant.id, question_ids, commit=False)
            if participant.attempt_status == "active":
                _, effective_deadline, _ = self._compute_timer_bounds(cfg, participant, current_time)
                if session.status == "ended" or current_time > effective_deadline + timedelta(seconds=CBT_WRITE_GRACE_SECONDS):
                    receipt, _ = self._finalize_cbt_attempt(
                        session,
                        cfg,
                        reg,
                        participant,
                        attempt_status="expired_auto_submitted",
                        finalized_at=effective_deadline,
                    )
                    return {
                        "already_submitted": True,
                        "receipt": receipt,
                        "attempt_status": participant.attempt_status,
                        "session_code": session.session_code,
                        "participant_id": participant.id,
                        "roll_number": reg.roll_number,
                        "admit_code": reg.admit_code,
                        "remaining_seconds": 0,
                    }
                participant.last_heartbeat_at = current_time.isoformat()
                if reg.eligibility_status in ("enrolled", "checked_in"):
                    self.cbt_repo.update_registration_status(reg, "in_progress", commit=False)
                self.db.commit()

        responses = self.cbt_repo.list_responses_by_participant(participant.id)
        if participant.attempt_status != "active":
            receipt = self._format_receipt(
                session, cfg, reg, participant, responses, len(questions), already_submitted=True
            )
            return {
                "already_submitted": True,
                "receipt": receipt,
                "attempt_status": participant.attempt_status,
                "session_code": session.session_code,
                "participant_id": participant.id,
                "roll_number": reg.roll_number,
                "admit_code": reg.admit_code,
                "remaining_seconds": 0,
            }

        _, effective_deadline, remaining_seconds = self._compute_timer_bounds(cfg, participant, current_time)
        resp_map = {r.question_id: r for r in responses}
        quiz = self.quiz_repo.get_by_id(session.quiz_id)

        sanitized_questions: List[Dict[str, Any]] = []
        for idx, q in enumerate(questions):
            raw_options = q.get("options")
            shuffled = (
                get_shuffled_options(raw_options, participant.id, q["id"])
                if raw_options
                else raw_options
            )
            saved = resp_map.get(q["id"])
            sanitized_questions.append({
                "id": q["id"],
                "index": idx,
                "question_text": q["question_text"],
                "question_type": q["question_type"],
                "options": shuffled,
                "points": q["points"],
                "order_index": q["order_index"],
                "selected_answer": saved.selected_answer if saved else None,
                "palette_state": saved.palette_state if saved else "not_visited",
                "time_spent_sec": saved.time_spent_sec if saved else 0,
            })

        return {
            "already_submitted": False,
            "session_id": session.id,
            "session_code": session.session_code,
            "quiz_id": session.quiz_id,
            "quiz_title": quiz["title"] if quiz else "",
            "participant_id": participant.id,
            "registration_id": reg.id,
            "roll_number": reg.roll_number,
            "admit_code": reg.admit_code,
            "candidate_name": participant.student_name,
            "attempt_status": participant.attempt_status,
            "duration_minutes": cfg.duration_minutes,
            "negative_marking_ratio": cfg.negative_marking_ratio,
            "scheduled_start_utc": cfg.scheduled_start_utc,
            "scheduled_end_utc": cfg.scheduled_end_utc,
            "server_deadline_utc": effective_deadline.isoformat(),
            "server_now_utc": current_time.isoformat(),
            "remaining_seconds": remaining_seconds,
            "results_published": bool(cfg.results_published),
            "questions": sanitized_questions,
            "palette_counts": self._build_palette_counts(responses, len(questions)),
        }

    def upsert_cbt_response(
        self,
        session_code: str,
        payload: CBTResponseUpsertRequest,
        *,
        admit_code: Optional[str] = None,
        current_user: Optional[User] = None,
        now_utc: Optional[datetime] = None,
    ) -> Dict[str, Any]:
        """Q06-safe autosave UPSERT for one question response with authoritative UTC deadline check."""
        effective_admit = payload.admit_code or admit_code
        session, cfg, reg = self._resolve_candidate_session_and_reg(
            session_code, admit_code=effective_admit, current_user=current_user
        )
        participant = self.session_repo.get_participant_by_session_and_identifier(
            session.id, reg.roll_number
        )
        if participant is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="CBT attempt has not been started yet.",
            )
        if participant.attempt_status != "active":
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Exam attempt is locked (status: '{participant.attempt_status}').",
            )

        current_time, effective_deadline, remaining_seconds = self._compute_timer_bounds(
            cfg, participant, now_utc
        )
        if session.status == "ended" or current_time > effective_deadline + timedelta(seconds=CBT_WRITE_GRACE_SECONDS):
            self._finalize_cbt_attempt(
                session,
                cfg,
                reg,
                participant,
                attempt_status="expired_auto_submitted",
                finalized_at=effective_deadline,
            )
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Exam timer expired; your saved answers were automatically submitted.",
            )

        questions = self.question_repo.list_by_quiz(session.quiz_id)
        question_ids = {q["id"] for q in questions}
        if payload.question_id not in question_ids:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Question does not belong to this CBT quiz.",
            )

        clean_ans = (payload.selected_answer or "").strip() or None
        palette_state = payload.palette_state
        if clean_ans is None:
            if palette_state == "answered":
                palette_state = "not_answered"
            elif palette_state == "answered_marked_review":
                palette_state = "marked_review"
        else:
            if palette_state == "marked_review":
                palette_state = "answered_marked_review"
            elif palette_state == "not_visited":
                palette_state = "not_answered"

        saved = self.cbt_repo.upsert_response(
            participant.id,
            payload.question_id,
            selected_answer=clean_ans,
            palette_state=palette_state,
            time_spent_sec=payload.time_spent_sec,
            commit=False,
        )
        participant.last_heartbeat_at = current_time.isoformat()
        self.db.commit()
        self.db.refresh(saved)

        all_resps = self.cbt_repo.list_responses_by_participant(participant.id)
        return {
            "saved": True,
            "question_id": saved.question_id,
            "selected_answer": saved.selected_answer,
            "palette_state": saved.palette_state,
            "time_spent_sec": saved.time_spent_sec,
            "updated_at": saved.updated_at,
            "remaining_seconds": remaining_seconds,
            "server_now_utc": current_time.isoformat(),
            "palette_counts": self._build_palette_counts(all_resps, len(questions)),
        }

    def heartbeat_cbt_attempt(
        self,
        session_code: str,
        *,
        admit_code: Optional[str] = None,
        current_user: Optional[User] = None,
        now_utc: Optional[datetime] = None,
    ) -> Dict[str, Any]:
        """Synchronize candidate timer against authoritative server UTC deadline and auto-finalize on expiry."""
        session, cfg, reg = self._resolve_candidate_session_and_reg(
            session_code, admit_code=admit_code, current_user=current_user
        )
        participant = self.session_repo.get_participant_by_session_and_identifier(
            session.id, reg.roll_number
        )
        if participant is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="CBT attempt has not been started yet.",
            )

        current_time, effective_deadline, remaining_seconds = self._compute_timer_bounds(
            cfg, participant, now_utc
        )
        if participant.attempt_status == "active" and (
            session.status == "ended"
            or current_time > effective_deadline + timedelta(seconds=CBT_WRITE_GRACE_SECONDS)
        ):
            self._finalize_cbt_attempt(
                session,
                cfg,
                reg,
                participant,
                attempt_status="expired_auto_submitted",
                finalized_at=effective_deadline,
            )
            return {
                "attempt_status": "expired_auto_submitted",
                "remaining_seconds": 0,
                "server_now_utc": current_time.isoformat(),
                "server_deadline_utc": effective_deadline.isoformat(),
                "expired": True,
            }

        if participant.attempt_status == "active":
            participant.last_heartbeat_at = current_time.isoformat()
            self.db.commit()

        events = self.cbt_repo.list_proctor_events_by_participant(participant.id)
        warnings = [
            ev.details["message"]
            for ev in events
            if ev.event_type == "warning_issued" and ev.details and ev.details.get("message")
        ]

        return {
            "attempt_status": participant.attempt_status,
            "remaining_seconds": remaining_seconds if participant.attempt_status == "active" else 0,
            "server_now_utc": current_time.isoformat(),
            "server_deadline_utc": effective_deadline.isoformat(),
            "time_extension_minutes": int(getattr(participant, "time_extension_minutes", 0) or 0),
            "warnings": warnings,
            "expired": participant.attempt_status != "active",
        }

    def submit_cbt_attempt(
        self,
        session_code: str,
        *,
        admit_code: Optional[str] = None,
        current_user: Optional[User] = None,
        now_utc: Optional[datetime] = None,
    ) -> Dict[str, Any]:
        """Finalize and evaluate a candidate CBT attempt idempotently, concealing marks until published."""
        session, cfg, reg = self._resolve_candidate_session_and_reg(
            session_code, admit_code=admit_code, current_user=current_user
        )
        participant = self.session_repo.get_participant_by_session_and_identifier(
            session.id, reg.roll_number
        )
        if participant is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="CBT attempt has not been started yet.",
            )

        current_time, effective_deadline, _ = self._compute_timer_bounds(cfg, participant, now_utc)
        target_status = (
            "expired_auto_submitted"
            if (session.status == "ended" or current_time > effective_deadline + timedelta(seconds=CBT_WRITE_GRACE_SECONDS))
            else "submitted"
        )
        finalized_at = effective_deadline if target_status == "expired_auto_submitted" else current_time

        receipt, _ = self._finalize_cbt_attempt(
            session,
            cfg,
            reg,
            participant,
            attempt_status=target_status,
            finalized_at=finalized_at,
        )
        return receipt

    def get_cbt_submission_receipt(
        self,
        session_code: str,
        *,
        admit_code: Optional[str] = None,
        current_user: Optional[User] = None,
        now_utc: Optional[datetime] = None,
    ) -> Dict[str, Any]:
        """Fetch concealed candidate receipt after CBT submission or timer expiration."""
        session, cfg, reg = self._resolve_candidate_session_and_reg(
            session_code, admit_code=admit_code, current_user=current_user
        )
        participant = self.session_repo.get_participant_by_session_and_identifier(
            session.id, reg.roll_number
        )
        if participant is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="No exam attempt found for this candidate.",
            )

        current_time, effective_deadline, _ = self._compute_timer_bounds(cfg, participant, now_utc)
        if participant.attempt_status == "active":
            if session.status == "ended" or current_time > effective_deadline + timedelta(seconds=CBT_WRITE_GRACE_SECONDS):
                receipt, _ = self._finalize_cbt_attempt(
                    session,
                    cfg,
                    reg,
                    participant,
                    attempt_status="expired_auto_submitted",
                    finalized_at=effective_deadline,
                )
                return receipt
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Exam attempt is still active and has not been submitted yet.",
            )

        questions = self.question_repo.list_by_quiz(session.quiz_id)
        responses = self.cbt_repo.list_responses_by_participant(participant.id)
        return self._format_receipt(
            session, cfg, reg, participant, responses, len(questions), already_submitted=True
        )

    # =========================================================================
    # Phase 6: Live Browser Proctoring, Moderation & Controller Publishing
    # =========================================================================
    def record_proctor_telemetry(
        self,
        session_code: str,
        payload: ProctorTelemetryRequest,
        *,
        admit_code: Optional[str] = None,
        current_user: Optional[User] = None,
        now_utc: Optional[datetime] = None,
    ) -> Dict[str, Any]:
        """Log non-invasive browser integrity telemetry for an active Real CBT attempt."""
        effective_admit = payload.admit_code or admit_code
        session, _cfg, reg = self._resolve_candidate_session_and_reg(
            session_code, admit_code=effective_admit, current_user=current_user
        )
        participant = self.session_repo.get_participant_by_session_and_identifier(
            session.id, reg.roll_number
        )
        if participant is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="CBT attempt has not been started yet.",
            )
        if participant.attempt_status != "active":
            return {"recorded": False, "reason": f"Attempt already {participant.attempt_status}"}

        current_time = now_utc or datetime.now(timezone.utc)
        ev = self.cbt_repo.create_proctor_event(
            session_id=session.id,
            participant_id=participant.id,
            event_type=payload.event_type,
            details=payload.details,
            occurred_at=current_time.isoformat(),
        )
        return {
            "recorded": True,
            "event_id": ev.id,
            "event_type": ev.event_type,
            "occurred_at": ev.occurred_at,
        }

    def _get_session_participant_or_404(
        self, session_id: int, participant_id: int
    ) -> Tuple[Participant, Optional[CBTRegistration]]:
        participant = self.session_repo.get_participant_by_id(participant_id)
        if not participant or participant.session_id != session_id:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="CBT candidate participant not found in this session.",
            )
        reg = self.cbt_repo.get_registration_by_session_and_roll(
            session_id, participant.student_identifier
        )
        return participant, reg

    def get_proctor_console_data(
        self,
        ctx: TenantContext,
        session_id: int,
        *,
        now_utc: Optional[datetime] = None,
    ) -> Dict[str, Any]:
        """Aggregate live candidate connection status, heartbeat age, and integrity anomalies."""
        session, cfg, quiz = self._get_cbt_session_and_config(session_id, ctx, allow_proctor=True)
        current_time = now_utc or datetime.now(timezone.utc)
        regs = self.cbt_repo.list_registrations_by_session(session.id)
        participants = self.session_repo.list_participants_by_session(session.id)
        events = self.cbt_repo.list_proctor_events_by_session(session.id)

        part_by_roll = {p.student_identifier: p for p in participants}
        part_by_id = {p.id: p for p in participants}
        events_by_part: Dict[int, List[Any]] = {}
        for ev in events:
            events_by_part.setdefault(ev.participant_id, []).append(ev)

        candidate_rows: List[Dict[str, Any]] = []
        counts = {"total_roster": len(regs), "online": 0, "stale": 0, "offline": 0, "submitted": 0, "not_started": 0, "total_anomalies": 0}

        for r in regs:
            p = part_by_roll.get(r.roll_number)
            p_events = events_by_part.get(p.id, []) if p else []
            anomaly_cnt = sum(1 for e in p_events if e.event_type in _ANOMALY_EVENT_TYPES)
            warning_cnt = sum(1 for e in p_events if e.event_type == "warning_issued")
            counts["total_anomalies"] += anomaly_cnt

            if p is None:
                conn_state = "not_started"
                hb_age: Optional[int] = None
                rem_sec = cfg.duration_minutes * 60
                attempt_st = r.eligibility_status
                ext_min = 0
                counts["not_started"] += 1
            elif p.attempt_status != "active":
                conn_state = "submitted"
                hb_age = None
                rem_sec = 0
                attempt_st = p.attempt_status
                ext_min = int(getattr(p, "time_extension_minutes", 0) or 0)
                counts["submitted"] += 1
            else:
                _, _, rem_sec = self._compute_timer_bounds(cfg, p, current_time)
                ext_min = int(getattr(p, "time_extension_minutes", 0) or 0)
                attempt_st = p.attempt_status
                if p.last_heartbeat_at:
                    hb_dt = parse_utc_iso_string(p.last_heartbeat_at)
                    hb_age = max(0, int((current_time - hb_dt).total_seconds()))
                else:
                    hb_age = 999
                if hb_age <= 45:
                    conn_state = "online"
                    counts["online"] += 1
                elif hb_age <= 120:
                    conn_state = "stale"
                    counts["stale"] += 1
                else:
                    conn_state = "offline"
                    counts["offline"] += 1

            candidate_rows.append({
                "registration_id": r.id,
                "participant_id": p.id if p else None,
                "roll_number": r.roll_number,
                "candidate_name": r.user.name if r.user else r.roll_number,
                "email": r.user.email if r.user else "",
                "admit_code": r.admit_code,
                "eligibility_status": r.eligibility_status,
                "attempt_status": attempt_st,
                "connection_state": conn_state,
                "heartbeat_age_seconds": hb_age,
                "remaining_seconds": rem_sec,
                "time_extension_minutes": ext_min,
                "warning_count": warning_cnt,
                "anomaly_count": anomaly_cnt,
            })

        recent_events = [
            {
                "id": e.id,
                "participant_id": e.participant_id,
                "roll_number": part_by_id[e.participant_id].student_identifier if e.participant_id in part_by_id else "",
                "candidate_name": part_by_id[e.participant_id].student_name if e.participant_id in part_by_id else "",
                "event_type": e.event_type,
                "details": e.details,
                "occurred_at": e.occurred_at,
            }
            for e in events[:50]
        ]

        return {
            "session_id": session.id,
            "session_code": session.session_code,
            "status": session.status,
            "quiz_id": quiz["id"],
            "quiz_title": quiz["title"],
            "config": cfg,
            "summary": counts,
            "candidates": candidate_rows,
            "recent_events": recent_events,
        }

    def issue_proctor_warning(
        self,
        ctx: TenantContext,
        session_id: int,
        participant_id: int,
        message: str,
    ) -> Dict[str, Any]:
        """Issue an audited live warning to an exam candidate."""
        session, _cfg, quiz = self._get_cbt_session_and_config(session_id, ctx, allow_proctor=True)
        participant, _ = self._get_session_participant_or_404(session.id, participant_id)
        now_iso = datetime.now(timezone.utc).isoformat()
        ev = self.cbt_repo.create_proctor_event(
            session_id=session.id,
            participant_id=participant.id,
            event_type="warning_issued",
            details={"message": message, "by_user_id": ctx.user.id, "by_name": ctx.user.name},
            occurred_at=now_iso,
            commit=False,
        )
        self.sub_repo.create_audit_log(
            actor_user_id=ctx.user.id,
            institution_id=quiz["institution_id"],
            action="cbt.proctor_warning",
            target_type="participant",
            target_id=str(participant.id),
            details={"session_id": session.id, "roll_number": participant.student_identifier, "message": message},
            commit=False,
        )
        self.db.commit()
        return {"warned": True, "event_id": ev.id, "participant_id": participant.id, "message": message}

    def extend_candidate_time(
        self,
        ctx: TenantContext,
        session_id: int,
        participant_id: int,
        extra_minutes: int,
        reason: str,
        *,
        now_utc: Optional[datetime] = None,
    ) -> Dict[str, Any]:
        """Extend an active candidate's authoritative server timer with mandatory audit reason."""
        session, cfg, quiz = self._get_cbt_session_and_config(session_id, ctx, allow_proctor=True)
        participant, _ = self._get_session_participant_or_404(session.id, participant_id)
        if participant.attempt_status != "active":
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Cannot extend time because candidate attempt is already '{participant.attempt_status}'.",
            )

        current_time, current_effective_deadline, _ = self._compute_timer_bounds(cfg, participant, now_utc)
        base_deadline = max(current_effective_deadline, current_time)
        new_deadline = base_deadline + timedelta(minutes=extra_minutes)

        participant.time_extension_minutes = int(getattr(participant, "time_extension_minutes", 0) or 0) + extra_minutes
        participant.server_deadline_utc = new_deadline.isoformat()

        now_iso = current_time.isoformat()
        self.cbt_repo.create_proctor_event(
            session_id=session.id,
            participant_id=participant.id,
            event_type="time_extended",
            details={
                "extra_minutes": extra_minutes,
                "reason": reason,
                "new_deadline_utc": participant.server_deadline_utc,
                "by_user_id": ctx.user.id,
            },
            occurred_at=now_iso,
            commit=False,
        )
        self.sub_repo.create_audit_log(
            actor_user_id=ctx.user.id,
            institution_id=quiz["institution_id"],
            action="cbt.proctor_time_extended",
            target_type="participant",
            target_id=str(participant.id),
            details={
                "session_id": session.id,
                "roll_number": participant.student_identifier,
                "extra_minutes": extra_minutes,
                "reason": reason,
            },
            commit=False,
        )
        self.db.commit()
        _, _, new_rem = self._compute_timer_bounds(cfg, participant, current_time)
        return {
            "extended": True,
            "participant_id": participant.id,
            "extra_minutes": extra_minutes,
            "total_extension_minutes": participant.time_extension_minutes,
            "server_deadline_utc": participant.server_deadline_utc,
            "remaining_seconds": new_rem,
        }

    def force_submit_candidate(
        self,
        ctx: TenantContext,
        session_id: int,
        participant_id: int,
        reason: str,
        *,
        disqualify: bool = False,
        now_utc: Optional[datetime] = None,
    ) -> Dict[str, Any]:
        """Force-submit an active candidate immediately (and optionally disqualify) with audit logging."""
        session, cfg, quiz = self._get_cbt_session_and_config(session_id, ctx, allow_proctor=True)
        participant, reg = self._get_session_participant_or_404(session.id, participant_id)
        if reg is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Roster registration not found.")

        current_time = now_utc or datetime.now(timezone.utc)
        if participant.attempt_status == "active":
            self._finalize_cbt_attempt(
                session,
                cfg,
                reg,
                participant,
                attempt_status="force_submitted",
                finalized_at=current_time,
            )
        elif not disqualify:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Candidate attempt is already finalized ('{participant.attempt_status}').",
            )

        if disqualify:
            self.cbt_repo.update_registration_status(reg, "disqualified", commit=False)

        now_iso = current_time.isoformat()
        self.cbt_repo.create_proctor_event(
            session_id=session.id,
            participant_id=participant.id,
            event_type="force_submitted",
            details={"reason": reason, "disqualify": disqualify, "by_user_id": ctx.user.id},
            occurred_at=now_iso,
            commit=False,
        )
        self.sub_repo.create_audit_log(
            actor_user_id=ctx.user.id,
            institution_id=quiz["institution_id"],
            action="cbt.proctor_force_submitted",
            target_type="participant",
            target_id=str(participant.id),
            details={
                "session_id": session.id,
                "roll_number": participant.student_identifier,
                "disqualify": disqualify,
                "reason": reason,
            },
            commit=False,
        )
        self.db.commit()
        return {
            "force_submitted": True,
            "participant_id": participant.id,
            "attempt_status": participant.attempt_status,
            "eligibility_status": reg.eligibility_status,
            "disqualified": reg.eligibility_status == "disqualified",
        }

    def get_controller_analytics_and_gradebook(
        self, ctx: TenantContext, session_id: int
    ) -> Dict[str, Any]:
        """Compute full CBT candidate gradebook, anomaly summary, and item difficulty stats for Controller review."""
        session, cfg, quiz = self._get_cbt_session_and_config(session_id, ctx)
        regs = self.cbt_repo.list_registrations_by_session(session.id)
        participants = self.session_repo.list_participants_by_session(session.id)
        questions = self.question_repo.list_by_quiz(session.quiz_id)
        submissions = self.session_repo.list_submissions_by_session(session.id)
        events = self.cbt_repo.list_proctor_events_by_session(session.id)

        part_by_roll = {p.student_identifier: p for p in participants}
        subs_by_part: Dict[int, List[Submission]] = {}
        for s in submissions:
            subs_by_part.setdefault(s.participant_id, []).append(s)
        events_by_part: Dict[int, List[Any]] = {}
        for e in events:
            events_by_part.setdefault(e.participant_id, []).append(e)

        max_score = sum(q["points"] for q in questions)
        gradebook: List[Dict[str, Any]] = []
        active_scores: List[float] = []
        completed_count = 0

        for r in regs:
            p = part_by_roll.get(r.roll_number)
            p_subs = subs_by_part.get(p.id, []) if p else []
            p_events = events_by_part.get(p.id, []) if p else []
            anomaly_cnt = sum(1 for e in p_events if e.event_type in _ANOMALY_EVENT_TYPES)
            warning_cnt = sum(1 for e in p_events if e.event_type == "warning_issued")

            attempted_cnt = sum(1 for s in p_subs if (s.answer_text or "").strip())
            correct_cnt = sum(1 for s in p_subs if s.is_correct == 1)
            wrong_cnt = sum(1 for s in p_subs if s.is_correct == 0)

            if r.eligibility_status == "disqualified":
                raw_score = 0
                pct = 0.0
            else:
                raw_score = clean_score_value(sum(s.points_awarded for s in p_subs))
                pct = round((float(raw_score) / max_score * 100), 1) if max_score > 0 and p_subs else 0.0

            if p and p.attempt_status != "active":
                completed_count += 1
                active_scores.append(float(raw_score))

            gradebook.append({
                "registration_id": r.id,
                "participant_id": p.id if p else None,
                "roll_number": r.roll_number,
                "candidate_name": r.user.name if r.user else r.roll_number,
                "email": r.user.email if r.user else "",
                "admit_code": r.admit_code,
                "eligibility_status": r.eligibility_status,
                "attempt_status": p.attempt_status if p else r.eligibility_status,
                "attempted_count": attempted_cnt,
                "correct_count": correct_cnt,
                "wrong_count": wrong_cnt,
                "score": raw_score,
                "max_score": max_score,
                "percentage": pct,
                "anomaly_count": anomaly_cnt,
                "warning_count": warning_cnt,
            })

        item_stats: List[Dict[str, Any]] = []
        for q in questions:
            q_subs = [s for s in submissions if s.question_id == q["id"] and s.is_correct is not None]
            correct_q = sum(1 for s in q_subs if s.is_correct == 1)
            acc = round((correct_q / len(q_subs) * 100), 1) if q_subs else 0.0
            item_stats.append({
                "question_id": q["id"],
                "question_text": q["question_text"],
                "question_type": q["question_type"],
                "points": q["points"],
                "attempted": len(q_subs),
                "correct": correct_q,
                "accuracy_rate": acc,
            })

        return {
            "session_id": session.id,
            "session_code": session.session_code,
            "quiz_title": quiz["title"],
            "results_published": bool(cfg.results_published),
            "published_at": cfg.published_at,
            "max_score": max_score,
            "total_registered": len(regs),
            "completed_count": completed_count,
            "average_score": round(sum(active_scores) / len(active_scores), 2) if active_scores else 0.0,
            "highest_score": clean_score_value(max(active_scores)) if active_scores else 0,
            "total_anomalies": sum(row["anomaly_count"] for row in gradebook),
            "gradebook": gradebook,
            "item_stats": item_stats,
        }

    def publish_official_results(
        self, ctx: TenantContext, session_id: int, *, now_utc: Optional[datetime] = None
    ) -> Dict[str, Any]:
        """Confirm official Exam Controller sign-off and unlock candidate scorecards & exports."""
        session, cfg, quiz = self._get_cbt_session_and_config(session_id, ctx)
        if cfg.results_published:
            return {
                "published": True,
                "already_published": True,
                "session_id": session.id,
                "session_code": session.session_code,
                "published_at": cfg.published_at,
            }

        current_time = now_utc or datetime.now(timezone.utc)
        now_iso = current_time.isoformat()

        # Finalize any timed-out active participants cleanly prior to publication
        for p in self.session_repo.list_participants_by_session(session.id):
            if p.attempt_status == "active":
                _, effective_deadline, _ = self._compute_timer_bounds(cfg, p, current_time)
                if session.status == "ended" or current_time > effective_deadline + timedelta(seconds=CBT_WRITE_GRACE_SECONDS):
                    reg = self.cbt_repo.get_registration_by_session_and_roll(session.id, p.student_identifier)
                    if reg:
                        self._finalize_cbt_attempt(
                            session,
                            cfg,
                            reg,
                            p,
                            attempt_status="expired_auto_submitted",
                            finalized_at=effective_deadline,
                        )

        cfg.results_published = True
        cfg.published_at = now_iso
        cfg.approved_by_controller_id = ctx.user.id
        cfg.updated_at = now_iso

        if current_time >= parse_utc_iso_string(cfg.scheduled_end_utc):
            session.status = "ended"
            session.ended_at = now_iso

        self.sub_repo.create_audit_log(
            actor_user_id=ctx.user.id,
            institution_id=quiz["institution_id"],
            action="cbt.results_published",
            target_type="session",
            target_id=str(session.id),
            details={"session_code": session.session_code, "published_at": now_iso},
            commit=False,
        )
        self.db.commit()
        self.db.refresh(cfg)
        return {
            "published": True,
            "already_published": False,
            "session_id": session.id,
            "session_code": session.session_code,
            "published_at": cfg.published_at,
        }

    def get_candidate_published_result(
        self,
        session_code: str,
        *,
        admit_code: Optional[str] = None,
        current_user: Optional[User] = None,
    ) -> Dict[str, Any]:
        """Return official CBT candidate scorecard strictly after Exam Controller results_published=True."""
        session = self.session_repo.get_session_by_code(session_code)
        if not session:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="CBT session not found.")
        cfg = self.cbt_repo.get_config_by_session_id(session.id)
        if not cfg:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Not a Real CBT session.")
        if not cfg.results_published:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Official CBT results have not been published by the Exam Controller yet.",
            )

        reg: Optional[CBTRegistration] = None
        if admit_code and admit_code.strip():
            reg = self.cbt_repo.get_registration_by_admit_code(admit_code)
            if not reg or reg.session_id != session.id:
                raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Invalid Admit Code.")
            if current_user is not None and reg.user_id != current_user.id:
                raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Admit Code mismatch.")
        elif current_user is not None:
            reg = self.cbt_repo.get_registration_by_session_and_user(session.id, current_user.id)
            if not reg:
                raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Candidate not on roster.")
        else:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Admit Code or login required.")

        participant = self.session_repo.get_participant_by_session_and_identifier(session.id, reg.roll_number)
        if participant is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Candidate attempt not found.")

        questions = self.question_repo.list_by_quiz(session.quiz_id)
        subs = {s.question_id: s for s in self.session_repo.list_submissions_by_participant(participant.id)}
        resps = {r.question_id: r for r in self.cbt_repo.list_responses_by_participant(participant.id)}
        quiz = self.quiz_repo.get_by_id(session.quiz_id)

        max_score = sum(q["points"] for q in questions)
        raw_total = 0.0
        neg_deducted = 0.0
        correct_cnt = 0
        wrong_cnt = 0
        unattempted_cnt = 0
        breakdown: List[Dict[str, Any]] = []

        for q in questions:
            sub = subs.get(q["id"])
            resp = resps.get(q["id"])
            pts = clean_score_value(sub.points_awarded) if sub else 0
            raw_total += float(pts)
            if sub and sub.is_correct == 1:
                correct_cnt += 1
            elif sub and sub.is_correct == 0:
                wrong_cnt += 1
                if float(pts) < 0:
                    neg_deducted += abs(float(pts))
            else:
                unattempted_cnt += 1

            breakdown.append({
                "question_id": q["id"],
                "question_text": q["question_text"],
                "submitted_answer": sub.answer_text if sub else "",
                "correct_answer": q["correct_answer"],
                "accepted_answers": q.get("accepted_answers"),
                "is_correct": (bool(sub.is_correct) if (sub and sub.is_correct is not None) else None),
                "points_awarded": pts,
                "max_points": q["points"],
                "palette_state": resp.palette_state if resp else "not_visited",
            })

        disqualified = reg.eligibility_status == "disqualified"
        final_score = 0 if disqualified else clean_score_value(raw_total)
        pct = 0.0 if disqualified else (round((float(final_score) / max_score * 100), 1) if max_score > 0 else 0.0)

        return {
            "session_code": session.session_code,
            "quiz_title": quiz["title"] if quiz else "",
            "candidate_name": participant.student_name,
            "roll_number": reg.roll_number,
            "admit_code": reg.admit_code,
            "attempt_status": participant.attempt_status,
            "eligibility_status": reg.eligibility_status,
            "disqualified": disqualified,
            "results_published": True,
            "published_at": cfg.published_at,
            "negative_marking_ratio": cfg.negative_marking_ratio,
            "total_score": final_score,
            "max_score": max_score,
            "percentage": pct,
            "correct_count": correct_cnt,
            "wrong_count": wrong_cnt,
            "unattempted_count": unattempted_cnt,
            "negative_marks_deducted": clean_score_value(neg_deducted),
            "breakdown": breakdown,
        }

    def build_cbt_gradesheet_csv(self, ctx: TenantContext, session_id: int) -> Tuple[str, bytes]:
        """Generate official RFC-4180 CSV grade sheet for a scheduled/completed CBT session."""
        data = self.get_controller_analytics_and_gradebook(ctx, session_id)
        buf = io.StringIO()
        writer = csv.writer(buf)
        writer.writerow([
            "Roll Number",
            "Candidate Name",
            "Email",
            "Admit Code",
            "Eligibility Status",
            "Attempt Status",
            "Attempted",
            "Correct",
            "Wrong",
            "Score",
            "Max Score",
            "Percentage",
            "Anomalies",
            "Warnings",
        ])
        for row in data["gradebook"]:
            writer.writerow([
                row["roll_number"],
                row["candidate_name"],
                row["email"],
                row["admit_code"],
                row["eligibility_status"],
                row["attempt_status"],
                row["attempted_count"],
                row["correct_count"],
                row["wrong_count"],
                row["score"],
                row["max_score"],
                f"{row['percentage']}%",
                row["anomaly_count"],
                row["warning_count"],
            ])
        filename = f"cbt_{data['session_code']}_gradesheet.csv"
        return filename, buf.getvalue().encode("utf-8")

    def build_cbt_gradesheet_pdf(self, ctx: TenantContext, session_id: int) -> Tuple[str, bytes]:
        """Generate printable PDF official grade sheet signed off by the Exam Controller."""
        data = self.get_controller_analytics_and_gradebook(ctx, session_id)
        status_label = f"Published ({data['published_at']})" if data["results_published"] else "Pending Verification"
        subtitle = (
            f"Session: {data['session_code']} | Status: {status_label} | "
            f"Completed: {data['completed_count']}/{data['total_registered']} | Avg: {data['average_score']}/{data['max_score']}"
        )
        lines = [
            f"{'ROLL NO':<14} {'NAME':<24} {'STATUS':<14} {'SCORE':<12} {'PCT':<7} {'ANOM'}",
            "=" * 86,
        ]
        for row in data["gradebook"]:
            score_str = f"{row['score']}/{row['max_score']}"
            lines.append(
                f"{str(row['roll_number'])[:13]:<14} "
                f"{str(row['candidate_name'])[:23]:<24} "
                f"{str(row['eligibility_status'])[:13]:<14} "
                f"{score_str[:11]:<12} "
                f"{str(row['percentage']) + '%':<7} "
                f"{row['anomaly_count']}"
            )
        pdf_bytes = generate_gradesheet_pdf(
            title=f"QuizzUp Official CBT Grade Sheet — {data['quiz_title']}",
            subtitle=subtitle,
            lines=lines,
        )
        filename = f"cbt_{data['session_code']}_gradesheet.pdf"
        return filename, pdf_bytes

    def get_controller_diagnostics(self, ctx: TenantContext, session_id: int) -> Dict[str, Any]:
        """Compute Student, Topic, and Question-Type diagnostics for a scheduled Real CBT session."""
        session, cfg, quiz = self._get_cbt_session_and_config(session_id, ctx)
        regs = self.cbt_repo.list_registrations_by_session(session.id)
        participants = self.session_repo.list_participants_by_session(session.id)
        questions = self.question_repo.list_by_quiz(session.quiz_id)
        submissions = self.session_repo.list_submissions_by_session(session.id)

        part_by_roll = {p.student_identifier: p for p in participants}
        subs_by_part: Dict[int, List[Submission]] = {}
        for s in submissions:
            subs_by_part.setdefault(s.participant_id, []).append(s)

        subjects: List[Dict[str, Any]] = []
        for r in regs:
            p = part_by_roll.get(r.roll_number)
            p_subs = subs_by_part.get(p.id, []) if p else []
            disqualified = r.eligibility_status == "disqualified"
            has_attempted = bool(p is not None and (p.attempt_status != "active" or len(p_subs) > 0))
            official_score = (
                0
                if disqualified
                else clean_score_value(sum(s.points_awarded for s in p_subs))
            )
            subjects.append({
                "participant_id": p.id if p else None,
                "display_name": r.user.name if r.user else r.roll_number,
                "identifier": r.roll_number,
                "attempt_status": p.attempt_status if p else r.eligibility_status,
                "has_attempted": has_attempted,
                "disqualified": disqualified,
                "official_score": official_score,
            })

        return build_assessment_diagnostics(
            session_id=session.id,
            session_code=session.session_code,
            quiz_id=quiz["id"],
            quiz_title=quiz["title"],
            quiz_mode=normalize_quiz_mode(quiz.get("mode") or "cbt"),
            questions=questions,
            subjects=subjects,
            submissions=submissions,
            results_published=bool(cfg.results_published),
        )

    def build_cbt_diagnostics_export(
        self, ctx: TenantContext, session_id: int, fmt: str
    ) -> Tuple[str, str, bytes]:
        """Generate RFC-4180 CSV or printable PDF Assessment Diagnostic Report for a CBT session."""
        report = self.get_controller_diagnostics(ctx, session_id)
        return export_diagnostic_report(report, fmt)


