"""
REST API endpoints for Real CBT Scheduling, Q06 Candidate CSV Import, Admit Cards, and Time-Window Check-In.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Body, Depends, Request, Response, status
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.middleware.auth import (
    TenantContext,
    get_tenant_context_optional,
    require_entitled_roles,
    require_roles,
    resolve_admit_code_from_request,
    set_cbt_session_cookie,
)
from backend.models import (
    CBTAttemptStartRequest,
    CBTCSVImportRequest,
    CBTCheckinRequest,
    CBTOpenRegisterRequest,
    CBTRegistrationReviewRequest,
    CBTResponseUpsertRequest,
    CBTScheduleCreate,
    CBTSubmitAttemptRequest,
    ProctorExtendTimeRequest,
    ProctorForceSubmitRequest,
    ProctorTelemetryRequest,
    ProctorWarningRequest,
)
from backend.services.cbt_service import CBTService
from backend.services.diagnostic_service import diagnostic_export_http_response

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
    ctx: TenantContext = Depends(require_entitled_roles("cbt", "exam_controller", "institution_admin")),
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
    ctx: TenantContext = Depends(require_entitled_roles("cbt", "exam_controller", "institution_admin")),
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
    ctx: TenantContext = Depends(require_entitled_roles("cbt", "exam_controller", "institution_admin")),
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
    ctx: TenantContext = Depends(require_entitled_roles("cbt", "exam_controller", "institution_admin")),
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
    response: Response,
    ctx: Optional[TenantContext] = Depends(get_tenant_context_optional),
    db: Session = Depends(get_db),
):
    """Verify candidate Admit Code, roster authorization, and server UTC time window."""
    result = CBTService(db).verify_candidate_checkin(
        session_code, payload, current_user=ctx.user if ctx else None
    )
    set_cbt_session_cookie(
        response, result["session_code"], result["admit_code"], result["registration_id"]
    )
    return result


@router.post("/api/cbt/sessions/{session_code}/start", response_model=Dict[str, Any])
def start_or_resume_cbt_exam(
    session_code: str,
    request: Request,
    response: Response,
    payload: Optional[CBTAttemptStartRequest] = Body(default=None),
    ctx: Optional[TenantContext] = Depends(get_tenant_context_optional),
    db: Session = Depends(get_db),
):
    """Initialize a candidate's CBT Participant timer or seamlessly resume an active attempt."""
    admit_code = resolve_admit_code_from_request(
        request,
        session_code=session_code,
        explicit_admit_code=payload.admit_code if payload else None,
    )
    state = CBTService(db).start_or_resume_cbt_attempt(
        session_code, admit_code=admit_code, current_user=ctx.user if ctx else None
    )
    if state.get("admit_code") and state.get("registration_id"):
        set_cbt_session_cookie(
            response, state["session_code"], state["admit_code"], state["registration_id"]
        )
    return state


@router.get("/api/cbt/sessions/{session_code}/state", response_model=Dict[str, Any])
def get_cbt_exam_state(
    session_code: str,
    request: Request,
    admit_code: Optional[str] = None,
    ctx: Optional[TenantContext] = Depends(get_tenant_context_optional),
    db: Session = Depends(get_db),
):
    """Restore candidate questions, deterministic options, 5-state palette, and remaining server seconds."""
    resolved_admit = resolve_admit_code_from_request(
        request, session_code=session_code, explicit_admit_code=admit_code
    )
    return CBTService(db).start_or_resume_cbt_attempt(
        session_code, admit_code=resolved_admit, current_user=ctx.user if ctx else None
    )


@router.put("/api/cbt/sessions/{session_code}/response", response_model=Dict[str, Any])
def autosave_cbt_response(
    session_code: str,
    payload: CBTResponseUpsertRequest,
    request: Request,
    ctx: Optional[TenantContext] = Depends(get_tenant_context_optional),
    db: Session = Depends(get_db),
):
    """Q06-safe autosave UPSERT for one CBT question response and palette state."""
    resolved_admit = resolve_admit_code_from_request(
        request, session_code=session_code, explicit_admit_code=payload.admit_code
    )
    return CBTService(db).upsert_cbt_response(
        session_code,
        payload,
        admit_code=resolved_admit,
        current_user=ctx.user if ctx else None,
    )


