"""
Integration & RBAC verification suite for Phase 2:
- Institution Onboarding & Q06 Canonical Name / Domain Deduplication
- Solo Educator 1-seat Workspaces (Zero False-Positive Name Collisions)
- Cross-Tenant Quiz, Question, and Session Isolation + Scoped Quiz Titles
- Tokenized Invite Rotation (Q06), Join Codes, Multi-Org Switching, and RBAC Enforcement
- Alembic Migration #6 Upgrade/Backfill/Downgrade Parity
"""

from __future__ import annotations

import os
import subprocess
import sys

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event, text
from sqlalchemy.orm import sessionmaker

from backend.database import get_db, init_db
from backend.db_models import InstitutionInvite, User
from backend.main import app


def _make_client(tmp_path, db_name: str = "p2_test.db"):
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


def test_register_institution_atomic_and_q06_canonical_dedupe(client):
    """Phase 2: Register Institution + Admin atomically; block canonical name, domain, and consumer domains."""
    r1 = client.post(
        "/api/institutions/register",
        json={
            "institution_name": "ABC Engineering College",
            "inst_type": "university",
            "official_domain": "https://www.abc.edu/",
            "admin_name": "Dean Morgan",
            "admin_email": "dean@abc.edu",
            "password": "password123",
        },
    )
    assert r1.status_code == 201
    data = r1.json()
    assert data["institution"]["name"] == "ABC Engineering College"
    assert data["institution"]["official_domain"] == "abc.edu"
    assert data["institution"]["verification_status"] == "pending"
    assert len(data["institution"]["join_code"]) == 8
    assert data["user"]["active_institution_id"] == data["institution"]["id"]
    assert data["user"]["active_role"] == "institution_admin"
    assert "quiz_session" in r1.cookies

    # Near-duplicate org name (case, punctuation, extra whitespace) -> HTTP 409
    r_dup_name = client.post(
        "/api/institutions/register",
        json={
            "institution_name": "   abc   engineering    college. ",
            "inst_type": "university",
            "official_domain": "other-abc.edu",
            "admin_name": "Other Prof",
            "admin_email": "other@other-abc.edu",
            "password": "password123",
        },
    )
    assert r_dup_name.status_code == 409
    assert "already registered" in r_dup_name.json()["detail"]

    # Duplicate official domain -> HTTP 409
    r_dup_domain = client.post(
        "/api/institutions/register",
        json={
            "institution_name": "ABC South Campus",
            "inst_type": "university",
            "official_domain": "abc.edu",
            "admin_name": "Dean South",
            "admin_email": "south@abc.edu",
            "password": "password123",
        },
    )
    assert r_dup_domain.status_code == 409

    # Public consumer domain rejected cleanly -> HTTP 422
    r_consumer = client.post(
        "/api/institutions/register",
        json={
            "institution_name": "Gmail Academy",
            "inst_type": "coaching",
            "official_domain": "gmail.com",
            "admin_name": "Tutor",
            "admin_email": "tutor@gmail.com",
            "password": "password123",
        },
    )
    assert r_consumer.status_code == 422


