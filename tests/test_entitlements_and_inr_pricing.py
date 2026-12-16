"""
Integration and Migration tests for Plan-Gated CBT/Proctor Visibility & India-First INR Pricing.
"""

from __future__ import annotations

from pathlib import Path
import os
import subprocess
import sys

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

from backend.database import get_db
from backend.main import app
from backend.services.super_admin_service import ensure_super_admin
from backend.utils.money import format_currency, format_indian_number

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def _make_isolated_db(tmp_path: Path, db_name: str):
    db_file = tmp_path / db_name
    engine = create_engine(
        f"sqlite:///{db_file.as_posix()}", connect_args={"check_same_thread": False}
    )
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    from backend.database import Base

    Base.metadata.create_all(bind=engine)

    def _override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    return engine, TestingSessionLocal, _override_get_db


def test_money_formatter_indian_grouping_and_minor_units():
    """Verify Indian (en-IN) digit grouping and ISO 4217 minor-unit formatting."""
    assert format_indian_number(0) == "0"
    assert format_indian_number(499) == "499"
    assert format_indian_number(1999) == "1,999"
    assert format_indian_number(19999) == "19,999"
    assert format_indian_number(100000) == "1,00,000"
    assert format_indian_number(1234567) == "12,34,567"
    assert format_indian_number(-1999) == "-1,999"

    assert format_currency(0, "INR") == "₹0"
    assert format_currency(49900, "INR") == "₹499"
    assert format_currency(199900, "INR") == "₹1,999"
    assert format_currency(599900, "INR") == "₹5,999"
    assert format_currency(1999900, "INR") == "₹19,999"
    assert format_currency(19950, "INR") == "₹199.50"
    assert format_currency(199900, "USD") == "$1,999"


def test_public_billing_plans_and_ssr_billing_render_inr(auth_client: TestClient):
    """Verify billing API and Solo Educator /institution/billing display INR pricing without $ symbols."""
    api_resp = auth_client.get("/api/billing/plans")
    assert api_resp.status_code == 200
    plans = {p["code"]: p for p in api_resp.json()}

    expected = {
        "free_trial": (0, "₹0"),
        "solo": (49900, "₹499"),
        "starter": (199900, "₹1,999"),
        "institutional_pro": (599900, "₹5,999"),
        "enterprise": (1999900, "₹19,999"),
    }
    for code, (paise, label) in expected.items():
        assert plans[code]["currency"] == "INR"
        assert plans[code]["price_monthly_cents"] == paise
        assert plans[code]["price_monthly_minor"] == paise
        assert plans[code]["formatted_price"] == label

    html_resp = auth_client.get("/institution/billing")
    assert html_resp.status_code == 200
    assert "₹0" in html_resp.text
    assert "₹499" in html_resp.text
    assert "₹1,999" in html_resp.text
    assert "₹5,999" in html_resp.text
    assert "₹19,999" in html_resp.text
    assert "white-space: nowrap;" in html_resp.text
    assert "$19" not in html_resp.text
    assert "$149" not in html_resp.text


def test_non_cbt_tiers_hide_cbt_ui_and_block_cbt_proctor_endpoints(tmp_path):
    """Ensure solo, free_trial, and starter plans hide CBT/Proctor links and enforce HTTP 402/403."""
    engine, SessionLocal, override = _make_isolated_db(tmp_path, "entitlements.db")
    app.dependency_overrides[get_db] = override
    try:
        db = SessionLocal()
        try:
            ensure_super_admin(db, email="sa@quizzup.io", name="Root SA", password="supersecret123")
        finally:
            db.close()

        with (
            TestClient(app) as sa_client,
            TestClient(app) as org_client,
            TestClient(app) as ctrl_client,
            TestClient(app) as proc_client,
        ):
            assert sa_client.post(
                "/api/auth/login", json={"email": "sa@quizzup.io", "password": "supersecret123"}
            ).status_code == 200

            reg = org_client.post(
                "/api/institutions/register",
                json={
                    "institution_name": "Starter College India",
                    "inst_type": "coaching",
                    "official_domain": "starter.edu.in",
                    "admin_name": "Admin Starter",
                    "admin_email": "admin@starter.edu.in",
                    "password": "password123",
                },
            )
            assert reg.status_code == 201
            inst_id = reg.json()["institution"]["id"]

            # Invite Exam Controller and Proctor inside Starter College
            ctrl_tok = org_client.post(
                "/api/institutions/current/invites",
                json={"email": "ctrl@starter.edu.in", "intended_role": "exam_controller"},
            ).json()["token"]
            assert ctrl_client.post(
                "/api/institutions/invites/accept",
                json={"token": ctrl_tok, "name": "Ctrl Starter", "password": "password123"},
            ).status_code == 200

            proc_tok = org_client.post(
                "/api/institutions/current/invites",
                json={"email": "proc@starter.edu.in", "intended_role": "proctor"},
            ).json()["token"]
            assert proc_client.post(
                "/api/institutions/invites/accept",
                json={"token": proc_tok, "name": "Proc Starter", "password": "password123"},
            ).status_code == 200

            # Test both Free Trial and Starter (verified, but allow_cbt_mode=False)
            assert sa_client.post(
                f"/api/super-admin/institutions/{inst_id}/verify",
                json={"verification_status": "verified"},
            ).status_code == 200

            for non_cbt_plan in ("free_trial", "starter"):
                assert sa_client.post(
                    f"/api/super-admin/institutions/{inst_id}/allocate-plan",
                    json={"plan_code": non_cbt_plan, "status": "active", "duration_days": 30},
                ).status_code == 200

                for c in (org_client, ctrl_client, proc_client):
                    dash = c.get("/dashboard")
                    assert dash.status_code == 200
                    assert 'href="/controller/cbt"' not in dash.text
                    assert 'href="/proctor"' not in dash.text

                ctrl_lib = ctrl_client.get("/quizzes")
                assert ctrl_lib.status_code == 200
                assert 'value="cbt"' not in ctrl_lib.text

                assert org_client.post("/api/quizzes", json={"title": f"Blocked {non_cbt_plan}", "mode": "cbt"}).status_code == 402
                class_q = org_client.post("/api/quizzes", json={"title": f"Class {non_cbt_plan}", "mode": "class_test"}).json()
                assert org_client.put(f"/api/quizzes/{class_q['id']}", json={"mode": "cbt"}).status_code == 402

                assert ctrl_client.get("/controller/cbt").status_code == 402
                assert ctrl_client.get("/api/controller/cbt/sessions").status_code == 402
                assert proc_client.get("/proctor").status_code == 402
                assert proc_client.get("/api/proctor/sessions/1").status_code == 402

            # Upgrade to Institutional Pro -> Role-appropriate CBT/Proctor links & endpoints unlock
            assert sa_client.post(
                f"/api/super-admin/institutions/{inst_id}/allocate-plan",
                json={"plan_code": "institutional_pro", "status": "active", "duration_days": 30},
            ).status_code == 200

            ctrl_dash = ctrl_client.get("/controller/cbt")
            assert ctrl_dash.status_code == 200
            assert 'href="/controller/cbt"' in ctrl_dash.text
            assert 'href="/proctor"' in ctrl_dash.text
            assert "<code>/join</code>" in ctrl_dash.text
            assert "`/join`" not in ctrl_dash.text

            proc_dash = proc_client.get("/proctor")
            assert proc_dash.status_code == 200
            assert 'href="/proctor"' in proc_dash.text
            assert 'href="/controller/cbt"' not in proc_dash.text
            assert 'value="cbt"' in ctrl_client.get("/quizzes").text
    finally:
        app.dependency_overrides.clear()
        engine.dispose()


