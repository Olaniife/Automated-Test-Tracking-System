"""Predefined transactions: several changes saved together, or none at all."""

from datetime import datetime

import pytest

from app.extensions import db
from app.models import Defect, Status, TestCase, TestEnvironment, TestExecution, TestResult, User
from app.services.transactions import (
    TransactionRefused,
    apply_status,
    hand_over_defects,
    record_test_run,
)
from app.utils.saving import commit_changes
from tests.helpers import database, page_text


def counts(app):
    with database(app):
        return tuple(
            db.session.scalar(db.select(db.func.count()).select_from(model))
            for model in (TestExecution, TestResult, Defect)
        )


def run_form(records, lookup_ids, result="Passed", **changes):
    data = {
        "test_case_id": records.test_case,
        "environment_id": records.environment,
        "execution_date": "2026-10-20T09:00",
        "configuration_notes": "Clean profile",
        "status_id": lookup_ids.result[result],
        "actual_result": "What happened",
        "notes": "",
        "defect_priority_id": 0,
        "defect_severity": "",
    }
    data.update(changes)
    return data


def defect_fields(lookup_ids):
    return {
        "create_defect": "y",
        "defect_title": "Search crashes",
        "defect_description": "The search page shows an error.",
        "defect_severity": "Critical",
        "defect_priority_id": lookup_ids.priority["High"],
    }


def set_defect(app, defect_id, status_name, **fields):
    with database(app):
        defect = db.session.get(Defect, defect_id)
        apply_status(defect, Status.lookup(Status.DEFECT, status_name))
        for name, value in fields.items():
            setattr(defect, name, value)


# Record a test run (execution + result + defect)


def test_record_a_passed_run_in_one_step(app, sign_in, people, records, lookup_ids):
    response = sign_in("Tester").post("/executions/record-run", data=run_form(records, lookup_ids))
    assert response.status_code == 302
    execution_id = int(response.headers["Location"].rstrip("/").split("/")[-1])
    with database(app):
        execution = db.session.get(TestExecution, execution_id)
        assert execution.executed_by == people["Tester"].id
        assert execution.result.status.status_name == "Passed"
        assert execution.result.actual_result == "What happened"
        assert execution.defects == []


def test_record_a_failed_run_with_its_defect(app, sign_in, people, records, lookup_ids):
    form = run_form(records, lookup_ids, result="Failed", **defect_fields(lookup_ids))
    response = sign_in("Tester").post("/executions/record-run", data=form, follow_redirects=True)
    assert "The test run was recorded with a new defect." in page_text(response)
    with database(app):
        defect = db.session.execute(db.select(Defect).filter_by(title="Search crashes")).scalar_one()
        assert defect.status.status_name == "Open"
        assert defect.severity == "Critical"
        assert defect.reported_by == people["Tester"].id
        assert defect.execution.result.status.status_name == "Failed"
        assert defect.execution.test_case_id == records.test_case


@pytest.mark.parametrize(
    "result, changes, message",
    [
        ("Passed", "defect", "A defect can only be created when the result is Failed."),
        ("Failed", {"create_defect": "y"}, "This field is required when creating a defect."),
        ("Passed", {"execution_date": "2999-01-01T09:00"}, "The date and time cannot be in the future."),
        ("Passed", {"actual_result": ""}, "This field is required."),
        ("Passed", {"environment_id": 999999}, "Not a valid choice."),
    ],
)
def test_invalid_runs_save_nothing(app, sign_in, records, lookup_ids, result, changes, message):
    before = counts(app)
    extra = defect_fields(lookup_ids) if changes == "defect" else changes
    response = sign_in("Tester").post(
        "/executions/record-run", data=run_form(records, lookup_ids, result=result, **extra)
    )
    assert response.status_code == 200
    assert message in page_text(response)
    assert counts(app) == before


