"""
Comprehensive test suite for Assessment Diagnostic Reports & Question Topics:
- Question.topic normalization, API CRUD, form authoring, and "General" fallback
- Student-level, Topic-level, and Question-Type-level diagnostic rubric (<50%, 50-74%, >=75%)
- Classroom / Learning and Real CBT analytics, negative-marking / unattempted handling
- Multi-tenant RBAC (403) & CBT plan entitlement (402) guards
- RFC-4180 CSV & PDF-1.4 diagnostic exports + STRICT_CSP_HEADER SSR checks
- Alembic Migration #13 (d8a4c2f9e107 -> f4a9c2e81b15) + PostgreSQL DDL parity
"""

from __future__ import annotations

import csv
from datetime import datetime, timedelta, timezone
import io
import os
import subprocess
import sys

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event, inspect, text
from sqlalchemy.orm import sessionmaker

from backend.database import get_db, init_db
from backend.db_models import Participant, Question, Quiz, Session as QuizSession, Submission
from backend.main import STRICT_CSP_HEADER, app
from backend.services.diagnostic_service import build_assessment_diagnostics
from backend.services.super_admin_service import ensure_super_admin


def _make_isolated_app(tmp_path, db_name: str = "diag_test.db"):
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
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    return engine, TestingSessionLocal, override_get_db


def test_question_topic_api_normalization_and_validation(auth_client):
    """Creating, reading, updating, clearing, and validating Question.topic works cleanly."""
    quiz_resp = auth_client.post("/api/quizzes", json={"title": "Topic CRUD Quiz", "description": "T"})
    assert quiz_resp.status_code == 201
    quiz_id = quiz_resp.json()["id"]

    q1 = auth_client.post(
        f"/api/quizzes/{quiz_id}/questions",
        json={
            "question_text": "What does RPN measure?",
            "question_type": "mcq",
            "topic": "   FMEA   Analysis  ",
            "options": ["Risk Priority", "Latency", "Memory", "CPU"],
            "correct_answer": "Risk Priority",
            "points": 2,
        },
    )
    assert q1.status_code == 201
    assert q1.json()["topic"] == "FMEA Analysis"
    q1_id = q1.json()["id"]

    # Untagged whitespace topic defaults cleanly to None in storage
    q2 = auth_client.post(
        f"/api/quizzes/{quiz_id}/questions",
        json={
            "question_text": "Poka-yoke prevents errors.",
            "question_type": "true_false",
            "topic": "   ",
            "correct_answer": "True",
            "points": 1,
        },
    )
    assert q2.status_code == 201
    assert q2.json()["topic"] is None

    # Update topic via PUT, then clear via empty string
    upd = auth_client.put(f"/api/questions/{q1_id}", json={"topic": "Quality Risk"})
    assert upd.status_code == 200
    assert upd.json()["topic"] == "Quality Risk"

    clr = auth_client.put(f"/api/questions/{q1_id}", json={"topic": ""})
    assert clr.status_code == 200
    assert clr.json()["topic"] is None

    # Over-length topic rejected cleanly
    too_long = auth_client.post(
        f"/api/quizzes/{quiz_id}/questions",
        json={
            "question_text": "Overlong topic check",
            "question_type": "true_false",
            "topic": "X" * 101,
            "correct_answer": "True",
        },
    )
    assert too_long.status_code == 422


