"""The dashboard and the error pages."""

import re

from app.extensions import db
from app.models import Defect, Project, Status, TestCase, TestExecution
from tests.helpers import database, page_text


def shown_total(text, key):
    match = re.search(rf'id="total-{key}">(\d+)<', text)
    assert match, f"total-{key} is not on the dashboard"
    return int(match.group(1))


def test_dashboard_totals_match_the_database(app, sign_in, records):
    text = page_text(sign_in("Test Manager").get("/dashboard"))
    with database(app):
        count = lambda column: db.session.scalar(db.select(db.func.count(column)))  # noqa: E731
        unresolved = db.session.scalar(
            db.select(db.func.count(Defect.defect_id))
            .join(Defect.status)
            .where(Status.status_name.not_in(("Resolved", "Closed")))
        )
        assert shown_total(text, "projects") == count(Project.project_id)
        assert shown_total(text, "test_cases") == count(TestCase.test_case_id)
        assert shown_total(text, "executions") == count(TestExecution.execution_id)
        assert shown_total(text, "unresolved_defects") == unresolved


def test_dashboard_lists_recent_executions(sign_in, records):
    text = page_text(sign_in("Tester").get("/dashboard"))
    assert "Recent executions" in text
    assert "Results recorded" in text


def test_unknown_address_shows_not_found_page(sign_in):
    response = sign_in("Tester").get("/no-such-page")
    assert response.status_code == 404
    assert "Page not found" in page_text(response)


def test_missing_record_shows_not_found_page(sign_in):
    for address in ("/projects/999999", "/test-cases/999999", "/executions/999999", "/defects/999999"):
        response = sign_in("Tester").get(address)
        assert response.status_code == 404, address
        assert "Page not found" in page_text(response)


def test_pages_escape_text_typed_by_users(app, sign_in, records):
    """Text such as a project name is shown as text, never run as code in the browser."""
    with database(app):
        db.session.get(Project, records.project).description = "<script>alert(1)</script>"
    text = page_text(sign_in("Tester").get(f"/projects/{records.project}"))
    assert "<script>alert(1)</script>" not in text
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in text