def test_scoped_quiz_titles_across_institutions_and_isolation(tmp_path):
    """
    Two institutions can share identical quiz titles ('Midterm Exam'),
    while cross-tenant reads, edits, deletes, questions, and sessions return 403/401.
    """
    engine, _SessionLocal, override = _make_client(tmp_path, "isolation.db")
    app.dependency_overrides[get_db] = override
    try:
        with TestClient(app) as client_a, TestClient(app) as client_b, TestClient(app) as anon:
            # 1. Org A registers & creates "Midterm Exam" + question + live session
            reg_a = client_a.post(
                "/api/institutions/register",
                json={
                    "institution_name": "Alpha Institute",
                    "inst_type": "university",
                    "admin_name": "Admin Alpha",
                    "admin_email": "admin@alpha.edu",
                    "password": "password123",
                },
            )
            assert reg_a.status_code == 201
            org_a_id = reg_a.json()["institution"]["id"]

            qa1 = client_a.post("/api/quizzes", json={"title": "Midterm Exam", "mode": "class_test"})
            assert qa1.status_code == 201
            assert qa1.json()["institution_id"] == org_a_id
            quiz_a_id = qa1.json()["id"]

            # Duplicate within Org A is STILL blocked (HTTP 409)
            qa_dup = client_a.post("/api/quizzes", json={"title": "  midterm   EXAM "})
            assert qa_dup.status_code == 409

            q_add = client_a.post(
                f"/api/quizzes/{quiz_a_id}/questions",
                json={
                    "question_text": "Alpha Q1",
                    "question_type": "true_false",
                    "options": ["True", "False"],
                    "correct_answer": "True",
                    "points": 2,
                },
            )
            assert q_add.status_code == 201
            question_a_id = q_add.json()["id"]

            sess_a = client_a.post("/api/sessions", json={"quiz_id": quiz_a_id})
            assert sess_a.status_code == 201
            session_a_id = sess_a.json()["id"]

            # 2. Org B registers & creates SAME title "Midterm Exam" -> succeeds cleanly!
            reg_b = client_b.post(
                "/api/institutions/register",
                json={
                    "institution_name": "Beta Institute",
                    "inst_type": "university",
                    "admin_name": "Admin Beta",
                    "admin_email": "admin@beta.edu",
                    "password": "password123",
                },
            )
            assert reg_b.status_code == 201
            org_b_id = reg_b.json()["institution"]["id"]

            qb1 = client_b.post("/api/quizzes", json={"title": "Midterm Exam", "mode": "learning"})
            assert qb1.status_code == 201
            assert qb1.json()["institution_id"] == org_b_id

            # 3. Cross-tenant hard isolation (Org B -> Org A resources = 403 Forbidden)
            assert client_b.get(f"/api/quizzes/{quiz_a_id}").status_code == 403
            assert client_b.put(f"/api/quizzes/{quiz_a_id}", json={"title": "Hijacked"}).status_code == 403
            assert client_b.delete(f"/api/quizzes/{quiz_a_id}").status_code == 403
            assert client_b.get(f"/api/quizzes/{quiz_a_id}/questions").status_code == 403
            assert client_b.get(f"/api/questions/{question_a_id}").status_code == 403
            assert client_b.delete(f"/api/questions/{question_a_id}").status_code == 403
            assert client_b.post("/api/sessions", json={"quiz_id": quiz_a_id}).status_code == 403
            assert client_b.get(f"/api/sessions/{session_a_id}/results").status_code == 403
            assert client_b.post(f"/api/sessions/{session_a_id}/end").status_code == 403

            # SSR routes also enforce cross-tenant 403
            assert client_b.get(f"/quizzes/{quiz_a_id}/questions").status_code == 403
            assert client_b.get(f"/sessions/{session_a_id}/results").status_code == 403
            assert client_b.post(f"/sessions/{session_a_id}/end").status_code == 403

            # Anonymous API calls do not see institutional quizzes
            assert anon.get("/api/quizzes").json() == []
            assert anon.get(f"/api/quizzes/{quiz_a_id}").status_code == 401
    finally:
        app.dependency_overrides.clear()
        engine.dispose()


