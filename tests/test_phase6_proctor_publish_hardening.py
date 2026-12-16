"""
Integration, Security, PostgreSQL Parity & E2E CBT Dress-Rehearsal Suite for Phase 6:
- Live Browser Proctoring Telemetry & Console (online/stale/offline, anomalies, warnings)
- Audited Moderation Actions (Issue Warning, Extend Individual Timer, Force-Submit / Disqualify)
- Exam Controller Result Release Gate (403 before publish -> unlocked Scorecard + Answer Key after publish)
- Official Grade Sheet Exports (RFC-4180 CSV & Pure-Python PDF-1.4)
- Cross-DB PostgreSQL DDL & Offline Alembic 0->10 Chain Parity (func.lower indexes replacing NOCASE)
- Security Hardening: Rate Limiting (429), Production SECRET_KEY Guard, Strict CSP Headers
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
import os
import subprocess
import sys

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event, text
from sqlalchemy.dialects import postgresql
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import sessionmaker
from sqlalchemy.schema import CreateIndex, CreateTable

from backend.config import validate_production_security
from backend.database import get_db, init_db
from backend.db_models import AuditLog, Base, ProctorEvent
from backend.main import DOCS_CSP_HEADER, STRICT_CSP_HEADER, app
from backend.middleware.rate_limit import app_rate_limiter
from backend.services.super_admin_service import ensure_super_admin


def _make_isolated_app(tmp_path, db_name: str = "p6_test.db"):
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


def test_full_e2e_cbt_dress_rehearsal_proctor_publish_and_exports(tmp_path):
    """Full Phase 6 E2E dress rehearsal from Org Signup -> Proctor Interventions -> Publish -> Scorecards & Exports."""
    engine, SessionLocal, override = _make_isolated_app(tmp_path, "p6_e2e.db")
    app.dependency_overrides[get_db] = override
    try:
        db = SessionLocal()
        try:
            ensure_super_admin(db, email="sa@quizzup.io", name="Root SA", password="supersecret123")
        finally:
            db.close()

        with (
            TestClient(app) as sa_client,
            TestClient(app) as admin_client,
            TestClient(app) as controller_client,
            TestClient(app) as proctor_client,
            TestClient(app) as instructor_client,
            TestClient(app) as org_b_client,
            TestClient(app) as cand1_client,
            TestClient(app) as cand2_client,
        ):
            assert sa_client.post(
                "/api/auth/login",
                json={"email": "sa@quizzup.io", "password": "supersecret123"},
            ).status_code == 200

            # 1. Institution Signup + KYB Verified + institutional_pro
            reg = admin_client.post(
                "/api/institutions/register",
                json={
                    "institution_name": "Apex CBT Institute",
                    "inst_type": "university",
                    "official_domain": "apexcbt.edu",
                    "admin_name": "Director Apex",
                    "admin_email": "director@apexcbt.edu",
                    "password": "password123",
                },
            )
            assert reg.status_code == 201
            inst_id = reg.json()["institution"]["id"]

            assert sa_client.post(
                f"/api/super-admin/institutions/{inst_id}/verify",
                json={"verification_status": "verified"},
            ).status_code == 200
            assert sa_client.post(
                f"/api/super-admin/institutions/{inst_id}/allocate-plan",
                json={"plan_code": "institutional_pro", "status": "active", "duration_days": 30},
            ).status_code == 200

            # Separate Org B to prove cross-tenant Proctor isolation
            org_b = org_b_client.post(
                "/api/institutions/register",
                json={
                    "institution_name": "Other College",
                    "inst_type": "university",
                    "official_domain": "othercbt.edu",
                    "admin_name": "Dean Other",
                    "admin_email": "dean@othercbt.edu",
                    "password": "password123",
                },
            )
            assert org_b.status_code == 201

            # 2. Invite Controller, Proctor, and Instructor
            for client_obj, email, name, role in [
                (controller_client, "ctrl@apexcbt.edu", "Exam Ctrl", "exam_controller"),
                (proctor_client, "proctor@apexcbt.edu", "Lead Proctor", "proctor"),
                (instructor_client, "prof@apexcbt.edu", "Faculty Member", "instructor"),
            ]:
                tok = admin_client.post(
                    "/api/institutions/current/invites",
                    json={"email": email, "intended_role": role},
                ).json()["token"]
                assert client_obj.post(
                    "/api/institutions/invites/accept",
                    json={"token": tok, "name": name, "password": "password123"},
                ).status_code == 200

            # 3. Create 2-question CBT Quiz, Schedule, and CSV Roster Import
            quiz_id = admin_client.post(
                "/api/quizzes",
                json={"title": "National Engineering CBT", "mode": "cbt"},
            ).json()["id"]
            q1_id = admin_client.post(
                f"/api/quizzes/{quiz_id}/questions",
                json={
                    "question_text": "What is O(1) lookup structure?",
                    "question_type": "mcq",
                    "options": ["Hash Table", "Linked List", "Tree", "Array"],
                    "correct_answer": "Hash Table",
                    "points": 4,
                },
            ).json()["id"]
            q2_id = admin_client.post(
                f"/api/quizzes/{quiz_id}/questions",
                json={
                    "question_text": "TCP is connectionless.",
                    "question_type": "true_false",
                    "options": ["True", "False"],
                    "correct_answer": "False",
                    "points": 4,
                },
            ).json()["id"]

            now_dt = datetime.now(timezone.utc)
            sched = controller_client.post(
                "/api/controller/cbt/schedule",
                json={
                    "quiz_id": quiz_id,
                    "scheduled_start_utc": (now_dt - timedelta(minutes=2)).isoformat(),
                    "scheduled_end_utc": (now_dt + timedelta(minutes=45)).isoformat(),
                    "duration_minutes": 45,
                    "late_join_cutoff_minutes": 15,
                    "negative_marking_ratio": 0.25,
                },
            ).json()
            s_id = sched["session_id"]
            s_code = sched["session_code"]

            imp = controller_client.post(
                f"/api/controller/cbt/sessions/{s_id}/roster/import",
                json={
                    "csv_content": "roll_number,name,email\nR-601,Priya Nair,priya@apexcbt.edu\nR-602,Karan Bose,karan@apexcbt.edu",
                    "dry_run": False,
                },
            ).json()
            admit_1 = imp["registrations"][0]["admit_code"]
            admit_2 = imp["registrations"][1]["admit_code"]

            # 4. Both candidates check in and start CBT
            assert cand1_client.post(
                f"/api/cbt/sessions/{s_code}/checkin", json={"admit_code": admit_1}
            ).status_code == 200
            start1 = cand1_client.post(f"/api/cbt/sessions/{s_code}/start").json()
            pid_1 = start1["participant_id"]
            rem_before_ext = start1["remaining_seconds"]

            assert cand2_client.post(
                f"/api/cbt/sessions/{s_code}/checkin", json={"admit_code": admit_2}
            ).status_code == 200
            start2 = cand2_client.post(f"/api/cbt/sessions/{s_code}/start").json()
            pid_2 = start2["participant_id"]

            # Candidate 1 answers Q1 right (+4), Q2 wrong (-1 => net +3), logs telemetry anomalies
            assert cand1_client.put(
                f"/api/cbt/sessions/{s_code}/response",
                json={"question_id": q1_id, "selected_answer": "Hash Table", "palette_state": "answered"},
            ).status_code == 200
            assert cand1_client.put(
                f"/api/cbt/sessions/{s_code}/response",
                json={"question_id": q2_id, "selected_answer": "True", "palette_state": "answered"},
            ).status_code == 200

            for ev_type in ("tab_blur", "fullscreen_exit", "copy_attempt", "disconnected", "reconnected"):
                tel = cand1_client.post(
                    f"/api/cbt/sessions/{s_code}/telemetry",
                    json={"event_type": ev_type, "details": {"src": "test"}},
                )
                assert tel.status_code == 200
                assert tel.json()["recorded"] is True

            # Candidate 2 answers Q1 right before being force-submitted/disqualified
            assert cand2_client.put(
                f"/api/cbt/sessions/{s_code}/response",
                json={"question_id": q1_id, "selected_answer": "Hash Table", "palette_state": "answered"},
            ).status_code == 200

            # 5. Proctor RBAC, Plan Entitlement & Cross-Tenant Guards
            assert instructor_client.get(f"/api/proctor/sessions/{s_id}").status_code == 403
            assert instructor_client.get(f"/proctor/sessions/{s_id}").status_code == 403
            # Org B is still on free_trial -> blocked at plan entitlement gate (402) before cross-tenant check
            assert org_b_client.get(f"/api/proctor/sessions/{s_id}").status_code == 402
            assert org_b_client.get(f"/proctor/sessions/{s_id}").status_code == 402
            org_b_id = org_b.json()["institution"]["id"]
            assert sa_client.post(
                f"/api/super-admin/institutions/{org_b_id}/allocate-plan",
                json={"plan_code": "institutional_pro", "status": "active", "duration_days": 30},
            ).status_code == 200
            # Even after upgrading Org B to Institutional Pro, cross-tenant session access stays blocked (403)
            assert org_b_client.get(f"/api/proctor/sessions/{s_id}").status_code == 403

            # Proctor Console loads live telemetry & counts
            proc_api = proctor_client.get(f"/api/proctor/sessions/{s_id}")
            assert proc_api.status_code == 200
            p_json = proc_api.json()
            assert p_json["summary"]["online"] == 2
            assert p_json["summary"]["total_anomalies"] == 4  # 4 anomaly types excluding reconnected
            assert proctor_client.get("/proctor").status_code == 200
            proc_html = proctor_client.get(f"/proctor/sessions/{s_id}")
            assert proc_html.status_code == 200
            assert "Priya Nair" in proc_html.text

            # 6. Proctor Warn + Extend Timer + Force-Submit (Disqualify)
            warn = proctor_client.post(
                f"/api/proctor/sessions/{s_id}/participants/{pid_1}/warn",
                json={"message": "Keep eyes on screen"},
            )
            assert warn.status_code == 200
            hb1 = cand1_client.post(f"/api/cbt/sessions/{s_code}/heartbeat")
            assert hb1.status_code == 200
            assert "Keep eyes on screen" in hb1.json()["warnings"]

            ext = proctor_client.post(
                f"/api/proctor/sessions/{s_id}/participants/{pid_1}/extend-time",
                json={"extra_minutes": 10, "reason": "UPS power flicker compensation"},
            )
            assert ext.status_code == 200
            assert ext.json()["total_extension_minutes"] == 10
            assert ext.json()["remaining_seconds"] > rem_before_ext + 500

            # Candidate 1 submits cleanly
            assert cand1_client.post(f"/api/cbt/sessions/{s_code}/submit").status_code == 200

            # Candidate 2 force-submitted & disqualified by Proctor
            fsub = proctor_client.post(
                f"/api/proctor/sessions/{s_id}/participants/{pid_2}/force-submit",
                json={"reason": "Repeated external device reference", "disqualify": True},
            )
            assert fsub.status_code == 200
            assert fsub.json()["attempt_status"] == "force_submitted"
            assert fsub.json()["disqualified"] is True

            # Verify AuditLog recorded Proctor moderation actions
            db = SessionLocal()
            try:
                actions = {
                    row.action
                    for row in db.query(AuditLog).filter(AuditLog.institution_id == inst_id).all()
                }
                assert {"cbt.proctor_warning", "cbt.proctor_time_extended", "cbt.proctor_force_submitted"}.issubset(actions)
                assert db.query(ProctorEvent).filter(ProctorEvent.session_id == s_id).count() >= 8
            finally:
                db.close()

            # 7. Delayed Result Lock BEFORE Controller Publish (403)
            assert cand1_client.get(f"/api/cbt/sessions/{s_code}/result").status_code == 403
            assert cand1_client.get(f"/cbt/{s_code}/result").status_code == 403
            assert proctor_client.post(f"/api/controller/cbt/sessions/{s_id}/publish").status_code == 403
            assert instructor_client.post(f"/api/controller/cbt/sessions/{s_id}/publish").status_code == 403

            # 8. Controller Analytics, Publish & Idempotent Re-Publish
            ana = controller_client.get(f"/api/controller/cbt/sessions/{s_id}/analytics")
            assert ana.status_code == 200
            assert ana.json()["completed_count"] == 2
            assert ana.json()["results_published"] is False

            pub = controller_client.post(f"/api/controller/cbt/sessions/{s_id}/publish")
            assert pub.status_code == 200
            assert pub.json()["published"] is True
            assert pub.json()["already_published"] is False

            pub_repeat = controller_client.post(f"/api/controller/cbt/sessions/{s_id}/publish")
            assert pub_repeat.status_code == 200
            assert pub_repeat.json()["already_published"] is True

            # Controller detail page now shows published state & scorecard
            ctrl_detail = controller_client.get(f"/controller/sessions/{s_id}")
            assert ctrl_detail.status_code == 200
            assert "Official Results Published" in ctrl_detail.text

            # 9. Published Candidate Scorecards & Answer Keys UNLOCKED
            res1 = cand1_client.get(f"/api/cbt/sessions/{s_code}/result")
            assert res1.status_code == 200
            r1 = res1.json()
            assert r1["total_score"] == 3  # +4 - 1 negative marking
            assert r1["negative_marks_deducted"] == 1
            assert r1["max_score"] == 8
            assert r1["correct_count"] == 1
            assert r1["wrong_count"] == 1
            assert r1["breakdown"][0]["correct_answer"] == "Hash Table"

            res1_html = cand1_client.get(f"/cbt/{s_code}/result")
            assert res1_html.status_code == 200
            assert "Published Official Scorecard" in res1_html.text

            # Disqualified candidate receives official 0-score disqualified notice
            res2 = cand2_client.get(f"/api/cbt/sessions/{s_code}/result")
            assert res2.status_code == 200
            assert res2.json()["disqualified"] is True
            assert res2.json()["total_score"] == 0

            # 10. Official CSV & PDF Exports
            csv_resp = controller_client.get(f"/api/controller/cbt/sessions/{s_id}/export?format=csv")
            assert csv_resp.status_code == 200
            assert "text/csv" in csv_resp.headers["content-type"]
            assert "R-601,Priya Nair" in csv_resp.text
            assert "R-602,Karan Bose" in csv_resp.text

            pdf_resp = controller_client.get(f"/controller/sessions/{s_id}/export?format=pdf")
            assert pdf_resp.status_code == 200
            assert "application/pdf" in pdf_resp.headers["content-type"]
            assert pdf_resp.content.startswith(b"%PDF-1.4")
            assert b"%%EOF" in pdf_resp.content
    finally:
        app.dependency_overrides.clear()
        engine.dispose()


def test_postgresql_dialect_parity_and_alembic_migration_ten(tmp_path):
    """Verify PostgreSQL DDL compilation (zero NOCASE), offline 0->10 PG SQL gen, and Migration #10."""
    # 1. PostgreSQL DDL compilation across every ORM table & index
    pg_dialect = postgresql.dialect()
    ddl_parts = [str(CreateTable(t).compile(dialect=pg_dialect)) for t in Base.metadata.sorted_tables]
    for tbl in Base.metadata.sorted_tables:
        for ix in tbl.indexes:
            ddl_parts.append(str(CreateIndex(ix).compile(dialect=pg_dialect)))
    full_pg_sql = "\n".join(ddl_parts)
    assert "NOCASE" not in full_pg_sql.upper()
    assert "lower(title)" in full_pg_sql.lower()
    assert "proctor_events" in full_pg_sql.lower()

    # 2. Offline PostgreSQL full Alembic migration chain 0 -> head (--sql)
    pg_env = os.environ.copy()
    pg_env["DATABASE_URL"] = "postgresql://postgres:postgres@localhost:5432/quizzup_ci"
    offline = subprocess.run(
        [sys.executable, "-m", "alembic", "upgrade", "head", "--sql"],
        env=pg_env,
        capture_output=True,
        text=True,
        check=True,
    )
    assert "NOCASE" not in offline.stdout.upper()
    assert "CREATE TABLE proctor_events" in offline.stdout

    # 3. Online SQLite Migration #10 upgrade (d4e7f1b8c302 -> e9a1c4f2b805) + case-insensitive lower() index check
    mig_db = tmp_path / "mig10_test.db"
    env = os.environ.copy()
    env["DATABASE_URL"] = f"sqlite:///{mig_db.as_posix()}"

    subprocess.run(
        [sys.executable, "-m", "alembic", "upgrade", "d4e7f1b8c302"],
        env=env,
        capture_output=True,
        text=True,
        check=True,
    )
    subprocess.run(
        [sys.executable, "-m", "alembic", "upgrade", "e9a1c4f2b805"],
        env=env,
        capture_output=True,
        text=True,
        check=True,
    )

    eng = create_engine(env["DATABASE_URL"])
    with eng.begin() as conn:
        rev = conn.execute(text("SELECT version_num FROM alembic_version")).scalar_one()
        tables = {
            row[0]
            for row in conn.execute(text("SELECT name FROM sqlite_master WHERE type='table'")).fetchall()
        }
        conn.execute(
            text(
                "INSERT INTO quizzes (title, mode, created_at, updated_at) "
                "VALUES ('PG Parity Quiz', 'class_test', '2026-12-03T00:00:00Z', '2026-12-03T00:00:00Z')"
            )
        )
    assert rev == "e9a1c4f2b805"
    assert "proctor_events" in tables

    # Mixed-case unscoped duplicate quiz title must fail at storage level via uq_unscoped_quiz_title_ci
    with pytest.raises(IntegrityError):
        with eng.begin() as conn:
            conn.execute(
                text(
                    "INSERT INTO quizzes (title, mode, created_at, updated_at) "
                    "VALUES ('pg parity quiz', 'class_test', '2026-12-03T00:00:00Z', '2026-12-03T00:00:00Z')"
                )
            )

    subprocess.run(
        [sys.executable, "-m", "alembic", "downgrade", "d4e7f1b8c302"],
        env=env,
        capture_output=True,
        text=True,
        check=True,
    )
    with eng.connect() as conn:
        rev_down = conn.execute(text("SELECT version_num FROM alembic_version")).scalar_one()
        tables_after = {
            row[0]
            for row in conn.execute(text("SELECT name FROM sqlite_master WHERE type='table'")).fetchall()
        }
    assert rev_down == "d4e7f1b8c302"
    assert "proctor_events" not in tables_after
    eng.dispose()


