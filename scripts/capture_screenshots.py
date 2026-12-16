"""
Automated UI Screenshot Generator for Online Quiz Assessment System (QuizzUp v3.1).
Uses Playwright with Microsoft Edge to capture 19 high-resolution screenshots (1280px desktop width)
into screenshots/ against an isolated temporary SQLite database.
"""
from __future__ import annotations

import os
import sys
import tempfile
import threading
import time
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

# Isolate screenshot capture against a disposable temp DB before importing backend modules
_TEMP_DB_PATH = Path(tempfile.gettempdir()) / "quizzup_screenshots_tmp.db"
if _TEMP_DB_PATH.exists():
    _TEMP_DB_PATH.unlink()
os.environ["DATABASE_URL"] = f"sqlite:///{_TEMP_DB_PATH.as_posix()}"

from alembic import command as alembic_command
from alembic.config import Config as AlembicConfig
import uvicorn
from playwright.sync_api import sync_playwright

from backend.main import app
from backend.seed import seed

SCREENSHOT_DIR = PROJECT_ROOT / "screenshots"
SCREENSHOT_DIR.mkdir(exist_ok=True)

PORT = 8008
BASE_URL = f"http://127.0.0.1:{PORT}"


def _prepare_temp_db() -> None:
    alembic_cfg = AlembicConfig(str(PROJECT_ROOT / "alembic.ini"))
    alembic_command.upgrade(alembic_cfg, "head")
    seed(include_v3_demo=True)


def run_server() -> None:
    config = uvicorn.Config(app=app, host="127.0.0.1", port=PORT, log_level="warning")
    server = uvicorn.Server(config)
    server.run()


def _login_user(page, email: str, password: str) -> None:
    page.goto(f"{BASE_URL}/auth/login")
    page.wait_for_selector("form")
    page.fill("#email", email)
    page.fill("#password", password)
    page.click("button[type='submit']")
    page.wait_for_load_state("networkidle")