def test_invite_token_rotation_and_multi_org_single_user_switch(tmp_path):
    """
    Q06 Invite Rotation: Re-inviting rotates token without creating duplicate invite rows.
    Multi-Org Single Identity: Same email accepts invites from Org A & Org B with 1 User row and switches workspaces.
    """
    engine, SessionLocal, override = _make_client(tmp_path, "multi_org.db")
    app.dependency_overrides[get_db] = override
    try:
        with TestClient(app) as admin_a, TestClient(app) as admin_b, TestClient(app) as faculty:
            org_a = admin_a.post(
                "/api/institutions/register",
                json={
                    "institution_name": "North Academy",
                    "inst_type": "coaching",
                    "admin_name": "Admin North",
                    "admin_email": "north@academy.org",
                    "password": "password123",
                },
            ).json()["institution"]

            org_b = admin_b.post(
                "/api/institutions/register",
                json={
                    "institution_name": "South Academy",
                    "inst_type": "coaching",
                    "admin_name": "Admin South",
                    "admin_email": "south@academy.org",
                    "password": "password123",
                },
            ).json()["institution"]

            # Invite & Re-invite same email in Org A (Q06 token rotation)
            inv1 = admin_a.post(
                "/api/institutions/current/invites",
                json={"email": "dual.faculty@example.com", "intended_role": "proctor"},
            )
            assert inv1.status_code == 201
            tok1 = inv1.json()["token"]

            inv2 = admin_a.post(
                "/api/institutions/current/invites",
                json={"email": "dual.faculty@example.com", "intended_role": "instructor"},
            )
            assert inv2.status_code == 201
            tok2 = inv2.json()["token"]
            assert tok2 != tok1

            # Verify strictly 1 invite row in DB and old token rejected
            db = SessionLocal()
            try:
                invites_count = db.query(InstitutionInvite).filter(
                    InstitutionInvite.institution_id == org_a["id"],
                    InstitutionInvite.email == "dual.faculty@example.com",
                ).count()
                assert invites_count == 1
            finally:
                db.close()

            assert faculty.get(f"/api/institutions/invites/preview?token={tok1}").status_code == 404
            prev2 = faculty.get(f"/api/institutions/invites/preview?token={tok2}")
            assert prev2.status_code == 200
            assert prev2.json()["intended_role"] == "instructor"

            # Faculty accepts Org A invite -> new User created
            acc1 = faculty.post(
                "/api/institutions/invites/accept",
                json={"token": tok2, "name": "Prof. Dual", "password": "mypassword123"},
            )
            assert acc1.status_code == 200
            assert acc1.json()["user"]["active_institution_id"] == org_a["id"]
            assert acc1.json()["user"]["active_role"] == "instructor"

            # Org B invites same human as exam_controller
            inv_b = admin_b.post(
                "/api/institutions/current/invites",
                json={"email": "dual.faculty@example.com", "intended_role": "exam_controller"},
            )
            assert inv_b.status_code == 201
            tok_b = inv_b.json()["token"]

            # Signed-in faculty accepts Org B invite -> 0 duplicate User records created
            acc2 = faculty.post("/api/institutions/invites/accept", json={"token": tok_b})
            assert acc2.status_code == 200
            assert acc2.json()["user"]["active_institution_id"] == org_b["id"]
            assert acc2.json()["user"]["active_role"] == "exam_controller"
            assert len(acc2.json()["user"]["memberships"]) == 2

            db = SessionLocal()
            try:
                user_rows = db.query(User).filter(User.email == "dual.faculty@example.com").count()
                assert user_rows == 1
            finally:
                db.close()

            # Switch workspace back to Org A cleanly; creating org C fails 403
            sw_a = faculty.post("/api/auth/switch-workspace", json={"institution_id": org_a["id"]})
            assert sw_a.status_code == 200
            assert sw_a.json()["active_institution_id"] == org_a["id"]
            assert sw_a.json()["active_role"] == "instructor"

            sw_bad = faculty.post("/api/auth/switch-workspace", json={"institution_id": 999999})
            assert sw_bad.status_code == 403
    finally:
        app.dependency_overrides.clear()
        engine.dispose()


