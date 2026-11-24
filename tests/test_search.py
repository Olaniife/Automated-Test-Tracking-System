"""The search page: words and filters across projects, test cases, executions, and defects."""

import re

import pytest

from app.extensions import db
from app.models import Status
from tests.helpers import ROLES, create_people, create_report_data, page_text, sign_in_as

LINKS = {
    "projects": r'href="/projects/(\d+)"',
    "test_cases": r'href="/test-cases/(\d+)"',
    "executions": r'href="/executions/(\d+)"',
    "defects": r'href="/defects/(\d+)"',
}


@pytest.fixture(scope="module")
def data(app):
    people = create_people(app)
    data = create_report_data(app, people)
    data.client = sign_in_as(app, people["Tester"])
    data.clients = {role: sign_in_as(app, people[role]) for role in ROLES}
    with app.app_context():
        data.status = {
            (status.category, status.status_name): status.status_id
            for status in db.session.execute(db.select(Status)).scalars()
        }
    return data


def search(data, **criteria):
    """Search and return {record type: set of ids shown}. Types not shown are left out."""
    text = page_text(data.client.get("/search/", query_string=criteria))
    found = {}
    for chunk in text.split('id="results-')[1:]:
        record_type = chunk.split('"', 1)[0]
        body = chunk.split("</table>", 1)[0]
        found[record_type] = {int(value) for value in re.findall(LINKS[record_type], body)}
    return found


def test_search_page_loads_for_every_role(data):
    for client in data.clients.values():
        response = client.get("/search/")
        assert response.status_code == 200
        assert "Enter words to look for" in page_text(response)


def test_search_needs_a_word_or_a_filter(data):
    text = page_text(data.client.get("/search/", query_string={"q": "", "record_type": "defects"}))
    assert "Enter a word or choose at least one filter." in text


def test_words_find_a_project_by_name(data):
    found = search(data, q=data.project_name)
    assert found["projects"] == {data.project}
    assert found["test_cases"] == set()


def test_words_find_a_test_case_and_its_executions(data):
    found = search(data, q=data.codes["A"])
    assert found["test_cases"] == {data.cases["A"]}
    assert found["executions"] == {data.runs[name] for name in ("a1", "a2", "a3")}


def test_words_find_a_defect_by_title(data):
    found = search(data, q="=SUM(1,1) report check", project_id=data.project)
    assert found["defects"] == {data.defects["d2"]}


def test_project_filter_with_record_type(data):
    found = search(data, project_id=data.project, record_type="test_cases")
    assert list(found) == ["test_cases"]
    assert found["test_cases"] == {data.cases[name] for name in "ABCDX"}


def test_severity_filter_finds_defects_only(data):
    found = search(data, project_id=data.project, severity="Critical")
    assert list(found) == ["defects"]
    assert found["defects"] == {data.defects["d1"]}


def test_result_status_filter_finds_executions_only(data):
    failed = data.status[("RESULT", "Failed")]
    found = search(data, project_id=data.project, status_id=failed)
    assert list(found) == ["executions"]
    assert found["executions"] == {data.runs[name] for name in ("a1", "a2", "b1")}


def test_defect_status_filter(data):
    found = search(data, project_id=data.project, status_id=data.status[("DEFECT", "Open")])
    assert found == {"defects": {data.defects["d2"]}}


def test_test_case_status_filter(data):
    found = search(data, project_id=data.project, status_id=data.status[("TEST_CASE", "Inactive")])
    assert found == {"test_cases": {data.cases["X"]}}


def test_environment_filter(data):
    found = search(data, project_id=data.project, environment_id=data.env2)
    assert set(found) == {"executions", "defects"}
    assert found["executions"] == {data.runs[name] for name in ("a2", "b2", "c2")}
    assert found["defects"] == {data.defects[name] for name in ("d2", "d3")}


def test_test_case_filter(data):
    found = search(data, test_case_id=data.cases["B"])
    assert set(found) == {"test_cases", "executions", "defects"}
    assert found["executions"] == {data.runs["b1"], data.runs["b2"]}
    assert found["defects"] == set()


def test_assigned_user_filter(data):
    found = search(data, project_id=data.project, assigned_to=data.developer)
    assert set(found) == {"projects", "executions", "defects"}
    assert found["projects"] == {data.project}  # the Developer is on the project team
    assert found["executions"] == set()  # the Developer ran none of the tests
    assert found["defects"] == {data.defects["d1"], data.defects["d3"]}


def test_date_filter(data):
    found = search(data, project_id=data.project, date_from="2026-03-07", date_to="2026-03-08")
    assert found["executions"] == {data.runs["c1"], data.runs["c2"]}
    assert found["defects"] == set()
    assert found["projects"] == set()  # the project started on March 1


def test_filters_that_cannot_all_apply_show_a_message(data):
    failed = data.status[("RESULT", "Failed")]
    text = page_text(data.client.get("/search/", query_string={"status_id": failed, "severity": "Major"}))
    assert "No record type matches all of the chosen filters." in text


@pytest.mark.parametrize(
    "criteria, message",
    [
        ({"date_from": "2026-03-10", "date_to": "2026-03-01"}, "The end date cannot be before the start date."),
        ({"date_from": "yesterday"}, "Not a valid date value."),
        ({"q": "x" * 101}, "Field cannot be longer than 100 characters."),
        ({"record_type": "users"}, "Not a valid choice."),
    ],
)
def test_invalid_search_input_is_explained(data, criteria, message):
    text = page_text(data.client.get("/search/", query_string=criteria))
    assert message in text
    assert 'id="results-' not in text


def test_special_characters_are_searched_as_plain_text(data):
    found = search(data, q="100%_", project_id=data.project)
    assert all(ids == set() for ids in found.values())
