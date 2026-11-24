"""Recording test executions and results, and creating defects from failed results."""

from datetime import datetime

import pytest

from app.extensions import db
from app.models import Defect, TestExecution, TestResult, User
from tests.helpers import database, page_text


def execution_form(records, **changes):
    data = {
        "test_case_id": records.test_case,
        "environment_id": records.environment,
        "execution_date": "2026-10-15T09:30",
        "configuration_notes": "Fresh browser profile",
    }
    data.update(changes)
    return data


def new_execution_id(response):
    """The new execution's id, taken from the page the browser is sent to next."""
    location = response.headers["Location"]
    assert "/executions/" in location and location.endswith("/result"), location
    return int(location.split("/")[-2])


def add_execution(app, records, people, result=None, when=None):
    """Add an execution directly in the database and return its id."""
    with database(app) as make:
        execution = make.execution(
            db.session.get(TestExecution, records.execution).test_case,
            db.session.get(TestExecution, records.execution).environment,
            db.session.get(User, people["Tester"].id),
            when=when,
        )
        if result:
            make.result(execution, result)
        make.session.flush()
        return execution.execution_id


def test_tester_records_execution_and_result(app, sign_in, people, records, lookup_ids):
    tester = sign_in("Tester")
    response = tester.post("/executions/new", data=execution_form(records))
    execution_id = new_execution_id(response)
    with database(app):
        execution = db.session.get(TestExecution, execution_id)
        assert execution.executed_by == people["Tester"].id
        assert execution.execution_date == datetime(2026, 10, 15, 9, 30)
        assert execution.result is None

    saved = tester.post(
        f"/executions/{execution_id}/result",
        data={"status_id": lookup_ids.result["Passed"], "actual_result": "Worked as expected"},
        follow_redirects=True,
    )
    assert "The result was saved." in page_text(saved)
    with database(app):
        assert db.session.get(TestExecution, execution_id).result.status.status_name == "Passed"


def test_a_recorded_result_is_kept_as_history(app, sign_in, records, lookup_ids):
    response = sign_in("Tester").post(
        f"/executions/{records.execution}/result",
        data={"status_id": lookup_ids.result["Passed"], "actual_result": "Trying to replace it"},
        follow_redirects=True,
    )
    assert "already has a result" in page_text(response)
    with database(app):
        results = db.session.execute(
            db.select(TestResult).filter_by(execution_id=records.execution)
        ).scalars().all()
        assert [result.status.status_name for result in results] == ["Failed"]


def test_execution_with_a_result_cannot_be_edited(app, sign_in, records):
    tester = sign_in("Tester")
    response = tester.post(
        f"/executions/{records.execution}/edit",
        data=execution_form(records, configuration_notes="Changed later"),
        follow_redirects=True,
    )
    assert "can no longer be changed" in page_text(response)
    with database(app):
        assert db.session.get(TestExecution, records.execution).configuration_notes is None


def test_execution_without_a_result_can_be_corrected(app, sign_in, records):
    response = sign_in("Tester").post(
        f"/executions/{records.open_execution}/edit",
        data=execution_form(records, execution_date="2026-10-02T10:15"),
    )
    assert response.status_code == 302
    with database(app):
        assert db.session.get(TestExecution, records.open_execution).execution_date == datetime(
            2026, 10, 2, 10, 15
        )


@pytest.mark.parametrize(
    "changes, message",
    [
        ({"execution_date": "2999-01-01T10:00"}, "The date and time cannot be in the future."),
        ({"execution_date": "15/10/2026"}, "Not a valid datetime value."),
        ({"environment_id": 999999}, "Not a valid choice."),
        ({"test_case_id": ""}, "This field is required."),
    ],
)
def test_invalid_execution_details_are_rejected(app, sign_in, records, changes, message):
    with database(app):
        before = db.session.scalar(db.select(db.func.count(TestExecution.execution_id)))
    response = sign_in("Tester").post("/executions/new", data=execution_form(records, **changes))
    assert response.status_code == 200
    assert message in page_text(response)
    with database(app):
        assert db.session.scalar(db.select(db.func.count(TestExecution.execution_id))) == before