def test_join_by_code_approval_queue_rotation_and_rbac(tmp_path):
    """Verify Join Code workflow -> pending lock -> rotate old code -> Admin approve as Proctor -> RBAC blocks authoring."""
    engine, _SessionLocal, override = _make_client(tmp_path, "rbac.db")
    app.dependency_overrides[get_db] = override
    try:
        with TestClient(app) as admin, TestClient(app) as staff:
            reg = admin.post(
                "/api/institutions/register",
                json={
                    "institution_name": "Gamma University",
                    "inst_type": "university",
                    "admin_name": "Admin Gamma",
                    "admin_email": "admin@gamma.edu",
                    "password": "password123",
                },
            ).json()
            old_code = reg["institution"]["join_code"]

            # Rotate code; old code invalidated
            rot = admin.post("/api/institutions/current/join-code/rotate")
            assert rot.status_code == 200
            new_code = rot.json()["join_code"]
            assert new_code != old_code

            stale_join = staff.post(
                "/api/institutions/join-by-code",
                json={
                    "join_code": old_code,
                    "name": "Staff Stale",
                    "email": "staff@gamma.edu",
                    "password": "password123",
                },
            )
            assert stale_join.status_code == 404

            # Valid join -> pending status
            join_ok = staff.post(
                "/api/institutions/join-by-code",
                json={
                    "join_code": new_code,
                    "name": "Proctor Pete",
                    "email": "pete@gamma.edu",
                    "password": "password123",
                },
            )
            assert join_ok.status_code == 201
            mem_id = join_ok.json()["membership"]["id"]
            assert join_ok.json()["membership"]["status"] == "pending"

            # Pending member sees pending banner on dashboard, blocked 403 from quiz/admin routes
            dash_pending = staff.get("/dashboard")
            assert dash_pending.status_code == 200
            assert "Membership Awaiting Approval" in dash_pending.text
            assert staff.post("/api/quizzes", json={"title": "Unauthorized Pending"}).status_code == 403
            assert staff.get("/api/institutions/current/members").status_code == 403

            # Admin approves Pete as 'proctor'
            rev = admin.put(
                f"/api/institutions/current/members/{mem_id}",
                json={"role": "proctor", "status": "active"},
            )
            assert rev.status_code == 200
            assert rev.json()["role"] == "proctor"

            # Active Proctor still cannot author quizzes or access Admin Members panel
            assert staff.post("/api/quizzes", json={"title": "Proctor Quiz Attempt"}).status_code == 403
            assert staff.get("/institution/members").status_code == 403

            # Last active Institution Admin cannot demote self (409)
            members = admin.get("/api/institutions/current/members").json()["members"]
            admin_mem = next(m for m in members if m["role"] == "institution_admin")
            demote_self = admin.put(
                f"/api/institutions/current/members/{admin_mem['id']}",
                json={"role": "instructor", "status": "active"},
            )
            assert demote_self.status_code == 409
    finally:
        app.dependency_overrides.clear()
        engine.dispose()


def test_solo_educators_with_identical_names_and_web_onboarding_pages(client):
    """Two freelance tutors with the same full name can register Solo workspaces without collision."""
    r1 = client.post(
        "/api/auth/register",
        json={"name": "Alex Smith", "email": "alex1@tutor.io", "password": "password123"},
    )
    assert r1.status_code == 201
    assert r1.json()["active_institution_id"] is not None
    client.post("/api/auth/logout")

    r2 = client.post(
        "/api/auth/register",
        json={"name": "Alex Smith", "email": "alex2@tutor.io", "password": "password123"},
    )
    assert r2.status_code == 201
    assert r2.json()["active_institution_id"] != r1.json()["active_institution_id"]
    client.post("/api/auth/logout")

    # Onboarding tabs page renders cleanly
    reg_page = client.get("/auth/register")
    assert reg_page.status_code == 200
    assert "Solo Educator" in reg_page.text
    assert "Register Institution" in reg_page.text
    assert "Join Institution" in reg_page.text

    # Register Org via SSR web form & view /institution/members page
    ssr_org = client.post(
        "/auth/register-institution",
        data={
            "institution_name": "Oakridge High School",
            "inst_type": "school",
            "official_domain": "oakridge.edu",
            "admin_name": "Principal Lee",
            "admin_email": "lee@oakridge.edu",
            "password": "password123",
        },
        follow_redirects=False,
    )
    assert ssr_org.status_code == 303

    members_page = client.get("/institution/members")
    assert members_page.status_code == 200
    assert "Oakridge High School" in members_page.text
    assert "Staff Join Code" in members_page.text


