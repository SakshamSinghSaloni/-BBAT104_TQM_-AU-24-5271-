"""
Web page routes for Exam Controller CBT Scheduling, CSV Roster Import, Admit Cards, and Candidate Check-In.
"""

from __future__ import annotations

from pathlib import Path
from typing import Optional
from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile, status
from fastapi.responses import HTMLResponse, RedirectResponse, Response
from fastapi.templating import Jinja2Templates
from pydantic import ValidationError
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.middleware.auth import (
    TenantContext,
    assert_active_role,
    assert_plan_entitled,
    get_tenant_context_optional,
    resolve_admit_code_from_request,
    set_cbt_session_cookie,
)
from backend.models import (
    CBTCheckinRequest,
    CBTOpenRegisterRequest,
    CBTRegistrationReviewRequest,
    CBTScheduleCreate,
    ProctorExtendTimeRequest,
    ProctorForceSubmitRequest,
    ProctorWarningRequest,
)
from backend.services.cbt_service import CBTService
from backend.services.diagnostic_service import diagnostic_export_http_response
from backend.services.quiz_service import QuizService
from backend.services.quota_service import PlanQuotaService

router = APIRouter(tags=["Exam Controller & CBT Web Pages"])

TEMPLATES_DIR = Path(__file__).resolve().parent.parent / "templates"
templates = Jinja2Templates(directory=str(TEMPLATES_DIR))

CONTROLLER_ROLES = frozenset({"exam_controller", "institution_admin"})
PROCTOR_ROLES = frozenset({"proctor", "exam_controller", "institution_admin"})


def _render_upgrade_required(
    request: Request,
    ctx: TenantContext,
    *,
    feature_title: str,
    upgrade_message: str,
) -> HTMLResponse:
    return templates.TemplateResponse(
        request=request,
        name="institution/upgrade_required.html",
        context={
            "request": request,
            "current_user": ctx.user,
            "tenant_ctx": ctx,
            "feature_title": feature_title,
            "upgrade_message": upgrade_message,
        },
        status_code=status.HTTP_402_PAYMENT_REQUIRED,
    )


def _require_controller_ctx(ctx: Optional[TenantContext], request: Optional[Request] = None):
    if ctx is None:
        return RedirectResponse(url="/auth/login", status_code=status.HTTP_303_SEE_OTHER)
    assert_active_role(ctx, CONTROLLER_ROLES)
    if not ctx.allow_cbt_mode:
        if request is not None:
            return _render_upgrade_required(
                request,
                ctx,
                feature_title="Real CBT Controller Requires Plan Upgrade",
                upgrade_message=(
                    f"Real CBT scheduling and candidate roster controls are not included in your current plan "
                    f"('{ctx.plan_name}'). Upgrade to Institutional Pro or Enterprise to unlock CBT Controller."
                ),
            )
        assert_plan_entitled(ctx, "cbt")
    return None


def _require_proctor_ctx(ctx: Optional[TenantContext], request: Optional[Request] = None):
    if ctx is None:
        return RedirectResponse(url="/auth/login", status_code=status.HTTP_303_SEE_OTHER)
    assert_active_role(ctx, PROCTOR_ROLES)
    if not ctx.allow_proctoring:
        if request is not None:
            return _render_upgrade_required(
                request,
                ctx,
                feature_title="Live Proctor Console Requires Plan Upgrade",
                upgrade_message=(
                    f"Live browser proctoring telemetry is not included in your current plan "
                    f"('{ctx.plan_name}'). Upgrade to Institutional Pro or Enterprise to unlock the Proctor Console."
                ),
            )
        assert_plan_entitled(ctx, "proctoring")
    return None


def _format_exc(exc: Exception) -> str:
    if isinstance(exc, ValidationError):
        return "; ".join(err.get("msg", str(err)) for err in exc.errors())
    if isinstance(exc, HTTPException):
        detail = exc.detail
        if isinstance(detail, dict):
            return str(detail.get("message", detail))
        return str(detail)
    return str(exc)