def test_alembic_migration_11_inr_currency_upgrade_and_downgrade(tmp_path):
    """Verify Alembic Migration #11 adds currency='INR', updates USD rows to INR paise, and cleanly downgrades."""
    db_file = tmp_path / "alembic_m11.db"
    db_url = f"sqlite:///{db_file.as_posix()}"
    env = os.environ.copy()
    env["DATABASE_URL"] = db_url

    def _run_alembic(*args: str) -> None:
        subprocess.run(
            [sys.executable, "-m", "alembic", *args],
            cwd=str(PROJECT_ROOT),
            env=env,
            check=True,
            capture_output=True,
            text=True,
        )

    # Upgrade through revision #10 (USD catalog)
    _run_alembic("upgrade", "e9a1c4f2b805")

    engine = create_engine(db_url)
    try:
        with engine.connect() as conn:
            before = {
                row[0]: row[1]
                for row in conn.execute(text("SELECT code, price_monthly_cents FROM subscription_plans"))
            }
        assert before["solo"] == 1900
        assert before["institutional_pro"] == 14900

        # Apply Migration #11
        _run_alembic("upgrade", "head")
        with engine.connect() as conn:
            after = {
                row[0]: (row[1], row[2])
                for row in conn.execute(
                    text("SELECT code, currency, price_monthly_cents FROM subscription_plans")
                )
            }
        assert after["free_trial"] == ("INR", 0)
        assert after["solo"] == ("INR", 49900)
        assert after["starter"] == ("INR", 199900)
        assert after["institutional_pro"] == ("INR", 599900)
        assert after["enterprise"] == ("INR", 1999900)

        # Downgrade back to #10 cleanly restores USD pricing and drops currency
        _run_alembic("downgrade", "e9a1c4f2b805")
        with engine.connect() as conn:
            reverted = {
                row[0]: row[1]
                for row in conn.execute(text("SELECT code, price_monthly_cents FROM subscription_plans"))
            }
            cols = [row[1] for row in conn.execute(text("PRAGMA table_info(subscription_plans)"))]
        assert "currency" not in cols
        assert reverted["solo"] == 1900
        assert reverted["institutional_pro"] == 14900

        # Re-upgrade cleanly to head
        _run_alembic("upgrade", "head")
    finally:
        engine.dispose()


def test_solo_navbar_shows_account_type_without_stale_username(auth_client: TestClient):
    """Ensure Solo Educator navbar & billing show account type ('Solo'), not redundant/stale username."""
    dash = auth_client.get("/dashboard")
    assert dash.status_code == 200
    assert 'id="navWorkspaceBadge"' in dash.text
    assert '>Solo</span>' in dash.text
    assert "(Solo)" not in dash.text

    billing = auth_client.get("/institution/billing")
    assert billing.status_code == 200
    assert "Account Type: <strong>Solo</strong>" in billing.text
    assert "(Solo)" not in billing.text

    # Renaming profile keeps navbar clean and syncs internal Solo workspace record
    upd = auth_client.put("/api/auth/profile", json={"name": "Prof. Neo Anderson"})
    assert upd.status_code == 200
    assert upd.json()["name"] == "Prof. Neo Anderson"

    dash_after = auth_client.get("/dashboard")
    assert "Prof. Neo Anderson" in dash_after.text
    assert "Prof. Neo Anderson (Solo)" not in dash_after.text
    assert "(Solo)" not in dash_after.text
    assert '>Solo</span>' in dash_after.text

    # Internal institution record stays in sync for Super Admin visibility
    inst = auth_client.get("/api/institutions/current").json()
    assert inst["name"] == "Prof. Neo Anderson (Solo)"