def test_diagnostic_aggregation_rubric_pareto_and_empty_edge_cases():
    """Verify student rubric (<50%, 50-74%, >=75%), 'General' fallback, unstarted exclusion & empty safety."""
    questions = [
        {"id": 1, "question_type": "mcq", "topic": "FMEA", "points": 2},
        {"id": 2, "question_type": "mcq", "topic": "FMEA", "points": 2},
        {"id": 3, "question_type": "true_false", "topic": None, "points": 1},  # -> General
        {"id": 4, "question_type": "short_answer", "topic": "Root Cause", "points": 3},
    ]

    # Empty session check
    empty = build_assessment_diagnostics(
        session_id=10,
        session_code="EMPTY1",
        quiz_id=1,
        quiz_title="Empty Quiz",
        quiz_mode="class_test",
        questions=questions,
        subjects=[],
        submissions=[],
    )
    assert empty["summary"]["evaluated_students"] == 0
    assert empty["summary"]["weakest_topic"] is None
    assert empty["summary"]["weakest_question_type"] is None
    assert len(empty["topic_diagnostics"]) == 3

    class _Sub:
        def __init__(self, pid, qid, is_correct, pts):
            self.participant_id = pid
            self.question_id = qid
            self.is_correct = is_correct
            self.points_awarded = pts

    subjects = [
        {"participant_id": 1, "display_name": "Asha", "identifier": "S1", "attempt_status": "submitted", "has_attempted": True},
        {"participant_id": 2, "display_name": "Bala", "identifier": "S2", "attempt_status": "submitted", "has_attempted": True},
        {"participant_id": 3, "display_name": "Charu", "identifier": "S3", "attempt_status": "joined", "has_attempted": False},
    ]
    # Asha: 1/4 = 25% (Struggling overall); right on Q3(TF/General), wrong on Q1,Q2(FMEA) & Q4(Short/Root Cause)
    # Bala: 3/4 = 75% (Proficient overall); right on Q1,Q2,Q3, skipped/unattempted on Q4 -> weak ONLY in Short Answer & Root Cause
    # Charu: joined lobby only, has_attempted=False -> excluded from evaluated denominators
    submissions = [
        _Sub(1, 1, 0, 0),
        _Sub(1, 2, 0, 0),
        _Sub(1, 3, 1, 1),
        _Sub(1, 4, 0, 0),
        _Sub(2, 1, 1, 2),
        _Sub(2, 2, 1, 2),
        _Sub(2, 3, 1, 1),
        _Sub(2, 4, None, 0),  # skipped/unattempted counts as non-mastered in diagnostics
    ]

    report = build_assessment_diagnostics(
        session_id=11,
        session_code="DIAG11",
        quiz_id=1,
        quiz_title="TQM Diagnostic Baseline",
        quiz_mode="learning",
        questions=questions,
        subjects=subjects,
        submissions=submissions,
    )

    s = report["summary"]
    assert s["total_roster"] == 3
    assert s["evaluated_students"] == 2
    assert s["not_attempted_students"] == 1
    assert s["struggling_overall_count"] == 1  # Asha (25%)
    assert s["proficient_count"] == 1          # Bala (75%)
    assert s["students_with_troubles_count"] == 2  # Both Asha & Bala (<50% in Root Cause / Short Answer)
    assert s["average_accuracy_pct"] == 50.0

    # Pareto worst-first Question Type: Short Answer (0% avg, 2/2 struggled) must lead
    qtypes = {r["question_type"]: r for r in report["question_type_diagnostics"]}
    assert report["question_type_diagnostics"][0]["question_type"] == "short_answer"
    assert qtypes["short_answer"]["struggling_students_count"] == 2
    assert qtypes["short_answer"]["struggling_students_pct"] == 100.0
    assert qtypes["short_answer"]["average_accuracy_pct"] == 0.0
    assert set(qtypes["short_answer"]["struggling_student_names"]) == {"Asha", "Bala"}
    assert qtypes["mcq"]["struggling_students_count"] == 1  # only Asha (0/2)
    assert qtypes["true_false"]["struggling_students_count"] == 0

    # Pareto worst-first Topic: Root Cause (0% avg, 2/2 struggled), General (100%) has untagged Q3
    topics = {r["topic"]: r for r in report["topic_diagnostics"]}
    assert report["topic_diagnostics"][0]["topic"] == "Root Cause"
    assert topics["Root Cause"]["struggling_students_count"] == 2
    assert topics["General"]["question_count"] == 1
    assert topics["General"]["average_accuracy_pct"] == 100.0

    # Student sort order: Asha (25%, Struggling), Bala (75%, Proficient with trouble area), Charu (Not Attempted)
    students = report["student_diagnostics"]
    assert [st["display_name"] for st in students] == ["Asha", "Bala", "Charu"]
    assert students[0]["band"] == "Struggling"
    assert students[1]["band"] == "Proficient"
    assert students[1]["needs_attention"] is True
    assert [t["topic"] for t in students[1]["weak_topics"]] == ["Root Cause"]
    assert [t["question_type"] for t in students[1]["weak_question_types"]] == ["short_answer"]
    assert students[2]["band"] == "Not Attempted"