@router.get("/controller/cbt", response_class=HTMLResponse)
def controller_cbt_dashboard(
    request: Request,
    ctx: Optional[TenantContext] = Depends(get_tenant_context_optional),
    db: Session = Depends(get_db),
):
    """Exam Controller workspace: CBT readiness check, schedule form, and CBT session directory."""
    guard = _require_controller_ctx(ctx, request=request)
    if guard:
        return guard
    assert ctx is not None and ctx.institution_id is not None

    cbt_service = CBTService(db)
    sub_overview = PlanQuotaService(db).get_subscription_overview(ctx.institution_id)
    all_quizzes = QuizService(db).list_quizzes(institution_id=ctx.institution_id, role=ctx.role)
    cbt_quizzes = [q for q in all_quizzes if q.get("mode") == "cbt"]
    cbt_sessions = cbt_service.cbt_repo.list_cbt_sessions_by_institution(ctx.institution_id)

    return templates.TemplateResponse(
        request=request,
        name="controller/dashboard.html",
        context={
            "request": request,
            "current_user": ctx.user,
            "tenant_ctx": ctx,
            "overview": sub_overview,
            "cbt_quizzes": cbt_quizzes,
            "cbt_sessions": cbt_sessions,
        },
    )


@router.post("/controller/cbt/schedule", response_class=HTMLResponse)
def controller_schedule_cbt_form(
    request: Request,
    quiz_id: int = Form(...),
    scheduled_start_utc: str = Form(...),
    scheduled_end_utc: str = Form(...),
    duration_minutes: int = Form(...),
    late_join_cutoff_minutes: int = Form(15),
    negative_marking_ratio: float = Form(0.0),
    open_registration_enabled: Optional[str] = Form(None),
    ctx: Optional[TenantContext] = Depends(get_tenant_context_optional),
    db: Session = Depends(get_db),
):
    """Schedule a Real CBT exam session and lock the parent quiz paper."""
    guard = _require_controller_ctx(ctx)
    if guard:
        return guard
    assert ctx is not None and ctx.institution_id is not None

    cbt_service = CBTService(db)
    try:
        payload = CBTScheduleCreate(
            quiz_id=quiz_id,
            scheduled_start_utc=scheduled_start_utc,
            scheduled_end_utc=scheduled_end_utc,
            duration_minutes=duration_minutes,
            late_join_cutoff_minutes=late_join_cutoff_minutes,
            negative_marking_ratio=negative_marking_ratio,
            open_registration_enabled=bool(open_registration_enabled),
        )
        session, _cfg = cbt_service.schedule_cbt_exam(ctx, payload)
        return RedirectResponse(
            url=f"/controller/sessions/{session.id}",
            status_code=status.HTTP_303_SEE_OTHER,
        )
    except (HTTPException, ValueError, ValidationError) as exc:
        sub_overview = PlanQuotaService(db).get_subscription_overview(ctx.institution_id)
        all_quizzes = QuizService(db).list_quizzes(institution_id=ctx.institution_id, role=ctx.role)
        cbt_quizzes = [q for q in all_quizzes if q.get("mode") == "cbt"]
        cbt_sessions = cbt_service.cbt_repo.list_cbt_sessions_by_institution(ctx.institution_id)
        code = exc.status_code if isinstance(exc, HTTPException) else status.HTTP_400_BAD_REQUEST
        return templates.TemplateResponse(
            request=request,
            name="controller/dashboard.html",
            context={
                "request": request,
                "current_user": ctx.user,
                "tenant_ctx": ctx,
                "overview": sub_overview,
                "cbt_quizzes": cbt_quizzes,
                "cbt_sessions": cbt_sessions,
                "flash_message": _format_exc(exc),
                "flash_type": "danger",
            },
            status_code=code,
        )