def test_admin_pending_notifications_and_live_members_ordering(tmp_path):
    """
    Verify Institution Admin notifications & live Members visibility:
    - /api/institutions/current/pending-count enforces admin RBAC and reports latest applicant.
    - /api/institutions/current/members & /institution/members surface pending requests BEFORE active members (newest-first).
    - Navbar badge & Dashboard banner render pending count and clear to 0 after approval.
    """
    engine, _SessionLocal, override = _make_client(tmp_path, "notif.db")
    app.dependency_overrides[get_db] = override
    try:
        with TestClient(app) as admin, TestClient(app) as staff1, TestClient(app) as staff2:
            reg = admin.post(
                "/api/institutions/register",
                json={
                    "institution_name": "Apex Engineering University",
                    "inst_type": "university",
                    "admin_name": "Dr. Elena Vance",
                    "admin_email": "vance@apex.edu",
                    "password": "password123",
                },
            ).json()
            join_code = reg["institution"]["join_code"]

            # Initially 0 pending requests
            init_summary = admin.get("/api/institutions/current/pending-count")
            assert init_summary.status_code == 200
            assert init_summary.json()["pending_count"] == 0
            assert init_summary.json()["latest_pending"] is None
            assert 'id="navPendingMembersBadge"' in admin.get("/dashboard").text

            # Staff 1 joins -> pending
            s1_join = staff1.post(
                "/api/institutions/join-by-code",
                json={
                    "join_code": join_code,
                    "name": "Prof. Moriarty",
                    "email": "moriarty@apex.edu",
                    "password": "password123",
                },
            )
            assert s1_join.status_code == 201
            mem1_id = s1_join.json()["membership"]["id"]
            assert staff1.get("/api/institutions/current/pending-count").status_code == 403

            # Staff 2 joins -> pending
            s2_join = staff2.post(
                "/api/institutions/join-by-code",
                json={
                    "join_code": join_code,
                    "name": "Dr. Watson",
                    "email": "watson@apex.edu",
                    "password": "password123",
                },
            )
            assert s2_join.status_code == 201
            mem2_id = s2_join.json()["membership"]["id"]

            # Admin summary returns count=2 and newest applicant first
            summary = admin.get("/api/institutions/current/pending-count").json()
            assert summary["pending_count"] == 2
            assert summary["latest_pending"]["name"] == "Dr. Watson"
            assert summary["latest_pending"]["email"] == "watson@apex.edu"

            # Members REST list places pending rows ahead of active admin row (newest pending first)
            members_payload = admin.get("/api/institutions/current/members").json()
            assert members_payload["pending_count"] == 2
            member_rows = members_payload["members"]
            assert [m["status"] for m in member_rows] == ["pending", "pending", "active"]
            assert [m["id"] for m in member_rows[:2]] == [mem2_id, mem1_id]

            # Dashboard & Members SSR pages render live count + telemetry anchors
            dash_html = admin.get("/dashboard").text
            assert 'id="dashboardPendingBanner"' in dash_html
            assert "2 staff or candidate requests awaiting your approval." in dash_html
            assert 'id="navMembersLink" data-pending-count="2"' in dash_html

            members_html = admin.get("/institution/members").text
            assert 'id="institutionMembersMonitor"' in members_html
            assert "2 Pending" in members_html
            members_tbody = members_html.split('id="institutionMembersBody"')[1]
            assert members_tbody.index("Dr. Watson") < members_tbody.index("Prof. Moriarty") < members_tbody.index("Dr. Elena Vance")

            # Approve both -> count clears cleanly
            admin.put(f"/api/institutions/current/members/{mem1_id}", json={"status": "active"})
            admin.put(f"/api/institutions/current/members/{mem2_id}", json={"status": "active"})
            assert admin.get("/api/institutions/current/pending-count").json()["pending_count"] == 0
            cleared_html = admin.get("/institution/members").text
            assert 'id="membersPendingPill" class="badge badge-warning" style="display:none;">0 Pending<' in cleared_html
            assert 'id="navPendingMembersBadge" class="nav-count-badge" style="display:none;">0<' in cleared_html
    finally:
        app.dependency_overrides.clear()
        engine.dispose()