def test_classroom_diagnostics_api_ssr_exports_and_tenant_isolation(tmp_path):
    """Classroom/Learning diagnostics return accurate JSON/CSV/PDF/SSR and enforce tenant isolation."""
    engine, SessionLocal, override = _make_isolated_app(tmp_path, "cls_diag.db")
    app.dependency_overrides[get_db] = override
    try:
        with (
            TestClient(app) as org_a,
            TestClient(app) as org_b,
            TestClient(app) as student_client,
        ):
            assert org_a.post(
                "/api/auth/register",
                json={"name": "Instructor A", "email": "inst_a@school.edu", "password": "password123"},
            ).status_code == 201
            assert org_a.post(
                "/api/auth/login",
                json={"email": "inst_a@school.edu", "password": "password123"},
            ).status_code == 200

            # Org B user
            assert org_b.post(
                "/api/auth/register",
                json={"name": "Instructor B", "email": "inst_b@other.edu", "password": "password123"},
            ).status_code == 201
            assert org_b.post(
                "/api/auth/login",
                json={"email": "inst_b@other.edu", "password": "password123"},
            ).status_code == 200

            # Author quiz via web form with Topic tag too
            qz = org_a.post(
                "/api/quizzes",
                json={"title": "SQC Topic Quiz", "description": "Diag", "mode": "learning"},
            )
            assert qz.status_code == 201
            quiz_id = qz.json()["id"]

            form_q = org_a.post(
                f"/quizzes/{quiz_id}/questions",
                data={
                    "question_text": "What does PDCA stand for?",
                    "question_type": "short_answer",
                    "topic": "PDCA Cycle",
                    "points": "2",
                    "short_answer_text": "PDCA",
                    "short_answer_aliases": '["PDCA", "Deming Cycle"]',
                },
                follow_redirects=False,
            )
            assert form_q.status_code == 303

            api_q = org_a.post(
                f"/api/quizzes/{quiz_id}/questions",
                json={
                    "question_text": "FMEA stands for Failure Mode and Effects Analysis.",
                    "question_type": "true_false",
                    "topic": "FMEA",
                    "correct_answer": "True",
                    "points": 2,
                },
            )
            assert api_q.status_code == 201

            # List created questions to get exact IDs
            qs = org_a.get(f"/api/quizzes/{quiz_id}/questions").json()
            q_sa_id = next(q["id"] for q in qs if q["question_type"] == "short_answer")
            q_tf_id = next(q["id"] for q in qs if q["question_type"] == "true_false")

            # Launch live session
            sess = org_a.post("/api/sessions", json={"quiz_id": quiz_id}).json()
            sess_id = sess["id"]
            sess_code = sess["session_code"]

            # Student 1 joins and gets Q_tf right, Q_sa wrong -> 50% Developing overall, but 0% on PDCA Cycle & Short Answer
            j1 = student_client.post(
                f"/api/sessions/{sess_code}/join",
                json={"student_name": "Rohan Verma", "student_identifier": "ROLL-01"},
            )
            assert j1.status_code == 201
            p1_id = j1.json()["id"]
            assert student_client.post(
                f"/api/sessions/{sess_code}/submit",
                json={
                    "participant_id": p1_id,
                    "answers": [
                        {"question_id": q_sa_id, "answer_text": "Wrong Answer"},
                        {"question_id": q_tf_id, "answer_text": "True"},
                    ],
                },
            ).status_code == 200

            # Student 2 joins and misses both -> 0% Struggling
            j2 = student_client.post(
                f"/api/sessions/{sess_code}/join",
                json={"student_name": "Meera Joshi", "student_identifier": "ROLL-02"},
            )
            assert j2.status_code == 201
            p2_id = j2.json()["id"]
            assert student_client.post(
                f"/api/sessions/{sess_code}/submit",
                json={
                    "participant_id": p2_id,
                    "answers": [
                        {"question_id": q_sa_id, "answer_text": "Nope"},
                        {"question_id": q_tf_id, "answer_text": "False"},
                    ],
                },
            ).status_code == 200

            # JSON API check
            diag = org_a.get(f"/api/sessions/{sess_id}/diagnostics")
            assert diag.status_code == 200
            d = diag.json()
            assert d["summary"]["evaluated_students"] == 2
            assert d["summary"]["struggling_overall_count"] == 1
            assert d["summary"]["students_with_troubles_count"] == 2
            assert d["question_type_diagnostics"][0]["question_type"] == "short_answer"
            assert d["question_type_diagnostics"][0]["struggling_students_count"] == 2
            assert d["topic_diagnostics"][0]["topic"] == "PDCA Cycle"

            # CSV export check
            csv_resp = org_a.get(f"/api/sessions/{sess_id}/diagnostics?fmt=csv")
            assert csv_resp.status_code == 200
            assert "text/csv" in csv_resp.headers["content-type"]
            rows = list(csv.reader(io.StringIO(csv_resp.text)))
            flat_text = "\n".join(",".join(r) for r in rows)
            assert "[QUESTION_TYPE_DIAGNOSTICS]" in flat_text
            assert "[TOPIC_DIAGNOSTICS]" in flat_text
            assert "[STUDENT_TROUBLE_MATRIX]" in flat_text
            assert "PDCA Cycle" in flat_text
            assert "Rohan Verma" in flat_text

            # PDF export check (verify clean multi-line formatting without mid-student page cuts)
            pdf_resp = org_a.get(f"/api/sessions/{sess_id}/diagnostics?fmt=pdf")
            assert pdf_resp.status_code == 200
            assert "application/pdf" in pdf_resp.headers["content-type"]
            assert pdf_resp.content.startswith(b"%PDF-1.4")
            assert b"%%EOF" in pdf_resp.content
            assert b"Assessment Diagnostic Report -" in pdf_resp.content
            assert b"1. QUESTION-TYPE STRUGGLE BREAKDOWN" in pdf_resp.content
            assert b"2. TOPIC / CONCEPT STRUGGLE BREAKDOWN" in pdf_resp.content
            assert b"3. STUDENT DIAGNOSTIC BREAKDOWN" in pdf_resp.content

            # Bad format returns 400
            assert org_a.get(f"/api/sessions/{sess_id}/diagnostics?fmt=xml").status_code == 400

            # SSR Results & Diagnostics Pages + strict CSP
            res_page = org_a.get(f"/sessions/{sess_id}/results")
            assert res_page.status_code == 200
            assert res_page.headers["Content-Security-Policy"] == STRICT_CSP_HEADER
            assert "Assessment Diagnostic Snapshot" in res_page.text
            assert f"/sessions/{sess_id}/diagnostics" in res_page.text

            diag_page = org_a.get(f"/sessions/{sess_id}/diagnostics")
            assert diag_page.status_code == 200
            assert diag_page.headers["Content-Security-Policy"] == STRICT_CSP_HEADER
            assert "Student Trouble Matrix" in diag_page.text
            assert "PDCA Cycle" in diag_page.text
            assert "Meera Joshi" in diag_page.text

            ssr_export = org_a.get(f"/sessions/{sess_id}/diagnostics/export?fmt=pdf")
            assert ssr_export.status_code == 200
            assert ssr_export.content.startswith(b"%PDF-1.4")

            # Cross-tenant isolation: Org B cannot read Org A's session diagnostics
            assert org_b.get(f"/api/sessions/{sess_id}/diagnostics").status_code == 403
            assert org_b.get(f"/sessions/{sess_id}/diagnostics").status_code == 403
    finally:
        app.dependency_overrides.clear()
        engine.dispose()