@router.get("/controller/sessions/{session_id}", response_class=HTMLResponse)
def controller_cbt_session_detail(
    session_id: int,
    request: Request,
    ctx: Optional[TenantContext] = Depends(get_tenant_context_optional),
    db: Session = Depends(get_db),
):
    """View scheduled CBT config, Paper Lock status, CSV roster uploader, and Admit Cards."""
    guard = _require_controller_ctx(ctx, request=request)
    if guard:
        return guard
    assert ctx is not None

    cbt_service = CBTService(db)
    session, cfg, quiz = cbt_service._get_cbt_session_and_config(session_id, ctx)
    regs = cbt_service.cbt_repo.list_registrations_by_session(session.id)
    analytics = cbt_service.get_controller_analytics_and_gradebook(ctx, session.id)
    diagnostics = cbt_service.get_controller_diagnostics(ctx, session.id)
    return templates.TemplateResponse(
        request=request,
        name="controller/session_detail.html",
        context={
            "request": request,
            "current_user": ctx.user,
            "tenant_ctx": ctx,
            "session": session,
            "config": cfg,
            "quiz": quiz,
            "registrations": regs,
            "analytics": analytics,
            "diagnostics": diagnostics,
            "diagnostics_url": f"/controller/sessions/{session.id}/diagnostics",
            "diagnostics_export_url": f"/controller/sessions/{session.id}/diagnostics/export",
            "csv_content": "",
            "preview_result": None,
        },
    )


@router.post("/controller/sessions/{session_id}/roster/import", response_class=HTMLResponse)
async def controller_import_roster_form(
    session_id: int,
    request: Request,
    action: str = Form("preview"),
    csv_content: str = Form(""),
    csv_file: Optional[UploadFile] = File(None),
    ctx: Optional[TenantContext] = Depends(get_tenant_context_optional),
    db: Session = Depends(get_db),
):
    """Dry-run Q06 preview or atomic CSV roster import from Controller console."""
    guard = _require_controller_ctx(ctx)
    if guard:
        return guard
    assert ctx is not None

    cbt_service = CBTService(db)
    session, cfg, quiz = cbt_service._get_cbt_session_and_config(session_id, ctx)

    effective_csv = csv_content
    if csv_file and csv_file.filename:
        raw_bytes = await csv_file.read()
        if raw_bytes:
            effective_csv = raw_bytes.decode("utf-8-sig", errors="replace")

    dry_run = action != "commit"
    flash_msg = None
    flash_type = "info"
    preview_result = None
    status_code = status.HTTP_200_OK

    try:
        res = cbt_service.import_csv_roster(ctx, session.id, effective_csv, dry_run=dry_run)
        if dry_run:
            preview_result = res
            flash_msg = (
                f"Dry-run complete: {res['valid_count']} valid, {res['error_count']} issue(s)."
            )
            flash_type = "success" if res["can_commit"] else "warning"
        else:
            flash_msg = f"Imported {res['imported_count']} candidate(s) cleanly and generated Admit Cards."
            flash_type = "success"
            effective_csv = ""
    except HTTPException as exc:
        preview_result = cbt_service.preview_csv_roster(session.id, effective_csv)
        flash_msg = _format_exc(exc)
        flash_type = "danger"
        status_code = exc.status_code

    regs = cbt_service.cbt_repo.list_registrations_by_session(session.id)
    analytics = cbt_service.get_controller_analytics_and_gradebook(ctx, session.id)
    diagnostics = cbt_service.get_controller_diagnostics(ctx, session.id)
    return templates.TemplateResponse(
        request=request,
        name="controller/session_detail.html",
        context={
            "request": request,
            "current_user": ctx.user,
            "tenant_ctx": ctx,
            "session": session,
            "config": cfg,
            "quiz": quiz,
            "registrations": regs,
            "analytics": analytics,
            "diagnostics": diagnostics,
            "diagnostics_url": f"/controller/sessions/{session.id}/diagnostics",
            "diagnostics_export_url": f"/controller/sessions/{session.id}/diagnostics/export",
            "csv_content": effective_csv,
            "preview_result": preview_result,
            "flash_message": flash_msg,
            "flash_type": flash_type,
        },
        status_code=status_code,
    )


@router.post("/controller/sessions/{session_id}/publish")
def controller_publish_results_form(
    session_id: int,
    ctx: Optional[TenantContext] = Depends(get_tenant_context_optional),
    db: Session = Depends(get_db),
):
    """Exam Controller confirmation action to publish official CBT scores & answer keys."""
    guard = _require_controller_ctx(ctx)
    if guard:
        return guard
    assert ctx is not None
    CBTService(db).publish_official_results(ctx, session_id)
    return RedirectResponse(url=f"/controller/sessions/{session_id}", status_code=status.HTTP_303_SEE_OTHER)


