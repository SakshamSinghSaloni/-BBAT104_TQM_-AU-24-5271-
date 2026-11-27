"""
Automated UI Screenshot Generator for Online Quiz Assessment System.
Uses Playwright with Microsoft Edge to capture 12 high-resolution screenshots.
"""
from __future__ import annotations

import os
import sys
import time
import threading
from pathlib import Path

# Add project root to sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

import uvicorn
from backend.main import app
from backend.seed import seed
from playwright.sync_api import sync_playwright

SCREENSHOT_DIR = PROJECT_ROOT / "screenshots"
SCREENSHOT_DIR.mkdir(exist_ok=True)

PORT = 8008
BASE_URL = f"http://127.0.0.1:{PORT}"


def run_server():
    config = uvicorn.Config(app=app, host="127.0.0.1", port=PORT, log_level="warning")
    server = uvicorn.Server(config)
    server.run()


def capture_all():
    print("[1/5] Seeding database...")
    seed()

    print(f"[2/5] Starting application server on port {PORT}...")
    server_thread = threading.Thread(target=run_server, daemon=True)
    server_thread.start()
    time.sleep(2)  # Wait for server to bind

    print("[3/5] Launching Microsoft Edge via Playwright...")
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="msedge", headless=True)
        
        # Instructor Context
        inst_context = browser.new_context(viewport={"width": 1280, "height": 800})
        page = inst_context.new_page()

        # 1. Landing Page
        print("Capturing 01-landing-page.png...")
        page.goto(f"{BASE_URL}/")
        page.wait_for_selector("h1")
        page.wait_for_load_state("networkidle")
        page.screenshot(path=str(SCREENSHOT_DIR / "01-landing-page.png"))

        # 2. Instructor Login Page
        print("Capturing 02-instructor-login.png...")
        page.goto(f"{BASE_URL}/auth/login")
        page.wait_for_selector("form")
        page.screenshot(path=str(SCREENSHOT_DIR / "02-instructor-login.png"))

        # Authenticate as instructor
        page.fill("#email", "teacher@university.edu")
        page.fill("#password", "password123")
        page.click("button[type='submit']")
        page.wait_for_url("**/dashboard")
        page.wait_for_selector(".card")

        # 3. Instructor Dashboard
        print("Capturing 03-dashboard.png...")
        page.wait_for_selector(".card")
        page.screenshot(path=str(SCREENSHOT_DIR / "03-dashboard.png"))

        # 4. Quiz Library
        print("Capturing 04-quiz-library.png...")
        page.goto(f"{BASE_URL}/quizzes")
        page.wait_for_selector(".card")
        page.screenshot(path=str(SCREENSHOT_DIR / "04-quiz-library.png"))

        # 5. Question Editor
        print("Capturing 05-question-editor.png...")
        page.goto(f"{BASE_URL}/quizzes/1/questions")
        page.wait_for_selector("form")
        page.screenshot(path=str(SCREENSHOT_DIR / "05-question-editor.png"))

        # 6. Session Launch (Active Code)
        print("Launching session and capturing 06-session-launch.png...")
        page.goto(f"{BASE_URL}/quizzes")
        page.wait_for_selector(".card")
        launch_btn = page.locator("button:has-text('Launch Session')").first
        launch_btn.click()
        page.wait_for_url("**/sessions/*/results")
        time.sleep(0.5)
        page.screenshot(path=str(SCREENSHOT_DIR / "06-session-launch.png"))

        # Retrieve active session code from subtitle code element
        code_elem = page.locator(".page-subtitle code").first
        session_code = code_elem.text_content().strip()
        print(f"Active Session Code: {session_code}")

        # Student Context (Clean separate session)
        student_context = browser.new_context(viewport={"width": 1280, "height": 800})
        student_page = student_context.new_page()

        # 7. Student Join Portal
        print("Capturing 07-student-join.png...")
        student_page.goto(f"{BASE_URL}/join")
        student_page.wait_for_selector("form")
        student_page.screenshot(path=str(SCREENSHOT_DIR / "07-student-join.png"))

        # Join the active session
        student_page.fill("#session_code", session_code)
        student_page.fill("#student_name", "Alex Morgan")
        student_page.fill("#student_identifier", "STU-1001")
        student_page.click("button[type='submit']")
        student_page.wait_for_url("**/take?**")

        # 8. Take Quiz Assessment
        print("Capturing 08-take-quiz.png...")
        student_page.wait_for_selector(".card")
        student_page.screenshot(path=str(SCREENSHOT_DIR / "08-take-quiz.png"))

        # Select answers
        radios = student_page.locator("input[type='radio']")
        for i in range(radios.count()):
            radios.nth(i).check()

        text_inputs = student_page.locator("input[type='text']")
        for i in range(text_inputs.count()):
            text_inputs.nth(i).fill("Total Quality Management")

        # 9. Poka-Yoke Modal Confirmation
        print("Capturing 09-poka-yoke-modal.png...")
        submit_btn = student_page.locator("button[type='submit']:has-text('Submit')")
        submit_btn.click()
        student_page.wait_for_selector("#confirmModal.open")
        time.sleep(0.4)
        student_page.screenshot(path=str(SCREENSHOT_DIR / "09-poka-yoke-modal.png"))

        # Confirm submission
        confirm_btn = student_page.locator("#confirmModalSubmit")
        confirm_btn.click()
        student_page.wait_for_url("**/results?**")

        # 10. Student Scorecard
        print("Capturing 10-scorecard.png...")
        student_page.wait_for_selector(".card")
        student_page.screenshot(path=str(SCREENSHOT_DIR / "10-scorecard.png"))

        # 11. Teacher Session Leaderboard
        print("Capturing 11-leaderboard.png...")
        page.reload()
        page.wait_for_selector(".card")
        page.screenshot(path=str(SCREENSHOT_DIR / "11-leaderboard.png"))

        # 12. Duplicate Rejection Alert
        print("Capturing 12-duplicate-rejection.png...")
        dup_page = student_context.new_page()
        dup_page.goto(f"{BASE_URL}/join")
        dup_page.fill("#session_code", session_code)
        dup_page.fill("#student_name", "Another Student")
        dup_page.fill("#student_identifier", "STU-1001")
        dup_page.click("button[type='submit']")
        dup_page.wait_for_selector(".alert-danger")
        dup_page.screenshot(path=str(SCREENSHOT_DIR / "12-duplicate-rejection.png"))

        browser.close()
        print("\nAll 12 screenshots generated successfully!")


if __name__ == "__main__":
    capture_all()