def test_suspend_remove_member_flow_and_status_sync_banners(tmp_path):
    """
    Verify two-way membership lifecycle & inactive member removal:
    - /api/auth/me exposes active_membership_status cleanly.
    - Suspended/rejected members see accurate status banners (not 'Awaiting Approval') and [Reactivate] + [Remove].
    - Active members cannot be removed until suspended (409 Conflict).
    - Suspended members can be removed via SSR POST and DELETE REST API, clearing clutter and freeing seat quota.
    """
    engine, _SessionLocal, override = _make_client(tmp_path, "remove.db")
    app.dependency_overrides[get_db] = override
    try:
        with TestClient(app) as admin, TestClient(app) as staff:
            reg = admin.post(
                "/api/institutions/register",
                json={
                    "institution_name": "Removal Academy",
                    "inst_type": "university",
                    "admin_name": "Dean One",
                    "admin_email": "dean@remove.edu",
                    "password": "password123",
                },
            ).json()
            join_code = reg["institution"]["join_code"]

            joined = staff.post(
                "/api/institutions/join-by-code",
                json={
                    "join_code": join_code,
                    "name": "Prof. Moriarty",
                    "email": "moriarty@remove.edu",
                    "password": "password123",
                },
            )
            assert joined.status_code == 201
            mem_id = joined.json()["membership"]["id"]

            # Approve -> /api/auth/me reports active_membership_status='active'
            admin.put(f"/api/institutions/current/members/{mem_id}", json={"role": "instructor", "status": "active"})
            assert staff.get("/api/auth/me").json()["active_membership_status"] == "active"

            # Active member cannot be deleted directly (409)
            blocked_del = admin.delete(f"/api/institutions/current/members/{mem_id}")
            assert blocked_del.status_code == 409

            # Suspend -> /api/auth/me reports suspended; dashboard banner shows 'Membership Suspended' (not 'Awaiting Approval')
            admin.put(f"/api/institutions/current/members/{mem_id}", json={"status": "suspended"})
            assert staff.get("/api/auth/me").json()["active_membership_status"] == "suspended"
            susp_dash = staff.get("/dashboard").text
            assert "Membership Suspended" in susp_dash
            assert "Membership Awaiting Approval" not in susp_dash
            assert 'data-ws-watch="1"' in susp_dash
            assert 'data-ws-status="suspended"' in susp_dash

            # Members page shows Reactivate + Remove beside suspended member and fixed Invitation Log header span
            members_html = admin.get("/institution/members").text
            assert "Reactivate" in members_html
            assert f'/institution/members/{mem_id}/remove' in members_html
            assert '<span>Invitation Log (<span id="invitesTotalCount">' in members_html

            # Non-admin cannot call remove
            assert staff.post(f"/institution/members/{mem_id}/remove").status_code == 403

            # Admin removes suspended member via SSR route -> row deleted & user dashboard shows No Active Institution Workspace
            rem_resp = admin.post(f"/institution/members/{mem_id}/remove", follow_redirects=False)
            assert rem_resp.status_code == 303
            assert all(m["id"] != mem_id for m in admin.get("/api/institutions/current/members").json()["members"])
            assert staff.get("/api/auth/me").json()["active_membership_status"] is None
            no_ws_dash = staff.get("/dashboard").text
            assert "No Active Institution Workspace" in no_ws_dash
            assert 'href="/auth/register?tab=join"' in no_ws_dash

            # Unaffiliated logged-in user hitting /auth/register redirects to ?tab=join (not back to /dashboard!)
            reg_plain = staff.get("/auth/register", follow_redirects=False)
            assert reg_plain.status_code == 303
            assert reg_plain.headers["location"] == "/auth/register?tab=join"

            # Unaffiliated logged-in user renders Join Institution onboarding cleanly and can rejoin via code
            reg_join = staff.get("/auth/register?tab=join")
            assert reg_join.status_code == 200
            assert "moriarty@remove.edu" in reg_join.text
            assert 'data-onboarding-tab="solo"' not in reg_join.text
            assert 'id="onboarding-panel-solo"' not in reg_join.text

            rejoin = staff.post(
                "/auth/join-institution",
                data={"join_code": join_code},
                follow_redirects=False,
            )
            assert rejoin.status_code == 303
            assert staff.get("/api/auth/me").json()["active_membership_status"] == "pending"

            js_text = admin.get("/static/js/app.js").text
            assert "hasOwnProperty.call(data, 'active_membership_status')" in js_text
    finally:
        app.dependency_overrides.clear()
        engine.dispose()