def test_cbt_diagnostics_unattempted_negative_marking_rbac_and_exports(tmp_path):
    """Real CBT diagnostics count skipped CBT answers as weak without altering negative marks & enforce 402/403."""
    engine, SessionLocal, override = _make_isolated_app(tmp_path, "cbt_diag.db")
    app.dependency_overrides[get_db] = override
    try:
        db = SessionLocal()
        try:
            ensure_super_admin(db, email="sa@quizzup.io", name="Root SA", password="supersecret123")
        finally:
            db.close()

        with (
            TestClient(app) as sa_client,
            TestClient(app) as controller_client,
            TestClient(app) as instructor_client,
            TestClient(app) as org_b_client,
            TestClient(app) as cand1_client,
            TestClient(app) as cand2_client,
        ):
            assert sa_client.post(
                "/api/auth/login",
                json={"email": "sa@quizzup.io", "password": "supersecret123"},
            ).status_code == 200

            # Provision Org A on institutional_pro
            reg_a = controller_client.post(
                "/api/institutions/register",
                json={
                    "institution_name": "Beta Engineering College",
                    "inst_type": "university",
                    "official_domain": "beta.edu",
                    "admin_name": "Controller A",
                    "admin_email": "ctrl@beta.edu",
                    "password": "password123",
                },
            )
            assert reg_a.status_code == 201
            inst_a_id = reg_a.json()["institution"]["id"]

            # Invite an instructor into Org A (role=instructor -> blocked 403 from CBT Controller APIs)
            tok = controller_client.post(
                "/api/institutions/current/invites",
                json={"email": "inst@beta.edu", "intended_role": "instructor"},
            ).json()["token"]
            assert instructor_client.post(
                "/api/institutions/invites/accept",
                json={"token": tok, "name": "Inst Alpha", "password": "password123"},
            ).status_code == 200

            # KYB verify + Institutional Pro plan for Org A
            assert sa_client.post(
                f"/api/super-admin/institutions/{inst_a_id}/verify",
                json={"verification_status": "verified"},
            ).status_code == 200
            assert sa_client.post(
                f"/api/super-admin/institutions/{inst_a_id}/allocate-plan",
                json={"plan_code": "institutional_pro", "status": "active", "duration_days": 30},
            ).status_code == 200

            # Provision Org B without CBT entitlement (stays on solo/free -> 402 Payment Required)
            assert org_b_client.post(
                "/api/auth/register",
                json={"name": "Solo NoCBT", "email": "solo@nocbt.edu", "password": "password123"},
            ).status_code == 201

            # Create CBT Quiz with 3 items across topics and negative marking -0.25x
            qz = controller_client.post(
                "/api/quizzes",
                json={"title": "CBT Diagnostic Final", "description": "Real CBT", "mode": "cbt"},
            ).json()
            quiz_id = qz["id"]
            q1 = controller_client.post(
                f"/api/quizzes/{quiz_id}/questions",
                json={
                    "question_text": "FMEA RPN formula?",
                    "question_type": "mcq",
                    "topic": "FMEA",
                    "options": ["S*O*D", "S+O+D"],
                    "correct_answer": "S*O*D",
                    "points": 4,
                },
            ).json()["id"]
            q2 = controller_client.post(
                f"/api/quizzes/{quiz_id}/questions",
                json={
                    "question_text": "HOQ uses WHATs and HOWs.",
                    "question_type": "true_false",
                    "topic": "House of Quality",
                    "correct_answer": "True",
                    "points": 4,
                },
            ).json()["id"]
            q3 = controller_client.post(
                f"/api/quizzes/{quiz_id}/questions",
                json={
                    "question_text": "Name the 6M diagram.",
                    "question_type": "short_answer",
                    "topic": "Ishikawa",
                    "correct_answer": "Ishikawa",
                    "accepted_answers": ["Ishikawa", "Fishbone"],
                    "points": 4,
                },
            ).json()["id"]

            now_dt = datetime.now(timezone.utc)
            sched = controller_client.post(
                "/api/controller/cbt/schedule",
                json={
                    "quiz_id": quiz_id,
                    "scheduled_start_utc": (now_dt - timedelta(minutes=2)).isoformat(),
                    "scheduled_end_utc": (now_dt + timedelta(hours=2)).isoformat(),
                    "duration_minutes": 45,
                    "late_join_cutoff_minutes": 45,
                    "negative_marking_ratio": 0.25,
                    "open_registration_enabled": False,
                },
            )
            assert sched.status_code == 201
            cbt_sess_id = sched.json()["session_id"]
            cbt_code = sched.json()["session_code"]

            # Import 3 candidates (1 will stay enrolled / not started)
            csv_roster = (
                "roll_number,name,email\n"
                "BT-01,Kabir Singh,kabir@beta.edu\n"
                "BT-02,Neha Rao,neha@beta.edu\n"
                "BT-03,Absent Student,absent@beta.edu\n"
            )
            imp = controller_client.post(
                f"/api/controller/cbt/sessions/{cbt_sess_id}/roster/import",
                json={"csv_content": csv_roster, "dry_run": False},
            )
            assert imp.status_code == 200
            admits = {r["roll_number"]: r["admit_code"] for r in imp.json()["registrations"]}

            # Candidate 1: Q1 right (+4), Q2 wrong (-1 neg), Q3 unattempted/skipped -> net score = 3.0/12, accuracy 1/3 = 33.3% (Struggling)
            assert cand1_client.post(
                f"/api/cbt/sessions/{cbt_code}/checkin",
                json={"admit_code": admits["BT-01"]},
            ).status_code == 200
            assert cand1_client.post(f"/api/cbt/sessions/{cbt_code}/start", json={}).status_code == 200
            assert cand1_client.put(
                f"/api/cbt/sessions/{cbt_code}/response",
                json={"question_id": q1, "selected_answer": "S*O*D", "palette_state": "answered", "time_spent_sec": 5},
            ).status_code == 200
            assert cand1_client.put(
                f"/api/cbt/sessions/{cbt_code}/response",
                json={"question_id": q2, "selected_answer": "False", "palette_state": "answered", "time_spent_sec": 5},
            ).status_code == 200
            # Leave q3 unattempted (`not_answered`)
            assert cand1_client.put(
                f"/api/cbt/sessions/{cbt_code}/response",
                json={"question_id": q3, "selected_answer": None, "palette_state": "not_answered", "time_spent_sec": 2},
            ).status_code == 200
            assert cand1_client.post(f"/api/cbt/sessions/{cbt_code}/submit", json={}).status_code == 200

            # Candidate 2: All 3 right via accepted alias "Fishbone" -> 12/12 (Proficient)
            assert cand2_client.post(
                f"/api/cbt/sessions/{cbt_code}/checkin",
                json={"admit_code": admits["BT-02"]},
            ).status_code == 200
            assert cand2_client.post(f"/api/cbt/sessions/{cbt_code}/start", json={}).status_code == 200
            for qid, ans in ((q1, "S*O*D"), (q2, "True"), (q3, "Fishbone")):
                assert cand2_client.put(
                    f"/api/cbt/sessions/{cbt_code}/response",
                    json={"question_id": qid, "selected_answer": ans, "palette_state": "answered", "time_spent_sec": 4},
                ).status_code == 200
            assert cand2_client.post(f"/api/cbt/sessions/{cbt_code}/submit", json={}).status_code == 200

            # Check Controller CBT Diagnostics API
            diag_resp = controller_client.get(f"/api/controller/cbt/sessions/{cbt_sess_id}/diagnostics")
            assert diag_resp.status_code == 200
            d = diag_resp.json()
            assert d["quiz_mode"] == "cbt"
            assert d["summary"]["total_roster"] == 3
            assert d["summary"]["evaluated_students"] == 2
            assert d["summary"]["not_attempted_students"] == 1
            assert d["summary"]["struggling_overall_count"] == 1

            # Verify Kabir preserves negative-marked score=3 while unattempted Q3 counts in Ishikawa / Short Answer struggle
            kabir = next(st for st in d["student_diagnostics"] if st["identifier"] == "BT-01")
            assert kabir["score"] == 3
            assert kabir["unattempted_count"] == 1
            assert kabir["accuracy_pct"] == 33.3
            assert kabir["band"] == "Struggling"
            assert {w["question_type"] for w in kabir["weak_question_types"]} == {"true_false", "short_answer"}
            assert {w["topic"] for w in kabir["weak_topics"]} == {"House of Quality", "Ishikawa"}

            # Absent BT-03 must stay Not Attempted and not skew evaluated counts
            absent = next(st for st in d["student_diagnostics"] if st["identifier"] == "BT-03")
            assert absent["band"] == "Not Attempted"
            assert absent["has_attempted"] is False

            # CSV & PDF exports
            cbt_csv = controller_client.get(f"/api/controller/cbt/sessions/{cbt_sess_id}/diagnostics?fmt=csv")
            assert cbt_csv.status_code == 200
            assert "Kabir Singh" in cbt_csv.text
            assert "Ishikawa" in cbt_csv.text

            cbt_pdf = controller_client.get(f"/api/controller/cbt/sessions/{cbt_sess_id}/diagnostics?fmt=pdf")
            assert cbt_pdf.status_code == 200
            assert cbt_pdf.content.startswith(b"%PDF-1.4")

            # SSR Controller Pages
            ctrl_detail = controller_client.get(f"/controller/sessions/{cbt_sess_id}")
            assert ctrl_detail.status_code == 200
            assert ctrl_detail.headers["Content-Security-Policy"] == STRICT_CSP_HEADER
            assert f"/controller/sessions/{cbt_sess_id}/diagnostics" in ctrl_detail.text

            ctrl_diag = controller_client.get(f"/controller/sessions/{cbt_sess_id}/diagnostics")
            assert ctrl_diag.status_code == 200
            assert ctrl_diag.headers["Content-Security-Policy"] == STRICT_CSP_HEADER
            assert "Kabir Singh" in ctrl_diag.text
            assert "House of Quality" in ctrl_diag.text

            # RBAC & Plan Entitlement Guards
            assert instructor_client.get(f"/api/controller/cbt/sessions/{cbt_sess_id}/diagnostics").status_code == 403
            assert org_b_client.get(f"/api/controller/cbt/sessions/{cbt_sess_id}/diagnostics").status_code == 402
    finally:
        app.dependency_overrides.clear()
        engine.dispose()