def test_result_needs_an_actual_result(sign_in, records, lookup_ids):
    response = sign_in("Tester").post(
        f"/executions/{records.open_execution}/result",
        data={"status_id": lookup_ids.result["Passed"], "actual_result": ""},
    )
    assert "This field is required." in page_text(response)


def test_defect_is_created_from_a_failed_execution(app, sign_in, people, records, lookup_ids):
    response = sign_in("Tester").post(
        f"/executions/{records.execution}/defects/new",
        data={
            "title": "Search shows no results",
            "description": "Searching for an existing student shows an empty list.",
            "severity": "Critical",
            "priority_id": lookup_ids.priority["Critical"],
        },
        follow_redirects=True,
    )
    assert "The defect was created." in page_text(response)
    with database(app):
        defect = db.session.execute(
            db.select(Defect).filter_by(title="Search shows no results")
        ).scalar_one()
        assert defect.execution_id == records.execution
        assert defect.status.status_name == "Open"
        assert defect.reported_by == people["Tester"].id
        assert defect.assigned_to is None


def test_defects_cannot_be_created_unless_the_result_failed(app, sign_in, people, records):
    passed = add_execution(app, records, people, result="Passed")
    response = sign_in("Tester").get(f"/executions/{passed}/defects/new", follow_redirects=True)
    assert "A defect can only be created from an execution whose result is Failed." in page_text(response)


def test_defect_severity_must_be_an_allowed_value(app, sign_in, records, lookup_ids):
    response = sign_in("Tester").post(
        f"/executions/{records.execution}/defects/new",
        data={
            "title": "Bad severity",
            "description": "Description",
            "severity": "Catastrophic",
            "priority_id": lookup_ids.priority["High"],
        },
    )
    assert "Not a valid choice." in page_text(response)


def test_administrator_deletes_execution_without_defects(app, sign_in, people, records):
    execution_id = add_execution(app, records, people, result="Passed")
    response = sign_in("Administrator").post(f"/executions/{execution_id}/delete", follow_redirects=True)
    assert f"Execution #{execution_id} was deleted." in page_text(response)
    with database(app):
        assert db.session.get(TestExecution, execution_id) is None
        assert db.session.execute(
            db.select(TestResult).filter_by(execution_id=execution_id)
        ).first() is None


def test_execution_with_defects_cannot_be_deleted(app, sign_in, records):
    response = sign_in("Administrator").post(
        f"/executions/{records.execution}/delete", follow_redirects=True
    )
    assert "cannot be deleted" in page_text(response)
    with database(app):
        assert db.session.get(TestExecution, records.execution) is not None


def test_execution_list_filters(app, sign_in, people, records, lookup_ids):
    early = add_execution(app, records, people, result="Passed", when=datetime(2026, 3, 2, 8, 0))
    unrecorded = add_execution(app, records, people, when=datetime(2026, 3, 9, 8, 0))
    client = sign_in("Developer")

    def listed(**filters):
        text = page_text(client.get("/executions/", query_string=dict(filters, test_case=records.test_case)))
        return {
            execution_id
            for execution_id in (early, unrecorded, records.execution)
            if f'/executions/{execution_id}"' in text
        }

    assert listed() == {early, unrecorded, records.execution}
    assert listed(status=lookup_ids.result["Passed"]) == {early}
    assert listed(status=lookup_ids.result["Failed"]) == {records.execution}
    assert listed(status="none") == {unrecorded}
    assert listed(**{"from": "2026-03-01", "to": "2026-03-05"}) == {early}
    assert listed(**{"from": "2026-03-09", "to": "2026-03-09"}) == {unrecorded}
    assert listed(environment=records.environment, project=records.project) == {
        early,
        unrecorded,
        records.execution,
    }