def test_alembic_migration_six_backfills_solo_orgs_and_downgrades(tmp_path):
    """Migration #6 upgrades e7a19c4d8b10 -> f3b8c9e21a04, backfills solo tenants, and cleanly downgrades."""
    mig_db = tmp_path / "mig6_test.db"
    env = os.environ.copy()
    env["DATABASE_URL"] = f"sqlite:///{mig_db.as_posix()}"

    subprocess.run(
        [sys.executable, "-m", "alembic", "upgrade", "e7a19c4d8b10"],
        env=env,
        capture_output=True,
        text=True,
        check=True,
    )

    eng = create_engine(env["DATABASE_URL"])
    with eng.begin() as conn:
        conn.execute(
            text(
                "INSERT INTO users (email, password_hash, name, role, login_count, created_at) "
                "VALUES ('legacy@school.edu', 'hash', 'Legacy Prof', 'teacher', 1, '2026-12-01T00:00:00Z')"
            )
        )
        uid = conn.execute(text("SELECT id FROM users WHERE email = 'legacy@school.edu'")).scalar_one()
        conn.execute(
            text(
                "INSERT INTO quizzes (title, mode, creator_id, created_at, updated_at) "
                "VALUES ('Legacy Quiz 1', 'class_test', :uid, '2026-12-01T00:00:00Z', '2026-12-01T00:00:00Z')"
            ),
            {"uid": uid},
        )

    subprocess.run(
        [sys.executable, "-m", "alembic", "upgrade", "f3b8c9e21a04"],
        env=env,
        capture_output=True,
        text=True,
        check=True,
    )

    with eng.connect() as conn:
        rev = conn.execute(text("SELECT version_num FROM alembic_version")).scalar_one()
        inst_id = conn.execute(
            text("SELECT id FROM institutions WHERE canonical_name = 'solo:legacy@school.edu'")
        ).scalar_one()
        quiz_inst_id = conn.execute(
            text("SELECT institution_id FROM quizzes WHERE title = 'Legacy Quiz 1'")
        ).scalar_one()
        mem_role = conn.execute(
            text("SELECT role FROM institution_memberships WHERE institution_id = :iid"),
            {"iid": inst_id},
        ).scalar_one()

    assert rev == "f3b8c9e21a04"
    assert quiz_inst_id == inst_id
    assert mem_role == "institution_admin"

    # Verify clean downgrade to Phase 1 head
    subprocess.run(
        [sys.executable, "-m", "alembic", "downgrade", "e7a19c4d8b10"],
        env=env,
        capture_output=True,
        text=True,
        check=True,
    )
    with eng.connect() as conn:
        rev_down = conn.execute(text("SELECT version_num FROM alembic_version")).scalar_one()
    assert rev_down == "e7a19c4d8b10"
    eng.dispose()