def capture_all() -> None:
    print("[1/4] Initializing isolated temporary database...")
    _prepare_temp_db()

    print(f"[2/4] Starting application server on port {PORT}...")
    server_thread = threading.Thread(target=run_server, daemon=True)
    server_thread.start()
    time.sleep(2)

    print("[3/4] Launching Microsoft Edge via Playwright...")
    try:
        with sync_playwright() as p:
            print("Launching Edge...", flush=True)
            browser = p.chromium.launch(channel="msedge", headless=True)

            # -----------------------------------------------------------------
            # Part A: Core Instructor & Class Test Journey (01 - 12)
            # -----------------------------------------------------------------
            inst_ctx = browser.new_context(viewport={"width": 1280, "height": 800})
            page = inst_ctx.new_page()

            print("Capturing 01-landing-page.png...")
            page.goto(f"{BASE_URL}/")
            page.wait_for_selector("h1")
            page.wait_for_load_state("networkidle")
            page.screenshot(path=str(SCREENSHOT_DIR / "01-landing-page.png"))

            print("Capturing 02-instructor-login.png...")
            page.goto(f"{BASE_URL}/auth/login")
            page.wait_for_selector("form")
            page.screenshot(path=str(SCREENSHOT_DIR / "02-instructor-login.png"))

            _login_user(page, "teacher@university.edu", "password123")
            page.wait_for_url("**/dashboard")
            page.wait_for_selector(".card")

            print("Capturing 03-dashboard.png...")
            page.screenshot(path=str(SCREENSHOT_DIR / "03-dashboard.png"))

            print("Capturing 04-quiz-library.png...")
            page.goto(f"{BASE_URL}/quizzes")
            page.wait_for_selector(".card")
            page.screenshot(path=str(SCREENSHOT_DIR / "04-quiz-library.png"))

            print("Capturing 05-question-editor.png...")
            page.goto(f"{BASE_URL}/quizzes/1/questions")
            page.wait_for_selector("form")
            page.screenshot(path=str(SCREENSHOT_DIR / "05-question-editor.png"))

            print("Launching fresh session and capturing 06-session-launch.png...")
            page.goto(f"{BASE_URL}/quizzes")
            page.wait_for_selector(".card")
            launch_btn = page.locator("button:has-text('Launch Session')")
            if launch_btn.count() > 0:
                launch_btn.first.click()
            else:
                page.locator("button:has-text('+ New Session')").first.click()
                page.wait_for_selector("#confirmModal.open")
                page.click("#confirmModalSubmit")
            page.wait_for_url("**/sessions/*/results")
            time.sleep(0.5)
            page.screenshot(path=str(SCREENSHOT_DIR / "06-session-launch.png"))

            session_code = page.locator("#sessionCodeBadge").text_content().strip()
            print(f"Active Class Test Session Code: {session_code}")

            # Student Context
            student_ctx = browser.new_context(viewport={"width": 1280, "height": 800})
            student_page = student_ctx.new_page()

            print("Capturing 07-student-join.png...")
            student_page.goto(f"{BASE_URL}/join")
            student_page.wait_for_selector("form")
            student_page.screenshot(path=str(SCREENSHOT_DIR / "07-student-join.png"))

            # Join active session confirming Phase 1 Roll No. Poka-Yoke Modal
            student_page.fill("#session_code", session_code)
            student_page.fill("#student_name", "Alex Morgan")
            student_page.fill("#student_identifier", "STU-1001")
            student_page.click("button[type='submit']")
            student_page.wait_for_selector("#confirmModal.open")
            student_page.click("#confirmModalSubmit")
            student_page.wait_for_url("**/take?**")

            print("Capturing 08-take-quiz.png...")
            student_page.wait_for_selector(".card")
            student_page.screenshot(path=str(SCREENSHOT_DIR / "08-take-quiz.png"))

            # Select responses (choose MCQ Total Quality Management / True / Japan)
            radios = student_page.locator("input[type='radio']")
            for i in range(radios.count()):
                val = radios.nth(i).get_attribute("value") or ""
                if val in ("Total Quality Management", "True"):
                    radios.nth(i).check()
            text_inputs = student_page.locator("input[type='text']")
            for i in range(text_inputs.count()):
                text_inputs.nth(i).fill("Japan")

            print("Capturing 09-poka-yoke-modal.png...")
            student_page.locator("button[type='submit']:has-text('Submit')").click()
            student_page.wait_for_selector("#confirmModal.open")
            time.sleep(0.4)
            student_page.screenshot(path=str(SCREENSHOT_DIR / "09-poka-yoke-modal.png"))

            student_page.click("#confirmModalSubmit")
            student_page.wait_for_url("**/results?**")

            print("Capturing 10-scorecard.png...")
            student_page.wait_for_selector(".card")
            student_page.screenshot(path=str(SCREENSHOT_DIR / "10-scorecard.png"))

            print("Capturing 11-leaderboard.png...")
            page.reload()
            page.wait_for_selector(".card")
            time.sleep(0.4)
            page.screenshot(path=str(SCREENSHOT_DIR / "11-leaderboard.png"))

            print("Capturing 12-duplicate-rejection.png...")
            dup_page = student_ctx.new_page()
            dup_page.goto(f"{BASE_URL}/join")
            dup_page.fill("#session_code", session_code)
            dup_page.fill("#student_name", "Another Student")
            dup_page.fill("#student_identifier", "STU-1001")
            dup_page.click("button[type='submit']")
            dup_page.wait_for_selector("#confirmModal.open")
            dup_page.click("#confirmModalSubmit")
            dup_page.wait_for_selector(".alert-danger")
            dup_page.screenshot(path=str(SCREENSHOT_DIR / "12-duplicate-rejection.png"))

            inst_ctx.close()
            student_ctx.close()

            # -----------------------------------------------------------------
            # Part B: v3.0 Multi-Tenant SaaS & Real CBT Gallery (13 - 18)
            # -----------------------------------------------------------------
            guest_ctx = browser.new_context(viewport={"width": 1280, "height": 800})
            g_page = guest_ctx.new_page()

            print("Capturing 13-onboarding-tabs.png...")
            g_page.goto(f"{BASE_URL}/auth/register")
            g_page.wait_for_selector("#onboardingTabs")
            g_page.click("button[data-onboarding-tab='institution']")
            time.sleep(0.3)
            g_page.screenshot(path=str(SCREENSHOT_DIR / "13-onboarding-tabs.png"))
            guest_ctx.close()

            sa_ctx = browser.new_context(viewport={"width": 1280, "height": 800})
            sa_page = sa_ctx.new_page()
            print("Capturing 14-super-admin-console.png...")
            _login_user(sa_page, "superadmin@quizzup.io", "supersecret123")
            sa_page.goto(f"{BASE_URL}/super-admin")
            sa_page.wait_for_selector(".table")
            sa_page.screenshot(path=str(SCREENSHOT_DIR / "14-super-admin-console.png"))
            sa_ctx.close()

            ctrl_ctx = browser.new_context(viewport={"width": 1280, "height": 800})
            ctrl_page = ctrl_ctx.new_page()
            print("Capturing 15-cbt-controller-roster.png...")
            _login_user(ctrl_page, "controller@apex.edu", "password123")
            ctrl_page.goto(f"{BASE_URL}/controller/cbt")
            ctrl_page.wait_for_selector("a:has-text('Roster & Admit Cards')")
            ctrl_page.locator("a:has-text('Roster & Admit Cards')").first.click()
            ctrl_page.wait_for_url("**/controller/sessions/*")
            cbt_session_url = ctrl_page.url
            ctrl_page.wait_for_selector(".table")
            ctrl_page.screenshot(path=str(SCREENSHOT_DIR / "15-cbt-controller-roster.png"))

            # CBT Candidate Check-In & 5-State NTA Runner
            cbt_ctx = browser.new_context(viewport={"width": 1280, "height": 800})
            cbt_page = cbt_ctx.new_page()
            cbt_page.goto(f"{BASE_URL}/cbt/checkin")
            cbt_page.fill("#session_code", "CBT101")
            cbt_page.fill("#admit_code", "ADM-CBT101-5271")
            cbt_page.fill("#roll_number", "AU-24-5271")
            cbt_page.click("button[type='submit']")
            cbt_page.wait_for_selector("a:has-text('Enter CBT Exam Console')")
            cbt_page.click("a:has-text('Enter CBT Exam Console')")
            cbt_page.wait_for_url("**/cbt/CBT101/take**")
            cbt_page.wait_for_selector("#cbtRunnerApp")

            # Answer Q1 cleanly (+4 pts) -> Save & Next (green Answered)
            cbt_page.locator("#cbtCard_0 input[type='radio'][value='Severity x Occurrence x Detection']").check()
            cbt_page.click("#cbtBtnSaveNext")
            time.sleep(0.4)
            # Answer Q2 with a distractor (-1 negative mark) -> Mark for Review & Next (purple + badge)
            cbt_page.locator("#cbtCard_1 input[type='radio'][value='Static Asset Caching']").check()
            cbt_page.click("#cbtBtnMarkReview")
            time.sleep(0.4)
            # Answer Q3 cleanly (+2 pts) -> Save & Next
            cbt_page.locator("#cbtCard_2 input[type='radio'][value='True']").check()
            cbt_page.click("#cbtBtnSaveNext")
            time.sleep(0.4)

            print("Capturing 16-cbt-5state-runner.png...")
            cbt_page.screenshot(path=str(SCREENSHOT_DIR / "16-cbt-5state-runner.png"))

            # Trigger copy telemetry event, then submit Saksham's exam
            cbt_page.evaluate("document.getElementById('cbtRunnerApp').dispatchEvent(new ClipboardEvent('copy', {bubbles: true, cancelable: true}));")
            time.sleep(0.4)
            cbt_page.click("#cbtBtnOpenSubmit")
            cbt_page.wait_for_selector("#cbtSubmitModal.open")
            cbt_page.click("#cbtSubmitConfirm")
            cbt_page.wait_for_url("**/cbt/CBT101/submitted**")

            # Have candidate 2 (Riya Mehta) check in live so Proctor sees Online + Submitted telemetry
            cbt2_ctx = browser.new_context(viewport={"width": 1280, "height": 800})
            cbt2_page = cbt2_ctx.new_page()
            cbt2_page.goto(f"{BASE_URL}/cbt/checkin")
            cbt2_page.fill("#session_code", "CBT101")
            cbt2_page.fill("#admit_code", "ADM-CBT101-5272")
            cbt2_page.fill("#roll_number", "AU-24-5272")
            cbt2_page.click("button[type='submit']")
            cbt2_page.wait_for_selector("a:has-text('Enter CBT Exam Console')")
            cbt2_page.click("a:has-text('Enter CBT Exam Console')")
            cbt2_page.wait_for_url("**/cbt/CBT101/take**")
            cbt2_page.wait_for_selector("#cbtRunnerApp")

            # Proctor Live Telemetry View
            proc_ctx = browser.new_context(viewport={"width": 1280, "height": 800})
            proc_page = proc_ctx.new_page()
            print("Capturing 17-proctor-telemetry.png...")
            _login_user(proc_page, "proctor@apex.edu", "password123")
            proc_page.goto(f"{BASE_URL}/proctor")
            proc_page.wait_for_selector("a:has-text('Open Proctor Room')")
            proc_page.locator("a:has-text('Open Proctor Room')").first.click()
            proc_page.wait_for_url("**/proctor/sessions/*")
            proc_page.wait_for_selector(".table")
            proc_page.screenshot(path=str(SCREENSHOT_DIR / "17-proctor-telemetry.png"))
            proc_ctx.close()
            # Have candidate 2 (Riya Mehta) complete all 4 items (incl. Short Answer alias 'Fishbone Diagram')
            # and submit after Proctor capture so Diagnostic Report shows Struggling vs Proficient cohorts
            cbt2_page.locator("#cbtCard_0 input[type='radio'][value='Severity x Occurrence x Detection']").check()
            cbt2_page.click("#cbtBtnSaveNext")
            time.sleep(0.3)
            cbt2_page.locator("#cbtCard_1 input[type='radio'][value='Search-Before-Add (HTTP 409)']").check()
            cbt2_page.click("#cbtBtnSaveNext")
            time.sleep(0.3)
            cbt2_page.locator("#cbtCard_2 input[type='radio'][value='True']").check()
            cbt2_page.click("#cbtBtnSaveNext")
            time.sleep(0.3)
            cbt2_page.locator("#cbtCard_3 input.cbt-answer-text").fill("Fishbone Diagram")
            cbt2_page.click("#cbtBtnSaveNext")
            time.sleep(0.4)
            cbt2_page.click("#cbtBtnOpenSubmit")
            cbt2_page.wait_for_selector("#cbtSubmitModal.open")
            cbt2_page.click("#cbtSubmitConfirm")
            cbt2_page.wait_for_url("**/cbt/CBT101/submitted**")

            cbt2_ctx.close()

            # Exam Controller Publish Official Results
            ctrl_page.goto(cbt_session_url)
            ctrl_page.wait_for_selector("button:has-text('Publish Official Results')")
            ctrl_page.click("button:has-text('Publish Official Results')")
            ctrl_page.wait_for_selector("#confirmModal.open")
            ctrl_page.click("#confirmModalSubmit")
            ctrl_page.wait_for_selector("text=Official Results Published")

            print("Capturing 18-cbt-published-scorecard.png...")
            cbt_page.goto(f"{BASE_URL}/cbt/CBT101/result?admit_code=ADM-CBT101-5271")
            cbt_page.wait_for_selector(".card")
            cbt_page.screenshot(path=str(SCREENSHOT_DIR / "18-cbt-published-scorecard.png"))

            print("Capturing 19-diagnostic-report.png...")
            ctrl_page.goto(f"{cbt_session_url}/diagnostics")
            ctrl_page.wait_for_selector("#diagnosticReportPage")
            ctrl_page.wait_for_selector("#studentDiagnosticTable")
            time.sleep(0.4)
            ctrl_page.screenshot(
                path=str(SCREENSHOT_DIR / "19-diagnostic-report.png"),
                full_page=True,
            )

            cbt_ctx.close()
            ctrl_ctx.close()
            browser.close()
            print("\nAll 19 screenshots generated successfully!")
    finally:
        for suffix in ("", "-wal", "-shm"):
            p = Path(f"{_TEMP_DB_PATH}{suffix}")
            if p.exists():
                try:
                    p.unlink()
                except OSError:
                    pass


if __name__ == "__main__":
    capture_all()