@router.post("/api/cbt/sessions/{session_code}/heartbeat", response_model=Dict[str, Any])
def cbt_exam_heartbeat(
    session_code: str,
    request: Request,
    payload: Optional[CBTAttemptStartRequest] = Body(default=None),
    ctx: Optional[TenantContext] = Depends(get_tenant_context_optional),
    db: Session = Depends(get_db),
):
    """Sync candidate countdown timer with authoritative UTC clock and trigger deadline auto-submit."""
    resolved_admit = resolve_admit_code_from_request(
        request,
        session_code=session_code,
        explicit_admit_code=payload.admit_code if payload else None,
    )
    return CBTService(db).heartbeat_cbt_attempt(
        session_code, admit_code=resolved_admit, current_user=ctx.user if ctx else None
    )


@router.post("/api/cbt/sessions/{session_code}/submit", response_model=Dict[str, Any])
def submit_cbt_exam(
    session_code: str,
    request: Request,
    payload: Optional[CBTSubmitAttemptRequest] = Body(default=None),
    ctx: Optional[TenantContext] = Depends(get_tenant_context_optional),
    db: Session = Depends(get_db),
):
    """Finalize candidate CBT exam idempotently and return concealed confirmation receipt."""
    resolved_admit = resolve_admit_code_from_request(
        request,
        session_code=session_code,
        explicit_admit_code=payload.admit_code if payload else None,
    )
    return CBTService(db).submit_cbt_attempt(
        session_code, admit_code=resolved_admit, current_user=ctx.user if ctx else None
    )


@router.get("/api/cbt/sessions/{session_code}/receipt", response_model=Dict[str, Any])
def get_cbt_exam_receipt(
    session_code: str,
    request: Request,
    admit_code: Optional[str] = None,
    ctx: Optional[TenantContext] = Depends(get_tenant_context_optional),
    db: Session = Depends(get_db),
):
    """Retrieve post-submission confirmation receipt (withholding marks until Exam Controller publishes)."""
    resolved_admit = resolve_admit_code_from_request(
        request, session_code=session_code, explicit_admit_code=admit_code
    )
    return CBTService(db).get_cbt_submission_receipt(
        session_code, admit_code=resolved_admit, current_user=ctx.user if ctx else None
    )


@router.post("/api/cbt/sessions/{session_code}/telemetry", response_model=Dict[str, Any])
def post_cbt_proctor_telemetry(
    session_code: str,
    payload: ProctorTelemetryRequest,
    request: Request,
    ctx: Optional[TenantContext] = Depends(get_tenant_context_optional),
    db: Session = Depends(get_db),
):
    """Record browser integrity telemetry events (tab blur, fullscreen exit, copy attempt) for active CBT."""
    resolved_admit = resolve_admit_code_from_request(
        request, session_code=session_code, explicit_admit_code=payload.admit_code
    )
    return CBTService(db).record_proctor_telemetry(
        session_code,
        payload,
        admit_code=resolved_admit,
        current_user=ctx.user if ctx else None,
    )


@router.get("/api/cbt/sessions/{session_code}/result", response_model=Dict[str, Any])
def get_cbt_published_candidate_result(
    session_code: str,
    request: Request,
    admit_code: Optional[str] = None,
    ctx: Optional[TenantContext] = Depends(get_tenant_context_optional),
    db: Session = Depends(get_db),
):
    """Return official published CBT candidate scorecard (blocked 403 until Exam Controller publishes)."""
    resolved_admit = resolve_admit_code_from_request(
        request, session_code=session_code, explicit_admit_code=admit_code
    )
    return CBTService(db).get_candidate_published_result(
        session_code, admit_code=resolved_admit, current_user=ctx.user if ctx else None
    )


# =========================================================================
# Live Proctoring Console & Moderation APIs
# =========================================================================
@router.get("/api/proctor/sessions/{session_id}", response_model=Dict[str, Any])
def get_proctor_console_api(
    session_id: int,
    ctx: TenantContext = Depends(require_entitled_roles("proctoring", "proctor", "exam_controller", "institution_admin")),
    db: Session = Depends(get_db),
):
    """Live telemetry dashboard data (connection state, heartbeat age, flagged anomalies)."""
    data = CBTService(db).get_proctor_console_data(ctx, session_id)
    cfg = data["config"]
    return {
        "session_id": data["session_id"],
        "session_code": data["session_code"],
        "status": data["status"],
        "quiz_id": data["quiz_id"],
        "quiz_title": data["quiz_title"],
        "results_published": bool(cfg.results_published),
        "summary": data["summary"],
        "candidates": data["candidates"],
        "recent_events": data["recent_events"],
    }