def test_alembic_migration_thirteen_topic_and_pg_parity(tmp_path):
    """Verify Migration #13 (d8a4c2f9e107 -> f4a9c2e81b15 -> downgrade) & PostgreSQL --sql parity."""
    pg_env = os.environ.copy()
    pg_env["DATABASE_URL"] = "postgresql://postgres:postgres@localhost:5432/quizzup_ci"
    pg_step = subprocess.run(
        [sys.executable, "-m", "alembic", "upgrade", "d8a4c2f9e107:f4a9c2e81b15", "--sql"],
        env=pg_env,
        capture_output=True,
        text=True,
        check=True,
    )
    assert "ALTER TABLE questions ADD COLUMN topic VARCHAR(100);" in pg_step.stdout
    assert "NOCASE" not in pg_step.stdout.upper()

    mig_db = tmp_path / "mig13_topic.db"
    env = os.environ.copy()
    env["DATABASE_URL"] = f"sqlite:///{mig_db.as_posix()}"

    subprocess.run(
        [sys.executable, "-m", "alembic", "upgrade", "d8a4c2f9e107"],
        env=env,
        capture_output=True,
        text=True,
        check=True,
    )
    subprocess.run(
        [sys.executable, "-m", "alembic", "upgrade", "f4a9c2e81b15"],
        env=env,
        capture_output=True,
        text=True,
        check=True,
    )

    eng = create_engine(env["DATABASE_URL"])
    try:
        cols_after_up = {c["name"] for c in inspect(eng).get_columns("questions")}
        assert "topic" in cols_after_up
        with eng.connect() as conn:
            rev = conn.execute(text("SELECT version_num FROM alembic_version")).scalar_one()
        assert rev == "f4a9c2e81b15"

        subprocess.run(
            [sys.executable, "-m", "alembic", "downgrade", "d8a4c2f9e107"],
            env=env,
            capture_output=True,
            text=True,
            check=True,
        )
        cols_after_down = {c["name"] for c in inspect(eng).get_columns("questions")}
        assert "topic" not in cols_after_down
    finally:
        eng.dispose()