@router.get("/controller/sessions/{session_id}/export")
def controller_export_gradesheet(
    session_id: int,
    format: str = "csv",
    ctx: Optional[TenantContext] = Depends(get_tenant_context_optional),
    db: Session = Depends(get_db),
):
    """Download CSV or PDF official CBT grade sheet."""
    guard = _require_controller_ctx(ctx)
    if guard:
        return guard
    assert ctx is not None

    svc = CBTService(db)
    fmt = format.strip().lower()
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


@router.get("/controller/sessions/{session_id}/diagnostics", response_class=HTMLResponse)
def controller_cbt_diagnostics_page(
    session_id: int,
    request: Request,
    ctx: Optional[TenantContext] = Depends(get_tenant_context_optional),
    db: Session = Depends(get_db),
):
    """View Student, Topic, and Question-Type Assessment Diagnostic Report for a CBT exam."""
    guard = _require_controller_ctx(ctx, request=request)
    if guard:
        return guard
    assert ctx is not None

    diagnostics = CBTService(db).get_controller_diagnostics(ctx, session_id)
    return templates.TemplateResponse(
        request=request,
        name="sessions/diagnostics.html",
        context={
            "request": request,
            "current_user": ctx.user,
            "tenant_ctx": ctx,
            "diagnostics": diagnostics,
            "back_url": f"/controller/sessions/{session_id}",
            "back_label": "← Back to CBT Session Control",
            "export_base_url": f"/controller/sessions/{session_id}/diagnostics/export",
            "api_diagnostics_url": f"/api/controller/cbt/sessions/{session_id}/diagnostics",
        },
    )


@router.get("/controller/sessions/{session_id}/diagnostics/export")
def controller_cbt_diagnostics_export(
    session_id: int,
    fmt: str = "csv",
    ctx: Optional[TenantContext] = Depends(get_tenant_context_optional),
    db: Session = Depends(get_db),
):
    """Download Real CBT Assessment Diagnostic Report as CSV or PDF."""
    guard = _require_controller_ctx(ctx)
    if guard:
        return guard
    assert ctx is not None

    diagnostics = CBTService(db).get_controller_diagnostics(ctx, session_id)
    return diagnostic_export_http_response(diagnostics, fmt)


@router.get("/proctor", response_class=HTMLResponse)
def get_proctor_directory(
    request: Request,
    ctx: Optional[TenantContext] = Depends(get_tenant_context_optional),
    db: Session = Depends(get_db),
):
    """Proctor directory listing scheduled and active CBT exam rooms for live invigilation."""
    guard = _require_proctor_ctx(ctx, request=request)
    if guard:
        return guard
    assert ctx is not None and ctx.institution_id is not None

    cbt_sessions = CBTService(db).cbt_repo.list_cbt_sessions_by_institution(ctx.institution_id)
    return templates.TemplateResponse(
        request=request,
        name="proctor/index.html",
        context={
            "request": request,
            "current_user": ctx.user,
            "tenant_ctx": ctx,
            "cbt_sessions": cbt_sessions,
        },
    )


@router.get("/proctor/sessions/{session_id}", response_class=HTMLResponse)
def get_proctor_session_console(
    session_id: int,
    request: Request,
    ctx: Optional[TenantContext] = Depends(get_tenant_context_optional),
    db: Session = Depends(get_db),
):
    """Live Proctor console showing candidate heartbeats, flagged events, and moderation tools."""
    guard = _require_proctor_ctx(ctx, request=request)
    if guard:
        return guard
    assert ctx is not None

    data = CBTService(db).get_proctor_console_data(ctx, session_id)
    return templates.TemplateResponse(
        request=request,
        name="proctor/session.html",
        context={
            "request": request,
            "current_user": ctx.user,
            "tenant_ctx": ctx,
            "proctor_data": data,
        },
    )


@router.post("/proctor/sessions/{session_id}/participants/{participant_id}/warn")
def post_proctor_warn_form(
    session_id: int,
    participant_id: int,
    message: str = Form(...),
    ctx: Optional[TenantContext] = Depends(get_tenant_context_optional),
    db: Session = Depends(get_db),
):
    guard = _require_proctor_ctx(ctx)
    if guard:
        return guard
    assert ctx is not None
    payload = ProctorWarningRequest(message=message)
    CBTService(db).issue_proctor_warning(ctx, session_id, participant_id, payload.message)
    return RedirectResponse(url=f"/proctor/sessions/{session_id}", status_code=status.HTTP_303_SEE_OTHER)


