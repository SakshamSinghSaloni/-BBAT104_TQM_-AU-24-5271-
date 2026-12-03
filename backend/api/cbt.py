"""
REST API endpoints for Real CBT Scheduling, Q06 Candidate CSV Import, Admit Cards, and Time-Window Check-In.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.middleware.auth import (
    TenantContext,
    get_tenant_context_optional,
    require_roles,
)
from backend.models import (
    CBTCSVImportRequest,
    CBTCheckinRequest,
    CBTOpenRegisterRequest,
    CBTRegistrationReviewRequest,
    CBTScheduleCreate,
)
from backend.services.cbt_service import CBTService

router = APIRouter(tags=["Real CBT Controller & Roster"])


@router.post("/api/controller/cbt/schedule", response_model=Dict[str, Any], status_code=status.HTTP_201_CREATED)
def schedule_cbt_exam(
    payload: CBTScheduleCreate,
    ctx: TenantContext = Depends(require_roles("exam_controller", "institution_admin")),
    db: Session = Depends(get_db),
):
    """Schedule a Real CBT exam, enforce KYB + plan entitlements, and lock the quiz paper."""
    session, cfg = CBTService(db).schedule_cbt_exam(ctx, payload)
    return {
        "session_id": session.id,
        "quiz_id": session.quiz_id,
        "session_code": session.session_code,
        "status": session.status,
        "scheduled_start_utc": cfg.scheduled_start_utc,
        "scheduled_end_utc": cfg.scheduled_end_utc,
        "duration_minutes": cfg.duration_minutes,
        "late_join_cutoff_minutes": cfg.late_join_cutoff_minutes,
        "negative_marking_ratio": cfg.negative_marking_ratio,
        "paper_locked": cfg.paper_locked,
        "open_registration_enabled": cfg.open_registration_enabled,
        "results_published": cfg.results_published,
    }


@router.get("/api/controller/cbt/sessions", response_model=List[Dict[str, Any]])
def list_controller_cbt_sessions(
    ctx: TenantContext = Depends(require_roles("exam_controller", "institution_admin")),
    db: Session = Depends(get_db),
):
    """List scheduled and active Real CBT sessions for the current institution."""
    assert ctx.institution_id is not None
    cbt_service = CBTService(db)
    sessions = cbt_service.cbt_repo.list_cbt_sessions_by_institution(ctx.institution_id)
    out: List[Dict[str, Any]] = []
    for s in sessions:
        cfg = s.cbt_config
        out.append({
            "session_id": s.id,
            "session_code": s.session_code,
            "quiz_id": s.quiz_id,
            "quiz_title": s.quiz.title if s.quiz else None,
            "status": s.status,
            "scheduled_start_utc": cfg.scheduled_start_utc if cfg else None,
            "scheduled_end_utc": cfg.scheduled_end_utc if cfg else None,
            "duration_minutes": cfg.duration_minutes if cfg else None,
            "paper_locked": cfg.paper_locked if cfg else False,
            "registered_count": len(s.cbt_registrations),
        })
    return out


@router.get("/api/controller/cbt/sessions/{session_id}", response_model=Dict[str, Any])
def get_controller_cbt_session(
    session_id: int,
    ctx: TenantContext = Depends(require_roles("exam_controller", "institution_admin")),
    db: Session = Depends(get_db),
):
    """Retrieve full CBT configuration and candidate roster for an institution session."""
    cbt_service = CBTService(db)
    session, cfg, quiz = cbt_service._get_cbt_session_and_config(session_id, ctx)
    regs = cbt_service.cbt_repo.list_registrations_by_session(session.id)
    return {
        "session_id": session.id,
        "session_code": session.session_code,
        "status": session.status,
        "quiz_id": quiz["id"],
        "quiz_title": quiz["title"],
        "config": {
            "scheduled_start_utc": cfg.scheduled_start_utc,
            "scheduled_end_utc": cfg.scheduled_end_utc,
            "duration_minutes": cfg.duration_minutes,
            "late_join_cutoff_minutes": cfg.late_join_cutoff_minutes,
            "negative_marking_ratio": cfg.negative_marking_ratio,
            "paper_locked": cfg.paper_locked,
            "open_registration_enabled": cfg.open_registration_enabled,
            "results_published": cfg.results_published,
        },
        "registrations": [
            {
                "id": r.id,
                "user_id": r.user_id,
                "name": r.user.name if r.user else "",
                "email": r.user.email if r.user else "",
                "roll_number": r.roll_number,
                "admit_code": r.admit_code,
                "eligibility_status": r.eligibility_status,
            }
            for r in regs
        ],
    }


@router.post("/api/controller/cbt/sessions/{session_id}/roster/import", response_model=Dict[str, Any])
def import_cbt_csv_roster(
    session_id: int,
    payload: CBTCSVImportRequest,
    ctx: TenantContext = Depends(require_roles("exam_controller", "institution_admin")),
    db: Session = Depends(get_db),
):
    """Run Q06 duplicate-checked CSV dry-run preview or commit candidate roster."""
    return CBTService(db).import_csv_roster(
        ctx, session_id, payload.csv_content, dry_run=payload.dry_run
    )


@router.put(
    "/api/controller/cbt/sessions/{session_id}/registrations/{registration_id}",
    response_model=Dict[str, Any],
)
def review_cbt_registration(
    session_id: int,
    registration_id: int,
    payload: CBTRegistrationReviewRequest,
    ctx: TenantContext = Depends(require_roles("exam_controller", "institution_admin")),
    db: Session = Depends(get_db),
):
    """Approve, reject, or disqualify an enrolled/pending CBT candidate."""
    updated = CBTService(db).review_registration(
        ctx, session_id, registration_id, payload.eligibility_status
    )
    return {
        "id": updated.id,
        "roll_number": updated.roll_number,
        "admit_code": updated.admit_code,
        "eligibility_status": updated.eligibility_status,
    }


@router.post("/api/cbt/sessions/{session_code}/register", response_model=Dict[str, Any], status_code=status.HTTP_201_CREATED)
def open_register_for_cbt(
    session_code: str,
    payload: CBTOpenRegisterRequest,
    ctx: Optional[TenantContext] = Depends(get_tenant_context_optional),
    db: Session = Depends(get_db),
):
    """Self-register as a candidate when open registration is enabled for the CBT exam."""
    reg = CBTService(db).open_register_candidate(
        session_code, payload, current_user=ctx.user if ctx else None
    )
    return {
        "registration_id": reg.id,
        "session_id": reg.session_id,
        "roll_number": reg.roll_number,
        "admit_code": reg.admit_code,
        "eligibility_status": reg.eligibility_status,
    }


@router.get("/api/cbt/admit-cards/{admit_code}", response_model=Dict[str, Any])
def get_admit_card_json(admit_code: str, db: Session = Depends(get_db)):
    """Fetch Admit Card details for a given Admit Code."""
    card = CBTService(db).get_admit_card(admit_code)
    reg = card["registration"]
    cand = card["candidate"]
    sess = card["session"]
    cfg = card["config"]
    return {
        "admit_code": reg.admit_code,
        "roll_number": reg.roll_number,
        "eligibility_status": reg.eligibility_status,
        "candidate_name": cand.name if cand else "",
        "candidate_email": cand.email if cand else "",
        "institution_name": card["institution"].name,
        "quiz_title": card["quiz"]["title"],
        "session_code": sess.session_code,
        "scheduled_start_utc": cfg.scheduled_start_utc,
        "scheduled_end_utc": cfg.scheduled_end_utc,
        "duration_minutes": cfg.duration_minutes,
        "late_join_cutoff_minutes": cfg.late_join_cutoff_minutes,
        "negative_marking_ratio": cfg.negative_marking_ratio,
    }


@router.post("/api/cbt/sessions/{session_code}/checkin", response_model=Dict[str, Any])
def checkin_cbt_candidate(
    session_code: str,
    payload: CBTCheckinRequest,
    ctx: Optional[TenantContext] = Depends(get_tenant_context_optional),
    db: Session = Depends(get_db),
):
    """Verify candidate Admit Code, roster authorization, and server UTC time window."""
    return CBTService(db).verify_candidate_checkin(
        session_code, payload, current_user=ctx.user if ctx else None
    )
