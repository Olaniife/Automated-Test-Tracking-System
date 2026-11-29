"""Capture screenshots of the main screens as evidence (runs inside the e2e container)."""

import os
from pathlib import Path

from playwright.sync_api import sync_playwright

BASE = os.getenv("BASE_URL", "http://app:5000")
OUT = Path(os.getenv("OUT_DIR", "/out"))
PASSWORD = "Sample#2026"
SUBMIT = "form:not([action$='/logout']) button[type=submit]"  # not the nav "Sign out" button
OUT.mkdir(parents=True, exist_ok=True)


def login(page, username):
    page.goto(f"{BASE}/login")
    page.fill("input[name=login]", username)
    page.fill("input[name=password]", PASSWORD)
    page.click(SUBMIT)
    page.wait_for_load_state("networkidle")


def shot(page, name, path=None, full=True):
    if path:
        page.goto(f"{BASE}{path}")
        page.wait_for_load_state("networkidle")
    page.screenshot(path=str(OUT / f"{name}.png"), full_page=full)
    print("saved", name)


with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page(viewport={"width": 1366, "height": 900})

    shot(page, "01_login_page", "/login")
    page.fill("input[name=login]", "pnair")
    page.fill("input[name=password]", "wrong-password")
    page.click(SUBMIT)
    page.wait_for_load_state("networkidle")
    shot(page, "02_login_wrong_password")

    login(page, "nrahman")
    shot(page, "03_dashboard_administrator")
    shot(page, "04_projects_list", "/projects/")
    page.goto(f"{BASE}/projects/new")
    page.fill("input[name=project_name]", "Screenshot demo project")
    page.fill("input[name=start_date]", "2026-11-10")
    page.fill("input[name=end_date]", "2026-11-01")
    page.click(SUBMIT)
    page.wait_for_load_state("networkidle")
    shot(page, "05_project_form_validation_errors")
    shot(page, "06_test_cases_list", "/test-cases/")
    shot(page, "07_test_case_detail", "/test-cases/5")
    shot(page, "08_executions_list", "/executions/")
    shot(page, "09_record_test_run_form", "/executions/record-run")
    shot(page, "10_defects_list", "/defects/")
    shot(page, "11_defect_detail", "/defects/3")
    shot(page, "12_environments_list", "/environments/")
    shot(page, "13_users_list", "/users/")
    shot(page, "14_search_results", "/search/?q=password")
    shot(page, "15_reports_menu", "/reports/")
    shot(page, "16_report_failed_tests", "/reports/failed-tests")
    shot(page, "17_report_project_status", "/reports/project-status")
    shot(page, "18_report_repeated_failures", "/reports/repeated-failures")

    page.context.clear_cookies()
    login(page, "pnair")
    shot(page, "19_dashboard_tester")
    shot(page, "20_tester_forbidden_users_page", "/users/")
    page.context.clear_cookies()
    login(page, "cwei")
    shot(page, "21_dashboard_developer")
    shot(page, "22_developer_update_defect_form", "/defects/3/resolution")
    shot(page, "23_not_found_page", "/projects/99999")
    browser.close()