@router.post("/proctor/sessions/{session_id}/participants/{participant_id}/extend-time")
def post_proctor_extend_time_form(
    session_id: int,
    participant_id: int,
    extra_minutes: int = Form(...),
    reason: str = Form(...),
    ctx: Optional[TenantContext] = Depends(get_tenant_context_optional),
    db: Session = Depends(get_db),
):
    guard = _require_proctor_ctx(ctx)
    if guard:
        return guard
    assert ctx is not None
    payload = ProctorExtendTimeRequest(extra_minutes=extra_minutes, reason=reason)
    CBTService(db).extend_candidate_time(
        ctx, session_id, participant_id, payload.extra_minutes, payload.reason
    )
    return RedirectResponse(url=f"/proctor/sessions/{session_id}", status_code=status.HTTP_303_SEE_OTHER)


@router.post("/proctor/sessions/{session_id}/participants/{participant_id}/force-submit")
def post_proctor_force_submit_form(
    session_id: int,
    participant_id: int,
    reason: str = Form(...),
    disqualify: Optional[str] = Form(None),
    ctx: Optional[TenantContext] = Depends(get_tenant_context_optional),
    db: Session = Depends(get_db),
):
    guard = _require_proctor_ctx(ctx)
    if guard:
        return guard
    assert ctx is not None
    payload = ProctorForceSubmitRequest(reason=reason, disqualify=bool(disqualify))
    CBTService(db).force_submit_candidate(
        ctx, session_id, participant_id, payload.reason, disqualify=payload.disqualify
    )
    return RedirectResponse(url=f"/proctor/sessions/{session_id}", status_code=status.HTTP_303_SEE_OTHER)


@router.post("/controller/sessions/{session_id}/registrations/{registration_id}/review")
def controller_review_registration_form(
    session_id: int,
    registration_id: int,
    eligibility_status: str = Form(...),
    ctx: Optional[TenantContext] = Depends(get_tenant_context_optional),
    db: Session = Depends(get_db),
):
    """Approve, reject, or disqualify an open-registered or enrolled candidate."""
    guard = _require_controller_ctx(ctx)
    if guard:
        return guard
    assert ctx is not None

    payload = CBTRegistrationReviewRequest(eligibility_status=eligibility_status)  # type: ignore[arg-type]
    CBTService(db).review_registration(ctx, session_id, registration_id, payload.eligibility_status)
    return RedirectResponse(url=f"/controller/sessions/{session_id}", status_code=status.HTTP_303_SEE_OTHER)


@router.get("/cbt/admit-card/{admit_code}", response_class=HTMLResponse)
def view_admit_card_page(admit_code: str, request: Request, db: Session = Depends(get_db)):
    """Render printable Hall Ticket / Admit Card for a CBT Candidate."""
    card = CBTService(db).get_admit_card(admit_code)
    return templates.TemplateResponse(
        request=request,
        name="cbt/admit_card.html",
        context={"request": request, "current_user": None, "tenant_ctx": None, "card": card},
    )


@router.get("/cbt/checkin", response_class=HTMLResponse)
def get_cbt_checkin_page(
    request: Request,
    code: Optional[str] = None,
    ctx: Optional[TenantContext] = Depends(get_tenant_context_optional),
):
    """Render CBT Candidate Exam Check-In portal."""
    return templates.TemplateResponse(
        request=request,
        name="cbt/checkin.html",
        context={
            "request": request,
            "current_user": ctx.user if ctx else None,
            "tenant_ctx": ctx,
            "session_code": code or "",
            "checkin_result": None,
        },
    )