def test_security_hardening_csp_headers_rate_limiting_and_prod_secret_check(client):
    """Verify strict CSP/security headers, production SECRET_KEY enforcement, and 429 rate limiting."""
    # 1. Production secret key validation (NFR-12)
    with pytest.raises(RuntimeError):
        validate_production_security("production", "dev-secret-key-change-in-prod")
    with pytest.raises(RuntimeError):
        validate_production_security("production", "too-short-secret")
    validate_production_security("production", "a" * 40)
    validate_production_security("development", "dev-secret-key-change-in-prod")

    # 2. Strict CSP & Security Headers on live responses
    health = client.get("/api/health")
    assert health.status_code == 200
    assert health.headers["Content-Security-Policy"] == STRICT_CSP_HEADER
    assert "script-src 'self'" in health.headers["Content-Security-Policy"]
    assert health.headers["X-Content-Type-Options"] == "nosniff"
    assert health.headers["X-Frame-Options"] == "DENY"
    assert health.headers["Referrer-Policy"] == "strict-origin-when-cross-origin"

    # 3. Sliding-window rate limiting on Auth / Join / CBT writes (429 Too Many Requests)
    prev_auth = app_rate_limiter.auth_limit_per_min
    prev_join = app_rate_limiter.join_limit_per_min
    app_rate_limiter.reset()
    app_rate_limiter.auth_limit_per_min = 3
    app_rate_limiter.join_limit_per_min = 2
    try:
        for _ in range(3):
            r = client.post("/api/auth/login", json={"email": "nobody@x.edu", "password": "wrongpassword"})
            assert r.status_code in (401, 422)
        blocked_auth = client.post("/api/auth/login", json={"email": "nobody@x.edu", "password": "wrongpassword"})
        assert blocked_auth.status_code == 429
        assert "Retry-After" in blocked_auth.headers

        for _ in range(2):
            r_j = client.post("/api/sessions/XXXXXX/join", json={"student_name": "A", "student_identifier": "R1"})
            assert r_j.status_code in (404, 400)
        blocked_join = client.post("/api/sessions/XXXXXX/join", json={"student_name": "A", "student_identifier": "R1"})
        assert blocked_join.status_code == 429
    finally:
        app_rate_limiter.auth_limit_per_min = prev_auth
        app_rate_limiter.join_limit_per_min = prev_join
        app_rate_limiter.reset()


def test_docs_routes_use_scoped_csp_while_app_keeps_strict_csp(client):
    """Swagger (/docs) and ReDoc (/redoc) get CDN/inline CSP while app routes enforce STRICT_CSP_HEADER."""
    for app_path in ("/", "/cbt/checkin", "/api/health"):
        resp = client.get(app_path)
        assert resp.status_code == 200
        assert resp.headers["Content-Security-Policy"] == STRICT_CSP_HEADER

    for docs_path in ("/docs", "/redoc"):
        resp = client.get(docs_path)
        assert resp.status_code == 200
        assert resp.headers["Content-Security-Policy"] == DOCS_CSP_HEADER
        assert "https://cdn.jsdelivr.net" in resp.headers["Content-Security-Policy"]