def test_a_rejected_part_rolls_back_the_whole_run(app, people, records):
    """If MySQL rejects any part (here, a severity the database does not allow), the
    execution and result are not saved either."""
    before = counts(app)
    with app.test_request_context():
        record_test_run(
            test_case=db.session.get(TestCase, records.test_case),
            environment=db.session.get(TestEnvironment, records.environment),
            tester=db.session.get(User, people["Tester"].id),
            execution_date=datetime(2026, 10, 21, 9, 0),
            result_status=Status.lookup(Status.RESULT, "Failed"),
            actual_result="Broken",
            defect={
                "title": "Bad severity",
                "description": "Not allowed by the CHECK rule",
                "severity": "Catastrophic",
                "priority_id": db.session.execute(db.select(Defect.priority_id)).scalars().first(),
            },
        )
        assert commit_changes("saved") is False
        db.session.remove()
    assert counts(app) == before


def test_inactive_test_cases_cannot_be_run(app, people, records):
    with database(app):
        db.session.get(TestCase, records.test_case).status = Status.lookup(Status.TEST_CASE, "Inactive")
    with app.test_request_context():
        with pytest.raises(TransactionRefused, match="Only active test cases"):
            record_test_run(
                test_case=db.session.get(TestCase, records.test_case),
                environment=db.session.get(TestEnvironment, records.environment),
                tester=db.session.get(User, people["Tester"].id),
                execution_date=datetime(2026, 10, 21, 9, 0),
                result_status=Status.lookup(Status.RESULT, "Passed"),
                actual_result="Fine",
            )
        db.session.remove()


# Retest a defect's fix (execution + result + defect status)


def retest_form(records, lookup_ids, result):
    return {
        "environment_id": records.environment,
        "execution_date": "2026-10-22T14:30",
        "status_id": lookup_ids.result[result],
        "actual_result": f"Retest {result}",
    }


def test_passing_retest_closes_the_defect(app, sign_in, records, lookup_ids):
    set_defect(app, records.defect, "Resolved", corrective_action="Fixed the check")
    before = counts(app)
    response = sign_in("Tester").post(
        f"/defects/{records.defect}/retest", data=retest_form(records, lookup_ids, "Passed"), follow_redirects=True
    )
    assert f"defect #{records.defect} was closed" in page_text(response)
    with database(app):
        defect = db.session.get(Defect, records.defect)
        assert defect.status.status_name == "Closed"
        assert defect.closed_date is not None
        assert "Retest passed on 2026-10-22 14:30" in defect.resolution_notes
        latest = db.session.execute(
            db.select(TestExecution).filter_by(test_case_id=records.test_case)
            .order_by(TestExecution.execution_id.desc())
        ).scalars().first()
        assert latest.result.status.status_name == "Passed"
    assert counts(app) == (before[0] + 1, before[1] + 1, before[2])


def test_failing_retest_reopens_the_defect(app, sign_in, records, lookup_ids):
    set_defect(app, records.defect, "Resolved", corrective_action="Fixed the check")
    sign_in("Tester").post(f"/defects/{records.defect}/retest", data=retest_form(records, lookup_ids, "Failed"))
    with database(app):
        defect = db.session.get(Defect, records.defect)
        assert defect.status.status_name == "Reopened"
        assert defect.resolved_date is None


def test_only_resolved_defects_can_be_retested(sign_in, records):
    response = sign_in("Tester").get(f"/defects/{records.defect}/retest", follow_redirects=True)
    assert "Only a Resolved defect can be retested." in page_text(response)


def test_retest_result_must_be_passed_or_failed(app, sign_in, records, lookup_ids):
    set_defect(app, records.defect, "Resolved", corrective_action="Fixed")
    response = sign_in("Tester").post(
        f"/defects/{records.defect}/retest", data=retest_form(records, lookup_ids, "Blocked")
    )
    assert "Not a valid choice." in page_text(response)


def test_developers_cannot_retest(app, sign_in, records):
    set_defect(app, records.defect, "Resolved", corrective_action="Fixed")
    assert sign_in("Developer").get(f"/defects/{records.defect}/retest").status_code == 403


def test_resolved_defect_shows_retest_button(app, sign_in, records):
    set_defect(app, records.defect, "Resolved", corrective_action="Fixed")
    assert "Retest fix" in page_text(sign_in("Tester").get(f"/defects/{records.defect}"))
    assert "Retest fix" not in page_text(sign_in("Developer").get(f"/defects/{records.defect}"))