@router.post("/cbt/checkin", response_class=HTMLResponse)
def post_cbt_checkin_form(
    request: Request,
    session_code: str = Form(...),
    admit_code: str = Form(...),
    roll_number: Optional[str] = Form(None),
    ctx: Optional[TenantContext] = Depends(get_tenant_context_optional),
    db: Session = Depends(get_db),
):
    """Verify candidate Admit Code and exam window boundaries on CBT Check-In."""
    clean_code = session_code.strip().upper()
    try:
        payload = CBTCheckinRequest(admit_code=admit_code, roll_number=roll_number)
        res = CBTService(db).verify_candidate_checkin(
            clean_code, payload, current_user=ctx.user if ctx else None
        )
        resp = templates.TemplateResponse(
            request=request,
            name="cbt/checkin.html",
            context={
                "request": request,
                "current_user": ctx.user if ctx else None,
                "tenant_ctx": ctx,
                "session_code": clean_code,
                "checkin_result": res,
                "flash_message": res["message"],
                "flash_type": "success",
            },
        )
        set_cbt_session_cookie(resp, res["session_code"], res["admit_code"], res["registration_id"])
        return resp
    except (HTTPException, ValueError, ValidationError) as exc:
        err_code = exc.status_code if isinstance(exc, HTTPException) else status.HTTP_400_BAD_REQUEST
        return templates.TemplateResponse(
            request=request,
            name="cbt/checkin.html",
            context={
                "request": request,
                "current_user": ctx.user if ctx else None,
                "tenant_ctx": ctx,
                "session_code": clean_code,
                "checkin_result": None,
                "flash_message": _format_exc(exc),
                "flash_type": "danger",
            },
            status_code=err_code,
        )


@router.get("/cbt/{session_code}/take", response_class=HTMLResponse)
def get_cbt_exam_runner_page(
    session_code: str,
    request: Request,
    admit_code: Optional[str] = None,
    ctx: Optional[TenantContext] = Depends(get_tenant_context_optional),
    db: Session = Depends(get_db),
):
    """Render Real CBT 5-State Exam Runner UI and resume/initialize authoritative timer."""
    clean_code = session_code.strip().upper()
    resolved_admit = resolve_admit_code_from_request(
        request, session_code=clean_code, explicit_admit_code=admit_code
    )
    try:
        state = CBTService(db).start_or_resume_cbt_attempt(
            clean_code, admit_code=resolved_admit, current_user=ctx.user if ctx else None
        )
    except HTTPException as exc:
        if exc.status_code == status.HTTP_401_UNAUTHORIZED:
            return RedirectResponse(url=f"/cbt/checkin?code={clean_code}", status_code=status.HTTP_303_SEE_OTHER)
        return templates.TemplateResponse(
            request=request,
            name="cbt/checkin.html",
            context={
                "request": request,
                "current_user": ctx.user if ctx else None,
                "tenant_ctx": ctx,
                "session_code": clean_code,
                "checkin_result": None,
                "flash_message": _format_exc(exc),
                "flash_type": "danger",
            },
            status_code=exc.status_code,
        )

    if state.get("already_submitted"):
        suffix = f"?admit_code={state['admit_code']}" if state.get("admit_code") else ""
        return RedirectResponse(
            url=f"/cbt/{clean_code}/submitted{suffix}", status_code=status.HTTP_303_SEE_OTHER
        )

    resp = templates.TemplateResponse(
        request=request,
        name="cbt/take.html",
        context={
            "request": request,
            "current_user": ctx.user if ctx else None,
            "tenant_ctx": ctx,
            "exam_state": state,
        },
    )
    if state.get("admit_code") and state.get("registration_id"):
        set_cbt_session_cookie(resp, clean_code, state["admit_code"], state["registration_id"])
    return resp


@router.get("/cbt/{session_code}/submitted", response_class=HTMLResponse)
def get_cbt_submitted_receipt_page(
    session_code: str,
    request: Request,
    admit_code: Optional[str] = None,
    ctx: Optional[TenantContext] = Depends(get_tenant_context_optional),
    db: Session = Depends(get_db),
):
    """Display Real CBT submission confirmation receipt while hiding marks until Exam Controller release."""
    clean_code = session_code.strip().upper()
    resolved_admit = resolve_admit_code_from_request(
        request, session_code=clean_code, explicit_admit_code=admit_code
    )
    try:
        receipt = CBTService(db).get_cbt_submission_receipt(
            clean_code, admit_code=resolved_admit, current_user=ctx.user if ctx else None
        )
    except HTTPException as exc:
        if exc.status_code == status.HTTP_400_BAD_REQUEST and "still active" in str(exc.detail).lower():
            return RedirectResponse(url=f"/cbt/{clean_code}/take", status_code=status.HTTP_303_SEE_OTHER)
        return RedirectResponse(url=f"/cbt/checkin?code={clean_code}", status_code=status.HTTP_303_SEE_OTHER)

    return templates.TemplateResponse(
        request=request,
        name="cbt/submitted.html",
        context={
            "request": request,
            "current_user": ctx.user if ctx else None,
            "tenant_ctx": ctx,
            "receipt": receipt,
        },
    )


