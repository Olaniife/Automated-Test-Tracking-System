"""Managing test cases (Administrator and Tester)."""

import pytest

from app.extensions import db
from app.models import TestCase, User
from tests.helpers import database, page_text, unique


def case_form(lookup_ids, project, **changes):
    data = {
        "project_id": project,
        "case_code": unique("TC"),
        "title": "Search by student number",
        "description": "1. Open search\n2. Enter a student number",
        "expected_result": "The matching student is listed.",
        "priority_id": lookup_ids.priority["Medium"],
        "status_id": lookup_ids.test_case["Active"],
    }
    data.update(changes)
    return data


def find_test_case(app, project_id, code):
    with database(app):
        test_case = db.session.execute(
            db.select(TestCase).filter_by(project_id=project_id, case_code=code)
        ).scalar_one_or_none()
        if test_case is None:
            return None
        return {
            "id": test_case.test_case_id,
            "created_by": test_case.created_by,
            "status": test_case.status.status_name,
            "title": test_case.title,
        }


def test_tester_creates_test_case(app, sign_in, people, records, lookup_ids):
    data = case_form(lookup_ids, records.project)
    response = sign_in("Tester").post("/test-cases/new", data=data, follow_redirects=True)
    assert f"The test case {data['case_code']} was created." in page_text(response)
    test_case = find_test_case(app, records.project, data["case_code"])
    assert test_case["created_by"] == people["Tester"].id
    assert test_case["status"] == "Active"


def test_new_test_case_form_starts_with_project_from_link(sign_in, records):
    text = page_text(sign_in("Tester").get("/test-cases/new", query_string={"project_id": records.project}))
    assert f'<option selected value="{records.project}">' in text


@pytest.mark.parametrize(
    "changes, message",
    [
        ({"case_code": "TC 001!"}, "Use letters, numbers, dots, dashes, or underscores only."),
        ({"case_code": "X" * 21}, "Field cannot be longer than 20 characters."),
        ({"expected_result": ""}, "This field is required."),
        ({"priority_id": 999}, "Not a valid choice."),
        ({"project_id": 999999}, "Not a valid choice."),
    ],
)
def test_invalid_test_case_details_are_rejected(app, sign_in, records, lookup_ids, changes, message):
    data = case_form(lookup_ids, records.project, **changes)
    response = sign_in("Tester").post("/test-cases/new", data=data)
    assert response.status_code == 200
    assert message in page_text(response)
    assert find_test_case(app, records.project, data["case_code"]) is None


def test_test_case_id_is_unique_within_a_project(app, sign_in, people, records, lookup_ids):
    tester = sign_in("Tester")
    data = case_form(lookup_ids, records.project)
    tester.post("/test-cases/new", data=data)
    duplicate = tester.post("/test-cases/new", data=data)
    assert "This test case ID is already used in the selected project." in page_text(duplicate)

    with database(app) as make:
        other_project = make.project(make.session.get(User, people["Test Manager"].id))
        make.session.flush()
        other_project_id = other_project.project_id
    same_code_elsewhere = tester.post(
        "/test-cases/new", data=dict(data, project_id=other_project_id)
    )
    assert same_code_elsewhere.status_code == 302


def test_edit_test_case(app, sign_in, records, lookup_ids):
    data = case_form(lookup_ids, records.project, title="Updated title")
    response = sign_in("Administrator").post(f"/test-cases/{records.test_case}/edit", data=data)
    assert response.status_code == 302
    assert find_test_case(app, records.project, data["case_code"])["title"] == "Updated title"


def test_delete_test_case_without_history(app, sign_in, records, lookup_ids):
    tester = sign_in("Tester")
    data = case_form(lookup_ids, records.project)
    tester.post("/test-cases/new", data=data)
    test_case_id = find_test_case(app, records.project, data["case_code"])["id"]
    response = tester.post(f"/test-cases/{test_case_id}/delete", follow_redirects=True)
    assert "was deleted" in page_text(response)
    assert find_test_case(app, records.project, data["case_code"]) is None


def test_test_case_with_history_is_made_inactive_instead_of_deleted(app, sign_in, records):
    response = sign_in("Tester").post(f"/test-cases/{records.test_case}/delete", follow_redirects=True)
    assert "marked Inactive" in page_text(response)
    with database(app):
        test_case = db.session.get(TestCase, records.test_case)
        assert test_case.status.status_name == "Inactive"
        assert test_case.executions  # the execution history is still there


def test_inactive_test_cases_are_not_offered_for_new_executions(app, sign_in, records, lookup_ids):
    tester = sign_in("Tester")
    data = case_form(lookup_ids, records.project, status_id=lookup_ids.test_case["Inactive"])
    tester.post("/test-cases/new", data=data, follow_redirects=True)
    assert data["case_code"] not in page_text(tester.get("/executions/new"))

    active = case_form(lookup_ids, records.project)
    tester.post("/test-cases/new", data=active, follow_redirects=True)
    assert active["case_code"] in page_text(tester.get("/executions/new"))


def test_test_case_list_filters(app, sign_in, records, lookup_ids):
    client = sign_in("Developer")
    with database(app):
        code = db.session.get(TestCase, records.test_case).case_code
    assert code in page_text(client.get("/test-cases/", query_string={"q": code}))
    assert code in page_text(client.get("/test-cases/", query_string={"project": records.project}))
    assert code not in page_text(
        client.get("/test-cases/", query_string={"status": lookup_ids.test_case["Draft"]})
    )
    assert code not in page_text(
        client.get("/test-cases/", query_string={"priority": lookup_ids.priority["Low"]})
    )