# Hand over a Developer's defects (several defects + the account)


@pytest.fixture()
def handover(app, people, records):
    """The Developer has three defects (Assigned, In Progress, Resolved). A second Developer exists."""
    with database(app) as make:
        developer = db.session.get(User, people["Developer"].id)
        execution = db.session.get(TestExecution, records.execution)
        tester = db.session.get(User, people["Tester"].id)
        second = make.user("Developer")
        assigned = db.session.get(Defect, records.defect)
        assigned.assignee = developer
        apply_status(assigned, Status.lookup(Status.DEFECT, "Assigned"))
        in_progress = make.defect(execution, tester, "In Progress", assignee=developer)
        resolved = make.defect(execution, tester, "Resolved", assignee=developer)
        db.session.flush()
        ids = {
            "second": second.user_id,
            "assigned": assigned.defect_id,
            "in_progress": in_progress.defect_id,
            "resolved": resolved.defect_id,
        }
    return ids


def test_handover_moves_unresolved_defects_and_deactivates(app, sign_in, people, handover):
    developer = people["Developer"]
    admin = sign_in("Administrator")
    page = page_text(admin.get(f"/users/{developer.id}/handover"))
    assert f"#{handover['assigned']}" in page and f"#{handover['in_progress']}" in page

    response = admin.post(
        f"/users/{developer.id}/handover",
        data={"to_user_id": handover["second"], "deactivate": "y"},
        follow_redirects=True,
    )
    assert "2 defect(s) were handed over and the account was deactivated." in page_text(response)
    with database(app):
        for key in ("assigned", "in_progress"):
            defect = db.session.get(Defect, handover[key])
            assert defect.assigned_to == handover["second"]
            assert defect.status.status_name == "Assigned"
            assert defect.assigned_date is not None
        assert db.session.get(Defect, handover["resolved"]).assigned_to == developer.id
        assert db.session.get(User, developer.id).is_active is False


def test_handover_without_deactivating(app, sign_in, people, handover):
    sign_in("Administrator").post(f"/users/{people['Developer'].id}/handover", data={"to_user_id": handover["second"]})
    with database(app):
        assert db.session.get(User, people["Developer"].id).is_active is True
        assert db.session.get(Defect, handover["assigned"]).assigned_to == handover["second"]


def test_handover_cannot_choose_the_same_developer(sign_in, people, handover):
    developer = people["Developer"]
    response = sign_in("Administrator").post(f"/users/{developer.id}/handover", data={"to_user_id": developer.id})
    assert "Not a valid choice." in page_text(response)


def test_handover_needs_unresolved_defects(sign_in, people):
    response = sign_in("Administrator").get(f"/users/{people['Developer'].id}/handover", follow_redirects=True)
    assert "has no unresolved defects to hand over." in page_text(response)


def test_handover_to_an_inactive_developer_changes_nothing(app, people, handover):
    with database(app):
        db.session.get(User, handover["second"]).is_active = False
    with app.app_context():
        with pytest.raises(TransactionRefused, match="active Developer"):
            hand_over_defects(
                from_user=db.session.get(User, people["Developer"].id),
                to_user=db.session.get(User, handover["second"]),
            )
        db.session.remove()
    with database(app):
        assert db.session.get(Defect, handover["assigned"]).assigned_to == people["Developer"].id


@pytest.mark.parametrize("role", ["Test Manager", "Tester", "Developer"])
def test_only_administrators_can_hand_over(sign_in, people, handover, role):
    assert sign_in(role).get(f"/users/{people['Developer'].id}/handover").status_code == 403


def test_user_page_lists_a_developers_open_defects(sign_in, people, handover):
    text = page_text(sign_in("Administrator").get(f"/users/{people['Developer'].id}"))
    assert "Hand over to another Developer" in text
    assert f'/defects/{handover["in_progress"]}"' in text
    assert f'/defects/{handover["resolved"]}"' not in text