@router.get("/cbt/{session_code}/result", response_class=HTMLResponse)
def get_cbt_published_result_page(
    session_code: str,
    request: Request,
    admit_code: Optional[str] = None,
    ctx: Optional[TenantContext] = Depends(get_tenant_context_optional),
    db: Session = Depends(get_db),
):
    """Display official published CBT candidate scorecard once released by the Exam Controller."""
    clean_code = session_code.strip().upper()
    resolved_admit = resolve_admit_code_from_request(
        request, session_code=clean_code, explicit_admit_code=admit_code
    )
    result = CBTService(db).get_candidate_published_result(
        clean_code, admit_code=resolved_admit, current_user=ctx.user if ctx else None
    )
    return templates.TemplateResponse(
        request=request,
        name="cbt/result.html",
        context={
            "request": request,
            "current_user": ctx.user if ctx else None,
            "tenant_ctx": ctx,
            "result": result,
        },
    )


@router.get("/cbt/{session_code}/register", response_class=HTMLResponse)
def get_open_cbt_register_page(
    session_code: str,
    request: Request,
    ctx: Optional[TenantContext] = Depends(get_tenant_context_optional),
    db: Session = Depends(get_db),
):
    """Render candidate self-registration screen when open registration is enabled."""
    cbt_service = CBTService(db)
    session = cbt_service.session_repo.get_session_by_code(session_code)
    cfg = cbt_service.cbt_repo.get_config_by_session_id(session.id) if session else None
    quiz = cbt_service.quiz_repo.get_by_id(session.quiz_id) if session else None
    return templates.TemplateResponse(
        request=request,
        name="cbt/register.html",
        context={
            "request": request,
            "current_user": ctx.user if ctx else None,
            "tenant_ctx": ctx,
            "session": session,
            "config": cfg,
            "quiz": quiz,
            "registration": None,
        },
    )


@router.post("/cbt/{session_code}/register", response_class=HTMLResponse)
def post_open_cbt_register_form(
    session_code: str,
    request: Request,
    roll_number: str = Form(...),
    name: Optional[str] = Form(None),
    email: Optional[str] = Form(None),
    password: Optional[str] = Form(None),
    ctx: Optional[TenantContext] = Depends(get_tenant_context_optional),
    db: Session = Depends(get_db),
):
    """Handle candidate self-registration form for open CBT exams."""
    cbt_service = CBTService(db)
    clean_code = session_code.strip().upper()
    session = cbt_service.session_repo.get_session_by_code(clean_code)
    cfg = cbt_service.cbt_repo.get_config_by_session_id(session.id) if session else None
    quiz = cbt_service.quiz_repo.get_by_id(session.quiz_id) if session else None
    try:
        payload = CBTOpenRegisterRequest(name=name, email=email, roll_number=roll_number, password=password)
        reg = cbt_service.open_register_candidate(
            clean_code, payload, current_user=ctx.user if ctx else None
        )
        return templates.TemplateResponse(
            request=request,
            name="cbt/register.html",
            context={
                "request": request,
                "current_user": ctx.user if ctx else None,
                "tenant_ctx": ctx,
                "session": session,
                "config": cfg,
                "quiz": quiz,
                "registration": reg,
                "flash_message": "Registration submitted and awaiting Exam Controller approval.",
                "flash_type": "success",
            },
        )
    except (HTTPException, ValueError, ValidationError) as exc:
        err_code = exc.status_code if isinstance(exc, HTTPException) else status.HTTP_400_BAD_REQUEST
        return templates.TemplateResponse(
            request=request,
            name="cbt/register.html",
            context={
                "request": request,
                "current_user": ctx.user if ctx else None,
                "tenant_ctx": ctx,
                "session": session,
                "config": cfg,
                "quiz": quiz,
                "registration": None,
                "flash_message": _format_exc(exc),
                "flash_type": "danger",
            },
            status_code=err_code,
        )
