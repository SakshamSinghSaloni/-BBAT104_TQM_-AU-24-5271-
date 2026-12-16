"""
Integration, Security & Q06 Verification Suite for Phase 5:
- NTA 5-State Evaluation Rules (answered + answered_marked_review counted; marked_review/unanswered = 0)
- Negative Marking Ratio Calculation & Fractional Float Persistence
- Continuous Autosave Q06 UPSERT (UNIQUE(participant_id, question_id))
- Authoritative Server Timer, Capped Schedule End Window, Grace Cutoff & Auto-Finalization
- Disconnect / Reload Resume without Duplicate Participant Rows + Deterministic Option Order
- Idempotent Double-Submit Protection & Delayed Result Concealment (Private until Publish)
- Alembic Migration #9 Upgrade & Clean Downgrade Parity (c1f8a3d5b209 <-> d4e7f1b8c302)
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
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import sessionmaker

from backend.database import get_db, init_db
from backend.db_models import CBTResponse, Participant, Submission
from backend.main import app
from backend.models import CBTResponseUpsertRequest
from backend.services.cbt_service import CBTService
from backend.services.grading_service import GradingService
from backend.services.super_admin_service import ensure_super_admin


def _make_isolated_app(tmp_path, db_name: str = "p5_test.db"):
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


def _bootstrap_cbt_exam(
    SessionLocal,
    sa_client: TestClient,
    admin_client: TestClient,
    *,
    duration_minutes: int = 30,
    start_offset_minutes: int = -2,
    end_offset_minutes: int = 90,
    negative_marking_ratio: float = 0.25,
    extra_small_point_question: bool = False,
):
    ensure_db = SessionLocal()
    try:
        ensure_super_admin(ensure_db, email="sa@quizzup.io", name="Root SA", password="supersecret123")
    finally:
        ensure_db.close()

    assert sa_client.post(
        "/api/auth/login",
        json={"email": "sa@quizzup.io", "password": "supersecret123"},
    ).status_code == 200

    reg = admin_client.post(
        "/api/institutions/register",
        json={
            "institution_name": "CBT Runner University",
            "inst_type": "university",
            "official_domain": "cbtrunner.edu",
            "admin_name": "Exam Dean",
            "admin_email": "dean@cbtrunner.edu",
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

    q_resp = admin_client.post("/api/quizzes", json={"title": "Phase 5 CBT Paper", "mode": "cbt"})
    assert q_resp.status_code == 201
    quiz_id = q_resp.json()["id"]

    questions_spec = [
        {
            "question_text": "What is the time complexity of quicksort average case?",
            "question_type": "mcq",
            "options": ["O(1)", "O(n)", "O(n log n)", "O(n^2)"],
            "correct_answer": "O(n log n)",
            "points": 4,
        },
        {
            "question_text": "HTTP is stateless by default.",
            "question_type": "true_false",
            "options": ["True", "False"],
            "correct_answer": "True",
            "points": 4,
        },
        {
            "question_text": "What port does HTTPS use by default?",
            "question_type": "short_answer",
            "options": None,
            "correct_answer": "443",
            "points": 4,
        },
        {
            "question_text": "Which structure enforces LIFO order?",
            "question_type": "mcq",
            "options": ["Queue", "Stack", "Heap", "Graph"],
            "correct_answer": "Stack",
            "points": 4,
        },
    ]
    if extra_small_point_question:
        questions_spec.append({
            "question_text": "Fractional penalty check question",
            "question_type": "true_false",
            "options": ["True", "False"],
            "correct_answer": "True",
            "points": 1,
        })

    q_ids = []
    for spec in questions_spec:
        added = admin_client.post(f"/api/quizzes/{quiz_id}/questions", json=spec)
        assert added.status_code == 201
        q_ids.append(added.json()["id"])

    now_dt = datetime.now(timezone.utc)
    sched = admin_client.post(
        "/api/controller/cbt/schedule",
        json={
            "quiz_id": quiz_id,
            "scheduled_start_utc": (now_dt + timedelta(minutes=start_offset_minutes)).isoformat(),
            "scheduled_end_utc": (now_dt + timedelta(minutes=end_offset_minutes)).isoformat(),
            "duration_minutes": duration_minutes,
            "late_join_cutoff_minutes": 15,
            "negative_marking_ratio": negative_marking_ratio,
        },
    )
    assert sched.status_code == 201
    s_data = sched.json()

    imp = admin_client.post(
        f"/api/controller/cbt/sessions/{s_data['session_id']}/roster/import",
        json={
            "csv_content": "roll_number,name,email\nROLL-501,Ananya Verma,ananya@cbtrunner.edu\nROLL-502,Rohan Das,rohan@cbtrunner.edu",
            "dry_run": False,
        },
    )
    assert imp.status_code == 200
    regs = imp.json()["registrations"]
    return s_data, quiz_id, q_ids, regs


def test_negative_marking_and_five_state_nta_evaluation_rules():
    """Verify NTA 5-state evaluation matrix and negative marking precision (incl. fractional penalties)."""
    # 1. Answered + Correct -> +4
    ok1, pts1, _ = GradingService.evaluate_cbt_response("mcq", 4, 0.25, "Stack", "Stack", "answered")
    assert ok1 is True and pts1 == 4

    # 2. Answered & Marked for Review + Correct -> COUNTED (+4)
    ok2, pts2, _ = GradingService.evaluate_cbt_response(
        "mcq", 4, 0.25, "O(n log n)", "O(n log n)", "answered_marked_review"
    )
    assert ok2 is True and pts2 == 4

    # 3. Answered + Incorrect -> -1 (4 * 0.25)
    ok3, pts3, _ = GradingService.evaluate_cbt_response("mcq", 4, 0.25, "Queue", "Stack", "answered")
    assert ok3 is False and pts3 == -1

    # 4. Fractional penalty: 1 pt * 0.25 wrong -> -0.25
    ok_frac, pts_frac, _ = GradingService.evaluate_cbt_response(
        "true_false", 1, 0.25, "False", "True", "answered_marked_review"
    )
    assert ok_frac is False and pts_frac == -0.25

    # 5. Marked for Review WITHOUT answered_marked_review (even if stale answer passed) -> NOT evaluated (0 penalty!)
    ok4, pts4, _ = GradingService.evaluate_cbt_response(
        "mcq", 4, 0.25, "WrongOption", "Stack", "marked_review"
    )
    assert ok4 is None and pts4 == 0

    # 6. Not Answered / Not Visited -> NOT evaluated (0 penalty)
    ok5, pts5, _ = GradingService.evaluate_cbt_response("mcq", 4, 0.25, "", "Stack", "not_answered")
    ok6, pts6, _ = GradingService.evaluate_cbt_response("mcq", 4, 0.25, None, "Stack", "not_visited")
    assert ok5 is None and pts5 == 0
    assert ok6 is None and pts6 == 0


def test_cbt_five_state_autosave_resume_and_deterministic_options(tmp_path):
    """Test Q06 response UPSERT, 5 palette states, disconnect resume without dup Participant, and SSR runner UI."""
    engine, SessionLocal, override = _make_isolated_app(tmp_path, "p5_resume.db")
    app.dependency_overrides[get_db] = override
    try:
        with (
            TestClient(app) as sa_client,
            TestClient(app) as admin_client,
            TestClient(app) as cand_client,
            TestClient(app) as reconnect_client,
        ):
            s_data, _quiz_id, q_ids, regs = _bootstrap_cbt_exam(
                SessionLocal, sa_client, admin_client, negative_marking_ratio=0.25, extra_small_point_question=True
            )
            s_code = s_data["session_code"]
            s_id = s_data["session_id"]
            admit_1 = regs[0]["admit_code"]

            # Unauthenticated start -> 401; SSR /take -> 303 redirect to /cbt/checkin
            assert cand_client.post(f"/api/cbt/sessions/{s_code}/start").status_code == 401
            redir = cand_client.get(f"/cbt/{s_code}/take", follow_redirects=False)
            assert redir.status_code == 303
            assert f"/cbt/checkin?code={s_code}" in redir.headers["location"]

            # Candidate checks in & starts attempt (cookie is set on cand_client automatically)
            checkin = cand_client.post(
                f"/api/cbt/sessions/{s_code}/checkin",
                json={"admit_code": admit_1, "roll_number": "ROLL-501"},
            )
            assert checkin.status_code == 200

            started = cand_client.post(f"/api/cbt/sessions/{s_code}/start")
            assert started.status_code == 200
            st_data = started.json()
            assert st_data["already_submitted"] is False
            assert len(st_data["questions"]) == 5
            assert all("correct_answer" not in q for q in st_data["questions"])
            initial_q1_options = list(st_data["questions"][0]["options"])
            participant_id = st_data["participant_id"]
            deadline_1 = st_data["server_deadline_utc"]

            # Exercise all 5 NTA palette transitions + Q06 re-save overwrite on Q1
            # 1) Wrong Q1 first, then update Q1 to correct -> must keep strictly 1 CBTResponse row!
            assert cand_client.put(
                f"/api/cbt/sessions/{s_code}/response",
                json={"question_id": q_ids[0], "selected_answer": "O(1)", "palette_state": "answered", "time_spent_sec": 8},
            ).status_code == 200
            up1 = cand_client.put(
                f"/api/cbt/sessions/{s_code}/response",
                json={"question_id": q_ids[0], "selected_answer": "O(n log n)", "palette_state": "answered", "time_spent_sec": 14},
            )
            assert up1.status_code == 200

            # 2) Q2 -> Answered & Marked for Review (correct = True -> counted!)
            assert cand_client.put(
                f"/api/cbt/sessions/{s_code}/response",
                json={"question_id": q_ids[1], "selected_answer": "True", "palette_state": "answered_marked_review", "time_spent_sec": 10},
            ).status_code == 200

            # 3) Q3 -> Marked for Review ONLY (empty answer -> unattempted)
            assert cand_client.put(
                f"/api/cbt/sessions/{s_code}/response",
                json={"question_id": q_ids[2], "selected_answer": None, "palette_state": "marked_review", "time_spent_sec": 5},
            ).status_code == 200

            # 4) Q4 -> Select then Clear -> blank coerces answered -> not_answered!
            up4 = cand_client.put(
                f"/api/cbt/sessions/{s_code}/response",
                json={"question_id": q_ids[3], "selected_answer": "   ", "palette_state": "answered", "time_spent_sec": 4},
            )
            assert up4.status_code == 200
            assert up4.json()["palette_state"] == "not_answered"

            # 5) Q5 (1-pt question) -> Wrong answer to verify -0.25 fractional deduction cleanly!
            assert cand_client.put(
                f"/api/cbt/sessions/{s_code}/response",
                json={"question_id": q_ids[4], "selected_answer": "False", "palette_state": "answered", "time_spent_sec": 6},
            ).status_code == 200

            # Invalid question ID rejected cleanly (400)
            assert cand_client.put(
                f"/api/cbt/sessions/{s_code}/response",
                json={"question_id": 999999, "selected_answer": "X", "palette_state": "answered"},
            ).status_code == 400

            # Q06 verify DB has 1 Participant & strictly 5 CBTResponse rows (no duplicates!)
            db = SessionLocal()
            try:
                assert db.query(Participant).filter(Participant.session_id == s_id).count() == 1
                assert db.query(CBTResponse).filter(CBTResponse.participant_id == participant_id).count() == 5
            finally:
                db.close()

            # Simulate total browser disconnect -> fresh reconnect client resumes using Admit Code
            resumed = reconnect_client.get(f"/api/cbt/sessions/{s_code}/state?admit_code={admit_1}")
            assert resumed.status_code == 200
            r_data = resumed.json()
            assert r_data["participant_id"] == participant_id
            assert r_data["server_deadline_utc"] == deadline_1
            assert r_data["questions"][0]["options"] == initial_q1_options
            assert r_data["questions"][0]["selected_answer"] == "O(n log n)"
            assert r_data["questions"][0]["palette_state"] == "answered"
            assert r_data["questions"][1]["palette_state"] == "answered_marked_review"
            assert r_data["questions"][2]["palette_state"] == "marked_review"
            assert r_data["questions"][3]["palette_state"] == "not_answered"
            assert r_data["questions"][4]["palette_state"] == "answered"
            assert r_data["palette_counts"]["attempted_for_evaluation"] == 3

            # Verify SSR 5-state CBT Exam Runner page renders cleanly (cookie or query)
            take_html = reconnect_client.get(f"/cbt/{s_code}/take?admit_code={admit_1}")
            assert take_html.status_code == 200
            assert "cbtRunnerApp" in take_html.text
            assert "cbtTimerDisplay" in take_html.text
            assert "Answered &amp; Marked (Evaluated)" in take_html.text

            # Finalize & verify internal analytics score: +4 (Q1) + 4 (Q2) + 0 (Q3) + 0 (Q4) - 0.25 (Q5) = 7.75
            sub = reconnect_client.post(f"/api/cbt/sessions/{s_code}/submit", json={"admit_code": admit_1})
            assert sub.status_code == 200
            admin_results = admin_client.get(f"/api/sessions/{s_id}/results")
            assert admin_results.status_code == 200
            assert admin_results.json()["leaderboard"][0]["score"] == 7.75
    finally:
        app.dependency_overrides.clear()
        engine.dispose()


def test_timer_expiry_grace_window_and_auto_finalization(tmp_path):
    """Verify server deadline cap against scheduled_end_utc, grace cutoff (409), and auto-finalization."""
    engine, SessionLocal, override = _make_isolated_app(tmp_path, "p5_timer.db")
    app.dependency_overrides[get_db] = override
    try:
        with TestClient(app) as sa_client, TestClient(app) as admin_client:
            # Schedule window ends in 10 minutes even though duration_minutes=60 -> deadline MUST cap at scheduled_end_utc!
            s_data, _quiz_id, q_ids, regs = _bootstrap_cbt_exam(
                SessionLocal,
                sa_client,
                admin_client,
                duration_minutes=60,
                start_offset_minutes=-2,
                end_offset_minutes=10,
                negative_marking_ratio=0.25,
            )
            s_code = s_data["session_code"]
            s_id = s_data["session_id"]
            admit_1 = regs[0]["admit_code"]

            t0 = datetime.now(timezone.utc)
            db = SessionLocal()
            try:
                svc = CBTService(db)
                state = svc.start_or_resume_cbt_attempt(s_code, admit_code=admit_1, now_utc=t0)
                pid = state["participant_id"]
                assert state["remaining_seconds"] <= 605  # capped by scheduled_end_utc (~10m), NOT 3600s

                # Autosave Q1 at t0 + 1m
                svc.upsert_cbt_response(
                    s_code,
                    CBTResponseUpsertRequest(
                        question_id=q_ids[0],
                        selected_answer="O(n log n)",
                        palette_state="answered",
                    ),
                    admit_code=admit_1,
                    now_utc=t0 + timedelta(minutes=1),
                )

                # Simulate deadline + 3s (inside 5s grace) -> allowed cleanly
                from backend.models import parse_utc_iso_string

                deadline_dt = parse_utc_iso_string(state["server_deadline_utc"])
                in_grace = svc.upsert_cbt_response(
                    s_code,
                    CBTResponseUpsertRequest(
                        question_id=q_ids[1],
                        selected_answer="True",
                        palette_state="answered",
                    ),
                    admit_code=admit_1,
                    now_utc=deadline_dt + timedelta(seconds=3),
                )
                assert in_grace["saved"] is True

                # Past 5s grace cutoff -> raises HTTP 409 AND auto-finalizes in DB!
                with pytest.raises(HTTPException) as exc_exp:
                    svc.upsert_cbt_response(
                        s_code,
                        CBTResponseUpsertRequest(
                            question_id=q_ids[2],
                            selected_answer="443",
                            palette_state="answered",
                        ),
                        admit_code=admit_1,
                        now_utc=deadline_dt + timedelta(seconds=10),
                    )
                assert exc_exp.value.status_code == 409
                assert "expired" in str(exc_exp.value.detail).lower()

                p_row = db.query(Participant).filter(Participant.id == pid).one()
                assert p_row.attempt_status == "expired_auto_submitted"
                subs = db.query(Submission).filter(Submission.participant_id == pid).all()
                assert len(subs) == 4  # All 4 quiz questions finalized!
                total = sum(s.points_awarded for s in subs)
                assert total == 8  # Q1 (+4) + Q2 (+4), Q3 late write rejected cleanly

                # Heartbeat & Receipt now confirm expired_auto_submitted cleanly
                hb = svc.heartbeat_cbt_attempt(s_code, admit_code=admit_1, now_utc=deadline_dt + timedelta(seconds=20))
                assert hb["expired"] is True
                assert hb["attempt_status"] == "expired_auto_submitted"
                assert hb["remaining_seconds"] == 0
            finally:
                db.close()

            admin_res = admin_client.get(f"/api/sessions/{s_id}/results")
            assert admin_res.status_code == 200
            assert admin_res.json()["leaderboard"][0]["score"] == 8
    finally:
        app.dependency_overrides.clear()
        engine.dispose()


def test_double_submit_idempotency_delayed_result_privacy_and_legacy_route_block(tmp_path):
    """Verify idempotent submit, no score/key leak until publish, and legacy route blocks on CBT."""
    engine, SessionLocal, override = _make_isolated_app(tmp_path, "p5_submit.db")
    app.dependency_overrides[get_db] = override
    try:
        with (
            TestClient(app) as sa_client,
            TestClient(app) as admin_client,
            TestClient(app) as cand_client,
        ):
            s_data, _quiz_id, q_ids, regs = _bootstrap_cbt_exam(SessionLocal, sa_client, admin_client)
            s_code = s_data["session_code"]
            admit_1 = regs[0]["admit_code"]

            assert cand_client.post(
                f"/api/cbt/sessions/{s_code}/checkin",
                json={"admit_code": admit_1},
            ).status_code == 200
            started = cand_client.post(f"/api/cbt/sessions/{s_code}/start").json()
            pid = started["participant_id"]

            assert cand_client.put(
                f"/api/cbt/sessions/{s_code}/response",
                json={"question_id": q_ids[0], "selected_answer": "O(n log n)", "palette_state": "answered"},
            ).status_code == 200

            # 1st explicit submit -> concealed receipt (`already_submitted=False`)
            sub1 = cand_client.post(f"/api/cbt/sessions/{s_code}/submit")
            assert sub1.status_code == 200
            r1 = sub1.json()
            assert r1["submitted"] is True
            assert r1["already_submitted"] is False
            assert r1["results_published"] is False
            assert r1["attempted_count"] == 1
            for forbidden_key in ("total_score", "score", "percentage", "details", "correct_answer"):
                assert forbidden_key not in r1

            # 2nd / concurrent submit replay -> idempotent (`already_submitted=True`), ZERO dup rows
            sub2 = cand_client.post(f"/api/cbt/sessions/{s_code}/submit")
            assert sub2.status_code == 200
            assert sub2.json()["already_submitted"] is True
            assert sub2.json()["submitted_at"] == r1["submitted_at"]

            # Post-submit autosave blocked (409)
            assert cand_client.put(
                f"/api/cbt/sessions/{s_code}/response",
                json={"question_id": q_ids[1], "selected_answer": "True", "palette_state": "answered"},
            ).status_code == 409

            db = SessionLocal()
            try:
                assert db.query(Submission).filter(Submission.participant_id == pid).count() == 4
            finally:
                db.close()

            # Legacy student routes cannot bypass CBT delayed-result lock!
            assert cand_client.get(f"/session/{s_code}/take?participant_id={pid}").status_code == 403
            assert cand_client.get(f"/session/{s_code}/results?participant_id={pid}").status_code == 403

            # SSR /cbt/{code}/take after submit redirects to /submitted; /submitted conceals marks
            after_take = cand_client.get(f"/cbt/{s_code}/take", follow_redirects=False)
            assert after_take.status_code == 303
            assert f"/cbt/{s_code}/submitted" in after_take.headers["location"]

            receipt_page = cand_client.get(f"/cbt/{s_code}/submitted")
            assert receipt_page.status_code == 200
            assert "Withheld Pending Exam Controller Verification" in receipt_page.text
            assert "O(n log n)" not in receipt_page.text
    finally:
        app.dependency_overrides.clear()
        engine.dispose()


def test_alembic_migration_nine_cbt_responses_and_downgrade(tmp_path):
    """Migration #9 upgrades c1f8a3d5b209 -> d4e7f1b8c302 with Q06 constraints and downgrades cleanly."""
    mig_db = tmp_path / "mig9_test.db"
    env = os.environ.copy()
    env["DATABASE_URL"] = f"sqlite:///{mig_db.as_posix()}"

    subprocess.run(
        [sys.executable, "-m", "alembic", "upgrade", "c1f8a3d5b209"],
        env=env,
        capture_output=True,
        text=True,
        check=True,
    )
    subprocess.run(
        [sys.executable, "-m", "alembic", "upgrade", "d4e7f1b8c302"],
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
        p_cols = {row[1] for row in conn.execute(text("PRAGMA table_info('participants')")).fetchall()}

        # Verify Q06 UNIQUE(participant_id, question_id)
        conn.execute(
            text(
                "INSERT INTO quizzes (title, mode, created_at, updated_at) "
                "VALUES ('Mig9 Quiz', 'cbt', '2026-12-03T00:00:00Z', '2026-12-03T00:00:00Z')"
            )
        )
        qid = conn.execute(text("SELECT id FROM quizzes WHERE title='Mig9 Quiz'")).scalar_one()
        conn.execute(
            text(
                "INSERT INTO questions (quiz_id, question_text, question_type, correct_answer, points, order_index, created_at) "
                f"VALUES ({qid}, 'Q1', 'true_false', 'True', 1, 0, '2026-12-03T00:00:00Z')"
            )
        )
        ques_id = conn.execute(text("SELECT id FROM questions")).scalar_one()
        conn.execute(
            text(
                "INSERT INTO sessions (quiz_id, session_code, status, started_at) "
                f"VALUES ({qid}, 'MIG901', 'scheduled', '2026-12-03T00:00:00Z')"
            )
        )
        sess_id = conn.execute(text("SELECT id FROM sessions")).scalar_one()
        conn.execute(
            text(
                "INSERT INTO participants (session_id, student_name, student_identifier, joined_at) "
                f"VALUES ({sess_id}, 'Test Cand', 'R1', '2026-12-03T00:00:00Z')"
            )
        )
        pid = conn.execute(text("SELECT id FROM participants")).scalar_one()
        conn.execute(
            text(
                "INSERT INTO cbt_responses (participant_id, question_id, selected_answer, palette_state, time_spent_sec, updated_at) "
                f"VALUES ({pid}, {ques_id}, 'True', 'answered', 5, '2026-12-03T00:00:00Z')"
            )
        )

    with pytest.raises(IntegrityError):
        with eng.begin() as conn:
            conn.execute(
                text(
                    "INSERT INTO cbt_responses (participant_id, question_id, selected_answer, palette_state, time_spent_sec, updated_at) "
                    f"VALUES ({pid}, {ques_id}, 'False', 'answered', 6, '2026-12-03T00:00:00Z')"
                )
            )

    assert rev == "d4e7f1b8c302"
    assert "cbt_responses" in tables
    assert {"user_id", "server_deadline_utc", "last_heartbeat_at", "attempt_status"}.issubset(p_cols)

    subprocess.run(
        [sys.executable, "-m", "alembic", "downgrade", "c1f8a3d5b209"],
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
        p_cols_after = {row[1] for row in conn.execute(text("PRAGMA table_info('participants')")).fetchall()}
    assert rev_down == "c1f8a3d5b209"
    assert "cbt_responses" not in tables_after
    assert "server_deadline_utc" not in p_cols_after
    eng.dispose()


def test_cbt_save_and_next_loops_back_to_first_question(client):
    """Verify CBT runner advanceNext() wraps cleanly from the last question back to index 0."""
    js_resp = client.get("/static/js/app.js")
    assert js_resp.status_code == 200
    cbt_block = js_resp.text.split("function initCBTRunner()")[1]
    assert "function advanceNext()" in cbt_block
    assert "showQuestion((currentIdx + 1) % cards.length)" in cbt_block


def test_cbt_live_sync_anchors_and_monitors_present(tmp_path):
    """Verify Controller, Proctor, and Candidate Receipt templates expose live-sync anchors and JS monitors."""
    eng, SessionLocal, override = _make_isolated_app(tmp_path, "cbt_live_sync.db")
    app.dependency_overrides[get_db] = override
    try:
        with (
            TestClient(app) as sa_client,
            TestClient(app) as admin_client,
            TestClient(app) as cand_client,
        ):
            s_data, _quiz_id, q_ids, regs = _bootstrap_cbt_exam(SessionLocal, sa_client, admin_client)
            sid = s_data["session_id"]
            s_code = s_data["session_code"]
            admit_1 = regs[0]["admit_code"]

            # 1. Controller Session Detail SSR anchors (before publish)
            ctrl_html = admin_client.get(f"/controller/sessions/{sid}")
            assert ctrl_html.status_code == 200
            for anchor in (
                'id="controllerCbtMonitor"',
                f'data-session-id="{sid}"',
                'data-results-published="0"',
                'id="controllerLiveStatus"',
                'id="ctrlCompletedCount"',
                'id="ctrlAverageScore"',
                'id="ctrlHighestScore"',
                'id="ctrlTotalAnomalies"',
                'id="controllerPublishArea"',
                'id="controllerGradebookBody"',
            ):
                assert anchor in ctrl_html.text

            # 2. Proctor Console SSR anchors
            proc_html = admin_client.get(f"/proctor/sessions/{sid}")
            assert proc_html.status_code == 200
            for anchor in (
                'id="proctorConsoleMonitor"',
                f'data-session-id="{sid}"',
                'id="proctorLiveStatus"',
                'id="proctorOnlineCount"',
                'id="proctorStaleCount"',
                'id="proctorOfflineCount"',
                'id="proctorSubmittedCount"',
                'id="proctorTotalAnomalies"',
                'id="proctorRosterCount"',
                'id="proctorCandidatesBody"',
                'id="proctorEventsCount"',
                'id="proctorEventsContainer"',
            ):
                assert anchor in proc_html.text

            # 3. Candidate checks in, answers one question, and submits -> receipt withheld initially
            assert cand_client.post(
                f"/api/cbt/sessions/{s_code}/checkin",
                json={"admit_code": admit_1},
            ).status_code == 200
            assert cand_client.post(f"/api/cbt/sessions/{s_code}/start").status_code == 200
            assert cand_client.put(
                f"/api/cbt/sessions/{s_code}/response",
                json={"question_id": q_ids[0], "selected_answer": "O(n log n)", "palette_state": "answered"},
            ).status_code == 200
            assert cand_client.post(f"/api/cbt/sessions/{s_code}/submit").status_code == 200

            sub_html_before = cand_client.get(f"/cbt/{s_code}/submitted")
            assert sub_html_before.status_code == 200
            assert 'id="cbtReceiptMonitor"' in sub_html_before.text
            assert f'data-session-code="{s_code}"' in sub_html_before.text
            assert 'data-results-published="0"' in sub_html_before.text
            assert 'id="cbtReceiptPublishStatus"' in sub_html_before.text
            assert 'id="cbtReceiptActions"' in sub_html_before.text
            assert 'id="viewOfficialScorecardBtn"' not in sub_html_before.text

            receipt_before = cand_client.get(f"/api/cbt/sessions/{s_code}/receipt", params={"admit_code": admit_1})
            assert receipt_before.status_code == 200
            assert receipt_before.json()["results_published"] is False

            # 4. Controller publishes results -> analytics, proctor & receipt API/SSR flip cleanly
            pub_resp = admin_client.post(f"/api/controller/cbt/sessions/{sid}/publish")
            assert pub_resp.status_code == 200

            analytics_after = admin_client.get(f"/api/controller/cbt/sessions/{sid}/analytics")
            assert analytics_after.status_code == 200
            assert analytics_after.json()["results_published"] is True
            assert analytics_after.json()["completed_count"] == 1

            proctor_after = admin_client.get(f"/api/proctor/sessions/{sid}")
            assert proctor_after.status_code == 200
            assert proctor_after.json()["summary"]["submitted"] == 1

            receipt_after = cand_client.get(f"/api/cbt/sessions/{s_code}/receipt", params={"admit_code": admit_1})
            assert receipt_after.status_code == 200
            assert receipt_after.json()["results_published"] is True

            sub_html_after = cand_client.get(f"/cbt/{s_code}/submitted")
            assert sub_html_after.status_code == 200
            assert 'data-results-published="1"' in sub_html_after.text
            assert 'id="viewOfficialScorecardBtn"' in sub_html_after.text

            # 5. Live monitor JS hooks & guard present in /static/js/app.js
            js_resp = admin_client.get("/static/js/app.js")
            assert js_resp.status_code == 200
            for symbol in (
                "function initControllerCbtMonitor()",
                "function initProctorConsoleMonitor()",
                "function initCbtSubmittedMonitor()",
                "function setLiveBadgeStatus(",
                "isProctorInteracting()",
                "/api/controller/cbt/sessions/",
                "/api/proctor/sessions/",
                "/receipt",
                "admit_code=",
            ):
                assert symbol in js_resp.text
    finally:
        app.dependency_overrides.clear()
        eng.dispose()


def test_cbt_short_answer_alias_scoring_and_migration_twelve(tmp_path):
    """Verify Real CBT evaluates short_answer aliases accurately and Alembic #12 upgrades/downgrades cleanly."""
    db_file = tmp_path / "mig12.db"
    env = os.environ.copy()
    env["DATABASE_URL"] = f"sqlite:///{db_file.as_posix()}"

    subprocess.run([sys.executable, "-m", "alembic", "upgrade", "d8a4c2f9e107"], env=env, check=True)
    mig_eng = create_engine(env["DATABASE_URL"])
    with mig_eng.connect() as conn:
        rev_up = conn.execute(text("SELECT version_num FROM alembic_version")).scalar_one()
        cols = [row[1] for row in conn.execute(text("PRAGMA table_info(questions)")).fetchall()]
    assert rev_up == "d8a4c2f9e107"
    assert "accepted_answers_json" in cols

    subprocess.run([sys.executable, "-m", "alembic", "downgrade", "b7f2d1e4c903"], env=env, check=True)
    with mig_eng.connect() as conn:
        rev_down = conn.execute(text("SELECT version_num FROM alembic_version")).scalar_one()
        cols_down = [row[1] for row in conn.execute(text("PRAGMA table_info(questions)")).fetchall()]
    assert rev_down == "b7f2d1e4c903"
    assert "accepted_answers_json" not in cols_down
    mig_eng.dispose()

    # E2E Real CBT grading with alternate accepted answer
    eng, SessionLocal, override = _make_isolated_app(tmp_path, "cbt_aliases.db")
    app.dependency_overrides[get_db] = override
    try:
        with (
            TestClient(app) as sa_client,
            TestClient(app) as admin_client,
            TestClient(app) as cand_client,
        ):
            s_data, quiz_id, _q_ids, regs = _bootstrap_cbt_exam(SessionLocal, sa_client, admin_client)
            sid = s_data["session_id"]
            s_code = s_data["session_code"]
            admit_1 = regs[0]["admit_code"]

            # Candidate checkin -> update short_answer question #3 in existing paper?
            # Instead verify API rejects alias edits while CBT locked or add aliased question on fresh quiz:
            q_list = admin_client.get(f"/api/quizzes/{quiz_id}/questions").json()
            short_q = next(q for q in q_list if q["question_type"] == "short_answer")
            db = SessionLocal()
            try:
                from backend.db_models import Question as QuestionORM
                q_obj = db.get(QuestionORM, short_q["id"])
                q_obj.accepted_answers = ["443", "Port 443", "TCP 443"]
                db.commit()
            finally:
                db.close()

            assert cand_client.post(f"/api/cbt/sessions/{s_code}/checkin", json={"admit_code": admit_1}).status_code == 200
            start_data = cand_client.post(f"/api/cbt/sessions/{s_code}/start").json()
            assert "accepted_answers" not in start_data["questions"][0]

            assert cand_client.put(
                f"/api/cbt/sessions/{s_code}/response",
                json={"question_id": short_q["id"], "selected_answer": "  port   443 ", "palette_state": "answered"},
            ).status_code == 200
            assert cand_client.post(f"/api/cbt/sessions/{s_code}/submit").status_code == 200
            assert admin_client.post(f"/api/controller/cbt/sessions/{sid}/publish").status_code == 200

            result_resp = cand_client.get(f"/cbt/{s_code}/result", params={"admit_code": admit_1})
            assert result_resp.status_code == 200
            assert "Also accepted: Port 443, TCP 443" in result_resp.text
            assert "4 / 4" in result_resp.text
    finally:
        app.dependency_overrides.clear()
        eng.dispose()
