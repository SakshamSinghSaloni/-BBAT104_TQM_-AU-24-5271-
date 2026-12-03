"""
Integration, Security & Q06 Verification Suite for Phase 3:
- Commercial Subscription Plans & Trial / Solo Workspace Auto-Provisioning
- Plan Quota Hard Caps (Quizzes, Staff Seats with Q06 Invite Rotation Exemption, Concurrent Candidates)
- Two-Key Real CBT Readiness Gate (Super Admin KYB Verification + Plan CBT Entitlement)
- Out-of-Band Super Admin Control Plane, Tenant Suspension, & Strict RBAC Rejection (403)
- Q06 Payment Webhook Idempotency & Signature Enforcement
- Alembic Migration #7 Upgrade / Backfill / Downgrade Parity
"""

from __future__ import annotations

import os
import subprocess
import sys

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event, text
from sqlalchemy.orm import sessionmaker

from backend.config import BILLING_WEBHOOK_SECRET
from backend.database import get_db, init_db
from backend.db_models import AuditLog, SubscriptionPlan
from backend.main import app
from backend.services.quota_service import PlanQuotaService
from backend.services.super_admin_service import ensure_super_admin


def _make_isolated_app(tmp_path, db_name: str = "p3_test.db"):
    db_file = tmp_path / db_name
    engine = create_engine(
        f"sqlite:///{db_file.as_posix()}",
        connect_args={"check_same_thread": False},
    )

    @event.listens_for(engine, "connect")
    def set_sqlite_pragma(dbapi_connection, _connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON;")
        cursor.close()

    init_db(engine)
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

    def override_get_db():
        db = SessionLocal()
        try:
            yield db
        finally:
            db.close()

    return engine, SessionLocal, override_get_db


def test_subscription_plans_seeded_and_default_org_solo_assignments(client):
    """Public plan catalog contains 5 tiers; Orgs start on free_trial and Solo Tutors on solo."""
    plans_resp = client.get("/api/billing/plans")
    assert plans_resp.status_code == 200
    codes = [p["code"] for p in plans_resp.json()]
    assert {"free_trial", "solo", "starter", "institutional_pro", "enterprise"}.issubset(set(codes))

    # 1. Organization -> free_trial
    client.post(
        "/api/institutions/register",
        json={
            "institution_name": "Trial Prep Academy",
            "inst_type": "coaching",
            "admin_name": "Admin Trial",
            "admin_email": "trial@academy.org",
            "password": "password123",
        },
    )
    sub_org = client.get("/api/institutions/current/subscription")
    assert sub_org.status_code == 200
    org_data = sub_org.json()
    assert org_data["plan"]["code"] == "free_trial"
    assert org_data["subscription_status"] == "trialing"
    assert org_data["usage"]["cbt_eligible"] is False
    client.post("/api/auth/logout")

    # 2. Solo Educator -> solo plan
    client.post(
        "/api/auth/register",
        json={"name": "Solo Instructor", "email": "solo@tutor.io", "password": "password123"},
    )
    sub_solo = client.get("/api/institutions/current/subscription")
    assert sub_solo.status_code == 200
    solo_data = sub_solo.json()
    assert solo_data["plan"]["code"] == "solo"
    assert solo_data["usage"]["staff_seats_limit"] == 1


def test_quota_hard_caps_quizzes_staff_seats_and_concurrent_candidates(tmp_path):
    """Enforce HTTP 402 hard caps for quizzes, staff seats (exempting Q06 invite rotation), and candidates."""
    engine, SessionLocal, override = _make_isolated_app(tmp_path, "quotas.db")
    app.dependency_overrides[get_db] = override
    try:
        with TestClient(app) as org_client, TestClient(app) as student_client:
            reg = org_client.post(
                "/api/institutions/register",
                json={
                    "institution_name": "Capped College",
                    "inst_type": "university",
                    "admin_name": "Admin Capped",
                    "admin_email": "capped@college.edu",
                    "password": "password123",
                },
            )
            inst_id = reg.json()["institution"]["id"]

            # Seed a custom tight micro plan (1 admin seat + 1 extra = 2 seats, 2 quizzes, 2 candidates)
            db = SessionLocal()
            try:
                micro = SubscriptionPlan(
                    code="micro_test",
                    name="Micro Cap Test",
                    price_monthly_cents=100,
                    max_instructors=2,
                    max_quizzes=2,
                    max_concurrent_candidates=2,
                    allow_cbt_mode=False,
                    allow_proctoring=False,
                    created_at="2026-12-03T00:00:00Z",
                )
                db.add(micro)
                db.commit()
                PlanQuotaService(db).upgrade_institution_plan(
                    institution_id=inst_id,
                    plan_code="micro_test",
                    actor_user_id=None,
                    status_override="active",
                )
            finally:
                db.close()

            # 1. Quiz cap = 2
            assert org_client.post("/api/quizzes", json={"title": "Quota Q1", "mode": "class_test"}).status_code == 201
            q2 = org_client.post("/api/quizzes", json={"title": "Quota Q2", "mode": "learning"})
            assert q2.status_code == 201
            q3 = org_client.post("/api/quizzes", json={"title": "Quota Q3 Exceeded"})
            assert q3.status_code == 402
            assert "quota reached" in q3.json()["detail"].lower()

            # 2. Staff seat cap = 2 (admin already holds 1 seat)
            inv1 = org_client.post(
                "/api/institutions/current/invites",
                json={"email": "faculty1@college.edu", "intended_role": "instructor"},
            )
            assert inv1.status_code == 201

            # Resending invite to same email rotates token and does NOT breach seat cap
            inv1_resend = org_client.post(
                "/api/institutions/current/invites",
                json={"email": "faculty1@college.edu", "intended_role": "exam_controller"},
            )
            assert inv1_resend.status_code == 201

            # Inviting a 3rd distinct staff member breaches cap -> 402 Payment Required
            inv2 = org_client.post(
                "/api/institutions/current/invites",
                json={"email": "faculty2@college.edu", "intended_role": "instructor"},
            )
            assert inv2.status_code == 402
            assert "seat limit reached" in inv2.json()["detail"].lower()

            # 3. Concurrent candidate cap = 2 on active sessions
            quiz_id = q2.json()["id"]
            sess = org_client.post("/api/sessions", json={"quiz_id": quiz_id}).json()
            code = sess["session_code"]

            assert student_client.post(
                f"/api/sessions/{code}/join",
                json={"student_name": "Student 1", "student_identifier": "R01"},
            ).status_code == 201
            assert student_client.post(
                f"/api/sessions/{code}/join",
                json={"student_name": "Student 2", "student_identifier": "R02"},
            ).status_code == 201

            # Duplicate roll number still yields 409 (Q06), whereas 3rd unique student hits 402 cap
            assert student_client.post(
                f"/api/sessions/{code}/join",
                json={"student_name": "Dup Student", "student_identifier": "R01"},
            ).status_code == 409

            capped_join = student_client.post(
                f"/api/sessions/{code}/join",
                json={"student_name": "Student 3", "student_identifier": "R03"},
            )
            assert capped_join.status_code == 402
    finally:
        app.dependency_overrides.clear()
        engine.dispose()


def test_super_admin_rbac_kyb_suspension_plan_allocation_and_cbt_gate(tmp_path):
    """Verify Super Admin RBAC, KYB CBT gate (403 -> 402 -> pass), tenant suspension, and UI views."""
    engine, SessionLocal, override = _make_isolated_app(tmp_path, "super_admin.db")
    app.dependency_overrides[get_db] = override
    try:
        db = SessionLocal()
        try:
            ensure_super_admin(db, email="ops@quizzup.io", name="Root Ops", password="supersecret123")
        finally:
            db.close()

        with TestClient(app) as org_admin, TestClient(app) as sa_client:
            # Org Admin signs up; trial learning/class_test works, /super-admin is blocked 403
            reg = org_admin.post(
                "/api/institutions/register",
                json={
                    "institution_name": "Horizon Engineering",
                    "inst_type": "university",
                    "official_domain": "horizon.edu",
                    "admin_name": "Dean Horizon",
                    "admin_email": "dean@horizon.edu",
                    "password": "password123",
                },
            )
            assert reg.status_code == 201
            inst_id = reg.json()["institution"]["id"]

            assert org_admin.get("/api/super-admin/institutions").status_code == 403
            assert org_admin.post(
                f"/api/super-admin/institutions/{inst_id}/verify",
                json={"verification_status": "verified"},
            ).status_code == 403
            assert org_admin.get("/super-admin").status_code == 403

            # Class Test works immediately on free_trial
            q_cls = org_admin.post("/api/quizzes", json={"title": "Horizon Class Quiz", "mode": "class_test"})
            assert q_cls.status_code == 201
            assert org_admin.post("/api/sessions", json={"quiz_id": q_cls.json()["id"]}).status_code == 201

            # CBT Eligibility Step 1: pending KYB -> 403
            db = SessionLocal()
            try:
                with pytest.raises(Exception) as exc1:
                    PlanQuotaService(db).assert_cbt_eligible(inst_id)
                assert exc1.value.status_code == 403
            finally:
                db.close()

            # Super Admin logs in via SSR form -> redirects straight to /super-admin
            login_sa = sa_client.post(
                "/auth/login",
                data={"email": "ops@quizzup.io", "password": "supersecret123"},
                follow_redirects=False,
            )
            assert login_sa.status_code == 303
            assert login_sa.headers["location"] == "/super-admin"

            sa_console = sa_client.get("/super-admin")
            assert sa_console.status_code == 200
            assert "Horizon Engineering" in sa_console.text

            # Super Admin approves KYB -> still on free_trial -> CBT Gate Step 2 returns 402 (needs Pro/Enterprise)
            ver = sa_client.post(
                f"/api/super-admin/institutions/{inst_id}/verify",
                json={"verification_status": "verified", "reason": "Accredited university verified"},
            )
            assert ver.status_code == 200
            assert ver.json()["verification_status"] == "verified"

            db = SessionLocal()
            try:
                with pytest.raises(Exception) as exc2:
                    PlanQuotaService(db).assert_cbt_eligible(inst_id)
                assert exc2.value.status_code == 402
            finally:
                db.close()

            # Super Admin allocates Institutional Pro -> CBT eligible becomes True!
            alloc = sa_client.post(
                f"/api/super-admin/institutions/{inst_id}/allocate-plan",
                json={"plan_code": "institutional_pro", "status": "active", "external_billing_ref": "PO-2026-1"},
            )
            assert alloc.status_code == 200
            assert alloc.json()["plan_code"] == "institutional_pro"

            billing_html = org_admin.get("/institution/billing")
            assert billing_html.status_code == 200
            assert "Institutional Pro" in billing_html.text
            assert "Eligible" in billing_html.text

            # Super Admin suspends org -> Org operations blocked cleanly
            susp = sa_client.post(
                f"/api/super-admin/institutions/{inst_id}/status",
                json={"verification_status": "suspended", "reason": "Policy review"},
            )
            assert susp.status_code == 200
            assert org_admin.post("/api/quizzes", json={"title": "While Suspended"}).status_code == 403
            assert org_admin.post("/api/sessions", json={"quiz_id": q_cls.json()["id"]}).status_code == 403

            # Audit trail recorded all Super Admin actions
            logs = sa_client.get("/api/super-admin/audit-logs").json()
            actions = [entry["action"] for entry in logs]
            assert "institution.kyb_verified" in actions
            assert "subscription.admin_allocated" in actions
            assert "institution.status_updated" in actions
    finally:
        app.dependency_overrides.clear()
        engine.dispose()


def test_billing_webhook_q06_idempotency_and_signature_validation(tmp_path):
    """Verify webhook signature check (401) and Q06 idempotency_key deduplication on replays."""
    engine, SessionLocal, override = _make_isolated_app(tmp_path, "webhook.db")
    app.dependency_overrides[get_db] = override
    try:
        with TestClient(app) as client:
            reg = client.post(
                "/api/institutions/register",
                json={
                    "institution_name": "Webhook Test Academy",
                    "inst_type": "coaching",
                    "admin_name": "Admin Hook",
                    "admin_email": "hook@academy.io",
                    "password": "password123",
                },
            )
            inst_id = reg.json()["institution"]["id"]

            payload = {
                "idempotency_key": "evt_stripe_unique_001",
                "institution_id": inst_id,
                "plan_code": "institutional_pro",
                "payment_status": "paid",
                "external_billing_ref": "ch_991122",
                "duration_days": 30,
            }

            # Missing/bad secret -> 401
            bad_sig = client.post("/api/billing/webhooks/payment", json=payload, headers={"X-Webhook-Secret": "wrong"})
            assert bad_sig.status_code == 401

            # 1st delivery processes payment and activates plan
            first = client.post(
                "/api/billing/webhooks/payment",
                json=payload,
                headers={"X-Webhook-Secret": BILLING_WEBHOOK_SECRET},
            )
            assert first.status_code == 200
            assert first.json()["processed"] is True
            assert first.json()["deduplicated"] is False
            assert first.json()["plan_code"] == "institutional_pro"

            # 2nd replay with identical idempotency_key is cleanly deduplicated
            replay = client.post(
                "/api/billing/webhooks/payment",
                json=payload,
                headers={"X-Webhook-Secret": BILLING_WEBHOOK_SECRET},
            )
            assert replay.status_code == 200
            assert replay.json()["processed"] is False
            assert replay.json()["deduplicated"] is True

            db = SessionLocal()
            try:
                count = db.query(AuditLog).filter(AuditLog.idempotency_key == "evt_stripe_unique_001").count()
                assert count == 1
            finally:
                db.close()
    finally:
        app.dependency_overrides.clear()
        engine.dispose()


def test_alembic_migration_seven_upgrades_seeds_backfills_and_downgrades(tmp_path):
    """Migration #7 upgrades f3b8c9e21a04 -> a9d4e2f7c801, seeds plans, backfills orgs, and cleanly downgrades."""
    mig_db = tmp_path / "mig7_test.db"
    env = os.environ.copy()
    env["DATABASE_URL"] = f"sqlite:///{mig_db.as_posix()}"

    subprocess.run(
        [sys.executable, "-m", "alembic", "upgrade", "f3b8c9e21a04"],
        env=env,
        capture_output=True,
        text=True,
        check=True,
    )

    eng = create_engine(env["DATABASE_URL"])
    with eng.begin() as conn:
        conn.execute(
            text(
                "INSERT INTO institutions "
                "(name, canonical_name, slug, official_domain, inst_type, join_code, verification_status, created_at, updated_at) "
                "VALUES "
                "('Pre Mig College', 'pre mig college', 'pre-mig-college', NULL, 'university', 'PREM1234', 'pending', '2026-12-03T00:00:00Z', '2026-12-03T00:00:00Z'), "
                "('Solo Prof (Solo)', 'solo:prof@pre.edu', 'solo-pre', NULL, 'solo', NULL, 'verified', '2026-12-03T00:00:00Z', '2026-12-03T00:00:00Z')"
            )
        )

    subprocess.run(
        [sys.executable, "-m", "alembic", "upgrade", "a9d4e2f7c801"],
        env=env,
        capture_output=True,
        text=True,
        check=True,
    )

    with eng.connect() as conn:
        rev = conn.execute(text("SELECT version_num FROM alembic_version")).scalar_one()
        plan_count = conn.execute(text("SELECT COUNT(*) FROM subscription_plans")).scalar_one()
        sub_rows = conn.execute(
            text(
                "SELECT i.inst_type, p.code, s.status "
                "FROM subscriptions s "
                "JOIN institutions i ON s.institution_id = i.id "
                "JOIN subscription_plans p ON s.plan_id = p.id"
            )
        ).fetchall()

    assert rev == "a9d4e2f7c801"
    assert plan_count == 5
    mapping = {row[0]: (row[1], row[2]) for row in sub_rows}
    assert mapping["university"] == ("free_trial", "trialing")
    assert mapping["solo"] == ("solo", "active")

    # Clean downgrade back to Phase 2 head
    subprocess.run(
        [sys.executable, "-m", "alembic", "downgrade", "f3b8c9e21a04"],
        env=env,
        capture_output=True,
        text=True,
        check=True,
    )
    with eng.connect() as conn:
        rev_down = conn.execute(text("SELECT version_num FROM alembic_version")).scalar_one()
    assert rev_down == "f3b8c9e21a04"
    eng.dispose()