@router.post("/api/proctor/sessions/{session_id}/participants/{participant_id}/warn", response_model=Dict[str, Any])
def proctor_warn_candidate_api(
    session_id: int,
    participant_id: int,
    payload: ProctorWarningRequest,
    ctx: TenantContext = Depends(require_entitled_roles("proctoring", "proctor", "exam_controller", "institution_admin")),
    db: Session = Depends(get_db),
):
    """Issue a live audited Proctor warning to a CBT candidate."""
    return CBTService(db).issue_proctor_warning(ctx, session_id, participant_id, payload.message)


@router.post("/api/proctor/sessions/{session_id}/participants/{participant_id}/extend-time", response_model=Dict[str, Any])
def proctor_extend_time_api(
    session_id: int,
    participant_id: int,
    payload: ProctorExtendTimeRequest,
    ctx: TenantContext = Depends(require_entitled_roles("proctoring", "proctor", "exam_controller", "institution_admin")),
    db: Session = Depends(get_db),
):
    """Grant audited individual extra minutes to an active CBT candidate."""
    return CBTService(db).extend_candidate_time(
        ctx, session_id, participant_id, payload.extra_minutes, payload.reason
    )


@router.post("/api/proctor/sessions/{session_id}/participants/{participant_id}/force-submit", response_model=Dict[str, Any])
def proctor_force_submit_api(
    session_id: int,
    participant_id: int,
    payload: ProctorForceSubmitRequest,
    ctx: TenantContext = Depends(require_entitled_roles("proctoring", "proctor", "exam_controller", "institution_admin")),
    db: Session = Depends(get_db),
):
    """Force-submit (and optionally disqualify) a CBT candidate with mandatory audit trail."""
    return CBTService(db).force_submit_candidate(
        ctx, session_id, participant_id, payload.reason, disqualify=payload.disqualify
    )


# =========================================================================
# Exam Controller Analytics, Official Publish & Exports APIs
# =========================================================================
@router.get("/api/controller/cbt/sessions/{session_id}/analytics", response_model=Dict[str, Any])
def get_controller_cbt_analytics_api(
    session_id: int,
    ctx: TenantContext = Depends(require_entitled_roles("cbt", "exam_controller", "institution_admin")),
    db: Session = Depends(get_db),
):
    """Inspect CBT completion counts, gradebook, anomaly totals, and item difficulty stats."""
    return CBTService(db).get_controller_analytics_and_gradebook(ctx, session_id)


@router.get("/api/controller/cbt/sessions/{session_id}/diagnostics", response_model=None)
def get_controller_cbt_diagnostics_api(
    session_id: int,
    fmt: Optional[str] = None,
    ctx: TenantContext = Depends(require_entitled_roles("cbt", "exam_controller", "institution_admin")),
    db: Session = Depends(get_db),
):
    """Retrieve Student, Topic, and Question-Type CBT diagnostic breakdown (JSON, CSV, or PDF)."""
    report = CBTService(db).get_controller_diagnostics(ctx, session_id)
    if fmt:
        return diagnostic_export_http_response(report, fmt)
    return report


@router.post("/api/controller/cbt/sessions/{session_id}/publish", response_model=Dict[str, Any])
def publish_cbt_results_api(
    session_id: int,
    ctx: TenantContext = Depends(require_entitled_roles("cbt", "exam_controller", "institution_admin")),
    db: Session = Depends(get_db),
):
    """Verify & publish official CBT exam results (unlocks candidate scorecards & official exports)."""
    return CBTService(db).publish_official_results(ctx, session_id)


@router.get("/api/controller/cbt/sessions/{session_id}/export")
def export_cbt_gradesheet_api(
    session_id: int,
    format: str = "csv",
    ctx: TenantContext = Depends(require_entitled_roles("cbt", "exam_controller", "institution_admin")),
    db: Session = Depends(get_db),
):
    """Download official CBT grade sheet as CSV or printable PDF."""
    fmt = format.strip().lower()
    svc = CBTService(db)
    if fmt == "pdf":
        filename, raw_bytes = svc.build_cbt_gradesheet_pdf(ctx, session_id)
        media = "application/pdf"
    else:
        filename, raw_bytes = svc.build_cbt_gradesheet_csv(ctx, session_id)
        media = "text/csv; charset=utf-8"
    return Response(
        content=raw_bytes,
        media_type=media,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


