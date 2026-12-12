"""
Integration, Security & Q06 Verification Suite for Phase 4:
- Exam Controller Real CBT Scheduling (KYB + Plan CBT entitlement + RBAC + Audit Log)
- Pre-Exam Paper Lock Enforcement (HTTP 409 on API & SSR quiz/question edits/deletes)
- Bulk CSV Candidate Roster Import with Q06 Dry-Run Validation & Atomic Rollback
- Cross-Institution Candidate Account Reuse without Duplicate User Records
- Optional Open Candidate Self-Registration Window & Controller Approval Queue
- Strict Candidate Roster Check-In, Public /join CBT Rejection, & Server UTC Time Windows
- Alembic Migration #8 Upgrade & Clean Downgrade Parity (a9d4e2f7c801 <-> c1f8a3d5b209)
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
import os
import subprocess
import sys

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event, text
from sqlalchemy.orm import sessionmaker

from backend.database import get_db, init_db
from backend.db_models import AuditLog, CBTRegistration, User
from backend.main import app
from backend.models import CBTCheckinRequest
from backend.services.cbt_service import CBTService
from backend.services.super_admin_service import ensure_super_admin


def _make_isolated_app(tmp_path, db_name: str = "p4_test.db"):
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


def _setup_cbt_ready_org(
    SessionLocal,
    sa_client: TestClient,
    admin_client: TestClient,
    *,
    org_name: str,
    admin_email: str,
    domain: str,
):
    """Helper to register an organization, verify KYB, and allocate institutional_pro."""
    reg = admin_client.post(
        "/api/institutions/register",
        json={
            "institution_name": org_name,
            "inst_type": "university",
            "official_domain": domain,
            "admin_name": f"Admin {org_name}",
            "admin_email": admin_email,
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
    return inst_id


def _create_cbt_quiz_with_question(client: TestClient, title: str = "Final Board Exam"):
    q_resp = client.post("/api/quizzes", json={"title": title, "mode": "cbt", "description": "Timed exam"})
    assert q_resp.status_code == 201
    quiz_id = q_resp.json()["id"]

    add_q = client.post(
        f"/api/quizzes/{quiz_id}/questions",
        json={
            "question_text": "What is the time complexity of binary search?",
            "question_type": "mcq",
            "options": ["O(1)", "O(log n)", "O(n)", "O(n log n)"],
            "correct_answer": "O(log n)",
            "points": 4,
        },
    )
    assert add_q.status_code == 201
    return quiz_id, add_q.json()["id"]


def test_cbt_scheduling_rbac_kyb_entitlement_and_empty_quiz_guards(tmp_path):
    """Verify KYB (403), CBT plan (402), controller RBAC (403), empty/mode guards (400), and AuditLog."""
    engine, SessionLocal, override = _make_isolated_app(tmp_path, "p4_schedule.db")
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
            TestClient(app) as instructor_client,
            TestClient(app) as controller_client,
        ):
            assert sa_client.post(
                "/api/auth/login",
                json={"email": "sa@quizzup.io", "password": "supersecret123"},
            ).status_code == 200

            reg = admin_client.post(
                "/api/institutions/register",
                json={
                    "institution_name": "National Exam Board",
                    "inst_type": "university",
                    "official_domain": "neb.edu",
                    "admin_name": "Chair NEB",
                    "admin_email": "chair@neb.edu",
                    "password": "password123",
                },
            )
            assert reg.status_code == 201
            inst_id = reg.json()["institution"]["id"]

            # Free Trial plan blocks Real CBT authoring and Controller/Proctor workspaces (402)
            assert admin_client.post(
                "/api/quizzes", json={"title": "Blocked Free Trial CBT", "mode": "cbt"}
            ).status_code == 402
            assert admin_client.get("/controller/cbt").status_code == 402
            assert admin_client.get("/proctor").status_code == 402

            class_quiz = admin_client.post("/api/quizzes", json={"title": "Weekly Class Quiz", "mode": "class_test"}).json()
            assert admin_client.post(
                f"/api/quizzes/{class_quiz['id']}/questions",
                json={
                    "question_text": "2 + 2?",
                    "question_type": "true_false",
                    "options": ["True", "False"],
                    "correct_answer": "True",
                    "points": 1,
                },
            ).status_code == 201

            start_iso = (datetime.now(timezone.utc) + timedelta(hours=1)).isoformat()
            end_iso = (datetime.now(timezone.utc) + timedelta(hours=3)).isoformat()
            schedule_body = {
                "quiz_id": class_quiz["id"],
                "scheduled_start_utc": start_iso,
                "scheduled_end_utc": end_iso,
                "duration_minutes": 90,
                "late_join_cutoff_minutes": 15,
                "negative_marking_ratio": 0.25,
                "open_registration_enabled": False,
            }

            # 1. KYB unverified -> 403
            r_unverified = admin_client.post("/api/controller/cbt/schedule", json=schedule_body)
            assert r_unverified.status_code == 403

            # Verify KYB, still on free_trial -> 402
            assert sa_client.post(
                f"/api/super-admin/institutions/{inst_id}/verify",
                json={"verification_status": "verified"},
            ).status_code == 200
            r_trial = admin_client.post("/api/controller/cbt/schedule", json=schedule_body)
            assert r_trial.status_code == 402

            # Upgrade to institutional_pro -> CBT eligible!
            assert sa_client.post(
                f"/api/super-admin/institutions/{inst_id}/allocate-plan",
                json={"plan_code": "institutional_pro", "status": "active", "duration_days": 30},
            ).status_code == 200

            cbt_quiz_id, _ = _create_cbt_quiz_with_question(admin_client, "NEB Entrance 2026")
            schedule_body["quiz_id"] = cbt_quiz_id

            # Invite instructor + exam_controller
            tok_inst = admin_client.post(
                "/api/institutions/current/invites",
                json={"email": "prof@neb.edu", "intended_role": "instructor"},
            ).json()["token"]
            assert instructor_client.post(
                "/api/institutions/invites/accept",
                json={"token": tok_inst, "name": "Prof NEB", "password": "password123"},
            ).status_code == 200

            tok_ctrl = admin_client.post(
                "/api/institutions/current/invites",
                json={"email": "ctrl@neb.edu", "intended_role": "exam_controller"},
            ).json()["token"]
            assert controller_client.post(
                "/api/institutions/invites/accept",
                json={"token": tok_ctrl, "name": "Controller NEB", "password": "password123"},
            ).status_code == 200

            # 2. Instructor RBAC cannot schedule CBT or open /controller/cbt -> 403
            assert instructor_client.post("/api/controller/cbt/schedule", json=schedule_body).status_code == 403
            assert instructor_client.get("/controller/cbt").status_code == 403

            # 3. Empty CBT quiz cannot be scheduled -> 400
            empty_cbt = instructor_client.post("/api/quizzes", json={"title": "Empty CBT Draft", "mode": "cbt"}).json()
            assert controller_client.post(
                "/api/controller/cbt/schedule",
                json={**schedule_body, "quiz_id": empty_cbt["id"]},
            ).status_code == 400

            # 4. Non-CBT quiz cannot be scheduled as CBT -> 400
            assert controller_client.post(
                "/api/controller/cbt/schedule",
                json={**schedule_body, "quiz_id": class_quiz["id"]},
            ).status_code == 400

            # 5. Exam Controller schedules CBT exam cleanly -> 201 + paper_locked + AuditLog
            sched = controller_client.post("/api/controller/cbt/schedule", json=schedule_body)
            assert sched.status_code == 201
            s_data = sched.json()
            assert s_data["status"] == "scheduled"
            assert s_data["paper_locked"] is True
            assert s_data["negative_marking_ratio"] == 0.25

            # Ad-hoc PIN launch for CBT quiz stays blocked (requires Controller scheduling)
            adhoc = admin_client.post("/api/sessions", json={"quiz_id": cbt_quiz_id})
            assert adhoc.status_code == 403
            assert "/controller/cbt" in adhoc.json()["detail"]

            # Controller directory & detail endpoints
            listed = controller_client.get("/api/controller/cbt/sessions")
            assert listed.status_code == 200
            assert any(item["session_id"] == s_data["session_id"] for item in listed.json())
            detail = controller_client.get(f"/api/controller/cbt/sessions/{s_data['session_id']}")
            assert detail.status_code == 200
            assert detail.json()["config"]["paper_locked"] is True

            # Verify AuditLog entry
            db = SessionLocal()
            try:
                audit = db.query(AuditLog).filter(
                    AuditLog.institution_id == inst_id,
                    AuditLog.action == "cbt.exam_scheduled",
                ).first()
                assert audit is not None
                assert audit.target_id == str(s_data["session_id"])
            finally:
                db.close()
    finally:
        app.dependency_overrides.clear()
        engine.dispose()


def test_pre_exam_paper_lock_blocks_mutations_across_api_and_ssr(tmp_path):
    """Paper Lock blocks quiz metadata updates/deletes and question adds/updates/deletes (HTTP 409)."""
    engine, SessionLocal, override = _make_isolated_app(tmp_path, "p4_lock.db")
    app.dependency_overrides[get_db] = override
    try:
        db = SessionLocal()
        try:
            ensure_super_admin(db, email="sa@quizzup.io", name="Root SA", password="supersecret123")
        finally:
            db.close()

        with TestClient(app) as sa_client, TestClient(app) as admin_client:
            sa_client.post("/api/auth/login", json={"email": "sa@quizzup.io", "password": "supersecret123"})
            _setup_cbt_ready_org(
                SessionLocal,
                sa_client,
                admin_client,
                org_name="Paper Lock Tech",
                admin_email="admin@locktech.edu",
                domain="locktech.edu",
            )
            quiz_id, q1_id = _create_cbt_quiz_with_question(admin_client, "Locked Physics Paper")

            # Edits succeed BEFORE scheduling
            assert admin_client.put(f"/api/quizzes/{quiz_id}", json={"title": "Locked Physics Paper v2"}).status_code == 200
            assert admin_client.put(
                f"/api/questions/{q1_id}",
                json={
                    "question_text": "Edited question before lock?",
                    "question_type": "true_false",
                    "options": ["True", "False"],
                    "correct_answer": "True",
                    "points": 2,
                },
            ).status_code == 200

            # Schedule CBT exam -> locks paper automatically
            sched = admin_client.post(
                "/api/controller/cbt/schedule",
                json={
                    "quiz_id": quiz_id,
                    "scheduled_start_utc": (datetime.now(timezone.utc) + timedelta(hours=1)).isoformat(),
                    "scheduled_end_utc": (datetime.now(timezone.utc) + timedelta(hours=2)).isoformat(),
                    "duration_minutes": 45,
                },
            )
            assert sched.status_code == 201
            session_id = sched.json()["session_id"]

            # REST API paper lock enforcement -> HTTP 409
            assert admin_client.post(
                f"/api/quizzes/{quiz_id}/questions",
                json={
                    "question_text": "Sneaked question",
                    "question_type": "true_false",
                    "options": ["True", "False"],
                    "correct_answer": "True",
                },
            ).status_code == 409
            assert admin_client.put(
                f"/api/questions/{q1_id}",
                json={
                    "question_text": "Tampered question",
                    "question_type": "true_false",
                    "options": ["True", "False"],
                    "correct_answer": "False",
                },
            ).status_code == 409
            assert admin_client.delete(f"/api/questions/{q1_id}").status_code == 409
            assert admin_client.put(f"/api/quizzes/{quiz_id}", json={"title": "Tampered Title"}).status_code == 409
            assert admin_client.delete(f"/api/quizzes/{quiz_id}").status_code == 409

            # SSR form routes also block modifications when Paper Locked
            ssr_add = admin_client.post(
                f"/quizzes/{quiz_id}/questions",
                data={
                    "question_text": "Form tamper",
                    "question_type": "true_false",
                    "tf_answer": "True",
                    "points": "1",
                },
            )
            assert ssr_add.status_code == 400
            assert "paper is locked" in ssr_add.text.lower()

            ssr_del = admin_client.post(f"/quizzes/{quiz_id}/questions/{q1_id}/delete")
            assert ssr_del.status_code == 409

            detail_page = admin_client.get(f"/controller/sessions/{session_id}")
            assert detail_page.status_code == 200
            assert "Paper Locked" in detail_page.text
    finally:
        app.dependency_overrides.clear()
        engine.dispose()


def test_bulk_csv_q06_dry_run_preview_and_atomic_commit_multi_org_reuse(tmp_path):
    """Q06 dry-run catches CSV duplicates/errors with zero DB writes; clean import provisions Admit Cards & reuses Users across orgs."""
    engine, SessionLocal, override = _make_isolated_app(tmp_path, "p4_csv.db")
    app.dependency_overrides[get_db] = override
    try:
        db = SessionLocal()
        try:
            ensure_super_admin(db, email="sa@quizzup.io", name="Root SA", password="supersecret123")
        finally:
            db.close()

        with (
            TestClient(app) as sa_client,
            TestClient(app) as org_a_client,
            TestClient(app) as org_b_client,
        ):
            sa_client.post("/api/auth/login", json={"email": "sa@quizzup.io", "password": "supersecret123"})
            _setup_cbt_ready_org(
                SessionLocal, sa_client, org_a_client,
                org_name="Alpha University", admin_email="admin@alpha.edu", domain="alpha.edu",
            )
            _setup_cbt_ready_org(
                SessionLocal, sa_client, org_b_client,
                org_name="Beta University", admin_email="admin@beta.edu", domain="beta.edu",
            )

            qa_id, _ = _create_cbt_quiz_with_question(org_a_client, "Alpha CS Entrance")
            qb_id, _ = _create_cbt_quiz_with_question(org_b_client, "Beta CS Entrance")

            start_iso = (datetime.now(timezone.utc) + timedelta(hours=1)).isoformat()
            end_iso = (datetime.now(timezone.utc) + timedelta(hours=3)).isoformat()
            sa_id = org_a_client.post(
                "/api/controller/cbt/schedule",
                json={"quiz_id": qa_id, "scheduled_start_utc": start_iso, "scheduled_end_utc": end_iso, "duration_minutes": 60},
            ).json()["session_id"]
            sb_id = org_b_client.post(
                "/api/controller/cbt/schedule",
                json={"quiz_id": qb_id, "scheduled_start_utc": start_iso, "scheduled_end_utc": end_iso, "duration_minutes": 60},
            ).json()["session_id"]

            # 1. Missing required column
            bad_header = org_a_client.post(
                f"/api/controller/cbt/sessions/{sa_id}/roster/import",
                json={"csv_content": "roll_number,full_name\nCS01,Aarav", "dry_run": True},
            )
            assert bad_header.status_code == 200
            assert bad_header.json()["can_commit"] is False

            # 2. Dirty CSV with blank name, bad email, duplicate roll, duplicate email
            dirty_csv = "\n".join([
                "roll_number,name,email",
                "CS101,Aarav Mehta,aarav@uni.edu",
                "CS102,,blank@uni.edu",
                "CS103,Bad Mail,not-an-email",
                "CS101,Dup Roll,duproll@uni.edu",
                "CS104,Dup Mail,AARAV@UNI.EDU",
            ])
            preview = org_a_client.post(
                f"/api/controller/cbt/sessions/{sa_id}/roster/import",
                json={"csv_content": dirty_csv, "dry_run": True},
            )
            assert preview.status_code == 200
            p_data = preview.json()
            assert p_data["valid_count"] == 1
            assert p_data["error_count"] == 4
            assert p_data["can_commit"] is False

            # Attempting commit on dirty CSV -> HTTP 409 & zero DB writes
            bad_commit = org_a_client.post(
                f"/api/controller/cbt/sessions/{sa_id}/roster/import",
                json={"csv_content": dirty_csv, "dry_run": False},
            )
            assert bad_commit.status_code == 409

            db = SessionLocal()
            try:
                assert db.query(CBTRegistration).filter(CBTRegistration.session_id == sa_id).count() == 0
                assert db.query(User).filter(User.email == "aarav@uni.edu").count() == 0
            finally:
                db.close()

            # 3. Clean CSV commits atomically & generates unique Admit Cards
            clean_csv = "roll_number,name,email\nCS101,Aarav Mehta,aarav@uni.edu\nCS102,Diya Nair,diya@uni.edu\n"
            committed = org_a_client.post(
                f"/api/controller/cbt/sessions/{sa_id}/roster/import",
                json={"csv_content": clean_csv, "dry_run": False},
            )
            assert committed.status_code == 200
            c_data = committed.json()
            assert c_data["imported_count"] == 2
            admit_codes = [r["admit_code"] for r in c_data["registrations"]]
            assert len(set(admit_codes)) == 2
            assert all(code.startswith("ADM-") for code in admit_codes)

            # Check Admit Card JSON + SSR HTML
            card_json = org_a_client.get(f"/api/cbt/admit-cards/{admit_codes[0]}")
            assert card_json.status_code == 200
            assert card_json.json()["roll_number"] == "CS101"

            card_html = org_a_client.get(f"/cbt/admit-card/{admit_codes[0]}")
            assert card_html.status_code == 200
            assert "Aarav Mehta" in card_html.text
            assert admit_codes[0] in card_html.text

            # 4. Re-importing already-enrolled roll or email triggers Q06 duplicate block (409)
            dup_existing_csv = "roll_number,name,email\nCS101,Other Person,other@uni.edu\nCS999,Diya Again,diya@uni.edu\n"
            recheck = org_a_client.post(
                f"/api/controller/cbt/sessions/{sa_id}/roster/import",
                json={"csv_content": dup_existing_csv, "dry_run": True},
            )
            assert recheck.status_code == 200
            assert recheck.json()["error_count"] == 2
            assert recheck.json()["can_commit"] is False
            assert org_a_client.post(
                f"/api/controller/cbt/sessions/{sa_id}/roster/import",
                json={"csv_content": dup_existing_csv, "dry_run": False},
            ).status_code == 409

            # 5. Same candidate email imported into Org B reuses 1 User row cleanly
            org_b_import = org_b_client.post(
                f"/api/controller/cbt/sessions/{sb_id}/roster/import",
                json={"csv_content": "roll_number,name,email\nBETA-01,Aarav Mehta,aarav@uni.edu\n", "dry_run": False},
            )
            assert org_b_import.status_code == 200
            assert org_b_import.json()["imported_count"] == 1

            db = SessionLocal()
            try:
                assert db.query(User).filter(User.email == "aarav@uni.edu").count() == 1
                assert db.query(CBTRegistration).filter(CBTRegistration.session_id == sb_id).count() == 1
            finally:
                db.close()

            # Verify SSR CSV Upload works too
            ssr_preview = org_a_client.post(
                f"/controller/sessions/{sa_id}/roster/import",
                data={"action": "preview", "csv_content": "roll_number,name,email\nCS105,Kabir Rao,kabir@uni.edu"},
            )
            assert ssr_preview.status_code == 200
            assert "Dry-Run Preview:" in ssr_preview.text
            assert "1 valid row(s), 0 error(s)." in ssr_preview.text
    finally:
        app.dependency_overrides.clear()
        engine.dispose()


def test_open_registration_approval_queue_and_deadline_enforcement(tmp_path):
    """Open registration starts in pending_approval, blocks duplicate roll/email, allows Controller approval, and closes at start time."""
    engine, SessionLocal, override = _make_isolated_app(tmp_path, "p4_openreg.db")
    app.dependency_overrides[get_db] = override
    try:
        db = SessionLocal()
        try:
            ensure_super_admin(db, email="sa@quizzup.io", name="Root SA", password="supersecret123")
        finally:
            db.close()

        with TestClient(app) as sa_client, TestClient(app) as admin_client, TestClient(app) as cand_client:
            sa_client.post("/api/auth/login", json={"email": "sa@quizzup.io", "password": "supersecret123"})
            _setup_cbt_ready_org(
                SessionLocal, sa_client, admin_client,
                org_name="Open CBT College", admin_email="admin@open.edu", domain="open.edu",
            )
            quiz_id, _ = _create_cbt_quiz_with_question(admin_client, "Open Olympiad")

            # Future open-reg exam
            future_start = datetime.now(timezone.utc) + timedelta(hours=2)
            future_end = future_start + timedelta(hours=2)
            sched_open = admin_client.post(
                "/api/controller/cbt/schedule",
                json={
                    "quiz_id": quiz_id,
                    "scheduled_start_utc": future_start.isoformat(),
                    "scheduled_end_utc": future_end.isoformat(),
                    "duration_minutes": 60,
                    "open_registration_enabled": True,
                },
            ).json()
            s_code = sched_open["session_code"]
            s_id = sched_open["session_id"]

            # Public self-registration -> pending_approval
            r_reg = cand_client.post(
                f"/api/cbt/sessions/{s_code}/register",
                json={
                    "name": "Riya Sharma",
                    "email": "riya@cand.edu",
                    "roll_number": "EXT-01",
                    "password": "candpassword",
                },
            )
            assert r_reg.status_code == 201
            reg_data = r_reg.json()
            assert reg_data["eligibility_status"] == "pending_approval"
            admit_1 = reg_data["admit_code"]

            # Q06 duplicate roll_number -> 409
            assert cand_client.post(
                f"/api/cbt/sessions/{s_code}/register",
                json={"name": "Dup", "email": "other@cand.edu", "roll_number": "EXT-01", "password": "candpassword"},
            ).status_code == 409

            # Duplicate email with wrong password -> 401; with right password -> 409 (already registered)
            assert cand_client.post(
                f"/api/cbt/sessions/{s_code}/register",
                json={"name": "Riya", "email": "riya@cand.edu", "roll_number": "EXT-99", "password": "wrongpassword"},
            ).status_code == 401
            assert cand_client.post(
                f"/api/cbt/sessions/{s_code}/register",
                json={"name": "Riya", "email": "riya@cand.edu", "roll_number": "EXT-99", "password": "candpassword"},
            ).status_code == 409

            # While pending_approval, check-in is blocked even during active window
            db = SessionLocal()
            try:
                with pytest.raises(HTTPException) as exc_pending:
                    CBTService(db).verify_candidate_checkin(
                        s_code,
                        CBTCheckinRequest(admit_code=admit_1),
                        now_utc=future_start + timedelta(minutes=5),
                    )
                assert exc_pending.value.status_code == 403
                assert "pending_approval" in str(exc_pending.value.detail)
            finally:
                db.close()

            # Controller approves EXT-01 -> enrolled -> passes window check-in
            rev = admin_client.put(
                f"/api/controller/cbt/sessions/{s_id}/registrations/{reg_data['registration_id']}",
                json={"eligibility_status": "enrolled"},
            )
            assert rev.status_code == 200
            assert rev.json()["eligibility_status"] == "enrolled"

            # Register a 2nd candidate and disqualify via SSR review
            r2 = cand_client.post(
                f"/api/cbt/sessions/{s_code}/register",
                json={"name": "Arjun Verma", "email": "arjun@cand.edu", "roll_number": "EXT-02", "password": "candpassword"},
            ).json()
            assert admin_client.post(
                f"/controller/sessions/{s_id}/registrations/{r2['registration_id']}/review",
                data={"eligibility_status": "disqualified"},
                follow_redirects=False,
            ).status_code == 303

            db = SessionLocal()
            try:
                with pytest.raises(HTTPException) as exc_dq:
                    CBTService(db).verify_candidate_checkin(
                        s_code,
                        CBTCheckinRequest(admit_code=r2["admit_code"]),
                        now_utc=future_start + timedelta(minutes=5),
                    )
                assert exc_dq.value.status_code == 403
                assert "disqualified" in str(exc_dq.value.detail)
            finally:
                db.close()

            # Started exam -> open registration closes at scheduled_start_utc -> 403
            past_start = datetime.now(timezone.utc) - timedelta(minutes=5)
            started_open = admin_client.post(
                "/api/controller/cbt/schedule",
                json={
                    "quiz_id": quiz_id,
                    "scheduled_start_utc": past_start.isoformat(),
                    "scheduled_end_utc": (datetime.now(timezone.utc) + timedelta(hours=1)).isoformat(),
                    "duration_minutes": 45,
                    "open_registration_enabled": True,
                },
            ).json()
            closed_reg = cand_client.post(
                f"/api/cbt/sessions/{started_open['session_code']}/register",
                json={"name": "Late User", "email": "late@cand.edu", "roll_number": "EXT-LATE", "password": "candpassword"},
            )
            assert closed_reg.status_code == 403
    finally:
        app.dependency_overrides.clear()
        engine.dispose()


def test_cbt_public_join_blocked_and_strict_time_window_checkin(tmp_path):
    """Verify public /join is blocked (403) on CBT codes and UTC time-window + Admit Code rules are strictly enforced."""
    engine, SessionLocal, override = _make_isolated_app(tmp_path, "p4_checkin.db")
    app.dependency_overrides[get_db] = override
    try:
        db = SessionLocal()
        try:
            ensure_super_admin(db, email="sa@quizzup.io", name="Root SA", password="supersecret123")
        finally:
            db.close()

        with TestClient(app) as sa_client, TestClient(app) as admin_client, TestClient(app) as cand_client:
            sa_client.post("/api/auth/login", json={"email": "sa@quizzup.io", "password": "supersecret123"})
            _setup_cbt_ready_org(
                SessionLocal, sa_client, admin_client,
                org_name="Window Exam Center", admin_email="admin@win.edu", domain="win.edu",
            )
            quiz_id, _ = _create_cbt_quiz_with_question(admin_client, "Strict Window Exam")

            # Live window started 2 minutes ago, 15 min cutoff, 90 min total window
            start_dt = datetime.now(timezone.utc) - timedelta(minutes=2)
            end_dt = start_dt + timedelta(minutes=90)
            sched = admin_client.post(
                "/api/controller/cbt/schedule",
                json={
                    "quiz_id": quiz_id,
                    "scheduled_start_utc": start_dt.isoformat(),
                    "scheduled_end_utc": end_dt.isoformat(),
                    "duration_minutes": 60,
                    "late_join_cutoff_minutes": 15,
                },
            ).json()
            s_id = sched["session_id"]
            s_code = sched["session_code"]

            imp = admin_client.post(
                f"/api/controller/cbt/sessions/{s_id}/roster/import",
                json={"csv_content": "roll_number,name,email\nROLL-01,Neha Singh,neha@win.edu\nROLL-02,Raj Patel,raj@win.edu", "dry_run": False},
            )
            assert imp.status_code == 200
            admit_1 = imp.json()["registrations"][0]["admit_code"]

            # 1. Public PIN /join endpoints block CBT session codes
            assert cand_client.post(
                f"/api/sessions/{s_code}/join",
                json={"student_name": "Neha", "student_identifier": "ROLL-01"},
            ).status_code == 403
            ssr_join = cand_client.post(
                "/join",
                data={"session_code": s_code, "student_name": "Neha", "student_identifier": "ROLL-01"},
            )
            assert ssr_join.status_code == 400
            assert "/cbt/checkin" in ssr_join.text

            # 2. Deterministic service-level time-window checks
            db = SessionLocal()
            try:
                svc = CBTService(db)
                other_user = User(
                    email="other@win.edu",
                    password_hash="x",
                    name="Other",
                    role="student",
                    platform_role="user",
                    created_at="2026-12-03T00:00:00Z",
                )
                db.add(other_user)
                db.commit()

                # Wrong admit code -> 403
                with pytest.raises(HTTPException) as exc:
                    svc.verify_candidate_checkin(s_code, CBTCheckinRequest(admit_code="ADM-BAD999"), now_utc=start_dt + timedelta(minutes=1))
                assert exc.value.status_code == 403

                # Wrong logged-in user -> 403
                with pytest.raises(HTTPException) as exc:
                    svc.verify_candidate_checkin(
                        s_code,
                        CBTCheckinRequest(admit_code=admit_1),
                        current_user=other_user,
                        now_utc=start_dt + timedelta(minutes=1),
                    )
                assert exc.value.status_code == 403

                # Mismatched roll number -> 403
                with pytest.raises(HTTPException) as exc:
                    svc.verify_candidate_checkin(
                        s_code,
                        CBTCheckinRequest(admit_code=admit_1, roll_number="WRONG-ROLL"),
                        now_utc=start_dt + timedelta(minutes=1),
                    )
                assert exc.value.status_code == 403

                # Before scheduled_start_utc -> 403
                with pytest.raises(HTTPException) as exc:
                    svc.verify_candidate_checkin(
                        s_code,
                        CBTCheckinRequest(admit_code=admit_1),
                        now_utc=start_dt - timedelta(minutes=1),
                    )
                assert exc.value.status_code == 403

                # After late_join_cutoff_minutes for enrolled candidate -> 403
                with pytest.raises(HTTPException) as exc:
                    svc.verify_candidate_checkin(
                        s_code,
                        CBTCheckinRequest(admit_code=admit_1),
                        now_utc=start_dt + timedelta(minutes=16),
                    )
                assert exc.value.status_code == 403

                # Past scheduled_end_utc -> 403
                with pytest.raises(HTTPException) as exc:
                    svc.verify_candidate_checkin(
                        s_code,
                        CBTCheckinRequest(admit_code=admit_1),
                        now_utc=end_dt + timedelta(minutes=1),
                    )
                assert exc.value.status_code == 403
            finally:
                db.close()

            # 3. Live API + SSR check-in inside valid window transitions enrolled -> checked_in
            checkin_api = cand_client.post(
                f"/api/cbt/sessions/{s_code}/checkin",
                json={"admit_code": admit_1, "roll_number": "ROLL-01"},
            )
            assert checkin_api.status_code == 200
            assert checkin_api.json()["checked_in"] is True
            assert checkin_api.json()["eligibility_status"] == "checked_in"

            # Reconnect after late cutoff (e.g. start + 40m < end_dt) succeeds because already checked_in!
            db = SessionLocal()
            try:
                reconnect = CBTService(db).verify_candidate_checkin(
                    s_code,
                    CBTCheckinRequest(admit_code=admit_1),
                    now_utc=start_dt + timedelta(minutes=40),
                )
                assert reconnect["checked_in"] is True
            finally:
                db.close()

            # SSR portal pages smoke check
            assert cand_client.get("/cbt/checkin").status_code == 200
            ssr_checkin = cand_client.post(
                "/cbt/checkin",
                data={"session_code": s_code, "admit_code": admit_1, "roll_number": "ROLL-01"},
            )
            assert ssr_checkin.status_code == 200
            assert "Check-In Verified:" in ssr_checkin.text
            assert admin_client.get("/controller/cbt").status_code == 200
            assert cand_client.get(f"/cbt/{s_code}/register").status_code == 200
    finally:
        app.dependency_overrides.clear()
        engine.dispose()


def test_alembic_migration_eight_cbt_tables_and_downgrade(tmp_path):
    """Migration #8 upgrades a9d4e2f7c801 -> c1f8a3d5b209 cleanly with constraints and downgrades cleanly."""
    mig_db = tmp_path / "mig8_test.db"
    env = os.environ.copy()
    env["DATABASE_URL"] = f"sqlite:///{mig_db.as_posix()}"

    subprocess.run(
        [sys.executable, "-m", "alembic", "upgrade", "a9d4e2f7c801"],
        env=env,
        capture_output=True,
        text=True,
        check=True,
    )

    subprocess.run(
        [sys.executable, "-m", "alembic", "upgrade", "c1f8a3d5b209"],
        env=env,
        capture_output=True,
        text=True,
        check=True,
    )

    eng = create_engine(env["DATABASE_URL"])
    with eng.connect() as conn:
        rev = conn.execute(text("SELECT version_num FROM alembic_version")).scalar_one()
        tables = {
            row[0]
            for row in conn.execute(
                text("SELECT name FROM sqlite_master WHERE type='table'")
            ).fetchall()
        }
    assert rev == "c1f8a3d5b209"
    assert {"cbt_exam_configs", "cbt_registrations"}.issubset(tables)

    subprocess.run(
        [sys.executable, "-m", "alembic", "downgrade", "a9d4e2f7c801"],
        env=env,
        capture_output=True,
        text=True,
        check=True,
    )
    with eng.connect() as conn:
        rev_down = conn.execute(text("SELECT version_num FROM alembic_version")).scalar_one()
        tables_after = {
            row[0]
            for row in conn.execute(
                text("SELECT name FROM sqlite_master WHERE type='table'")
            ).fetchall()
        }
    assert rev_down == "a9d4e2f7c801"
    assert "cbt_exam_configs" not in tables_after
    assert "cbt_registrations" not in tables_after
    eng.dispose()
