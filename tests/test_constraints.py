"""Checks that MySQL rejects invalid data and protects records that have history."""

from datetime import date

import pytest
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError, OperationalError

from app.models import Defect, ProjectAssignment, Status, TestExecution, TestResult

# MySQL reports CHECK constraint failures (error 3819) differently from key and
# NOT NULL failures, so code that saves records must handle both error types.
REJECTED = (IntegrityError, OperationalError)


def test_duplicate_username_is_rejected(session, make):
    first = make.user("Tester")
    session.commit()
    make.user("Tester", username=first.username)
    with pytest.raises(IntegrityError):
        session.commit()


def test_project_cannot_end_before_it_starts(session, make):
    make.project(
        creator=make.user("Test Manager"),
        start_date=date(2026, 9, 10),
        end_date=date(2026, 9, 1),
    )
    with pytest.raises(REJECTED):
        session.commit()


def test_invalid_severity_is_rejected(session, make):
    tester = make.user("Tester")
    execution = make.execution(
        make.test_case(make.project(creator=tester), tester), make.environment(), tester
    )
    make.result(execution, "Failed")
    session.flush()
    session.add(
        Defect(
            execution=execution,
            title="Bad severity",
            description="Uses a severity that is not allowed.",
            severity="Huge",
            priority=make.priority("High"),
            status=Status.lookup(Status.DEFECT, "Open"),
            reporter=tester,
        )
    )
    with pytest.raises(REJECTED):
        session.commit()


def test_invalid_status_category_is_rejected(session):
    session.add(Status(category="BOGUS", status_name="Unknown"))
    with pytest.raises(REJECTED):
        session.commit()


def test_second_result_for_one_execution_is_rejected(session, make):
    tester = make.user("Tester")
    execution = make.execution(
        make.test_case(make.project(creator=tester), tester), make.environment(), tester
    )
    execution.result = TestResult(status=Status.lookup(Status.RESULT, "Passed"), actual_result="OK")
    session.commit()

    session.add(
        TestResult(
            execution_id=execution.execution_id,
            status=Status.lookup(Status.RESULT, "Failed"),
            actual_result="Second result",
        )
    )
    with pytest.raises(IntegrityError):
        session.commit()


def test_execution_needs_an_existing_environment(session, make):
    tester = make.user("Tester")
    test_case = make.test_case(make.project(creator=tester), tester)
    session.commit()
    session.add(
        TestExecution(
            test_case_id=test_case.test_case_id,
            environment_id=999999,
            executed_by=tester.user_id,
            execution_date=date(2026, 10, 1),
        )
    )
    with pytest.raises(IntegrityError):
        session.commit()


def test_test_case_with_executions_cannot_be_deleted(session, make):
    tester = make.user("Tester")
    test_case = make.test_case(make.project(creator=tester), tester)
    make.execution(test_case, make.environment(), tester)
    session.commit()

    session.delete(test_case)
    with pytest.raises(IntegrityError):
        session.commit()


def test_user_with_history_cannot_be_deleted(session, make):
    tester = make.user("Tester")
    make.test_case(make.project(creator=tester), tester)
    session.commit()

    session.delete(tester)
    with pytest.raises(IntegrityError):
        session.commit()


def test_deleting_a_project_removes_its_member_assignments(session, make):
    manager = make.user("Test Manager")
    project = make.project(creator=manager)
    project.assignments.append(ProjectAssignment(user=manager, responsibility="Coordinator"))
    session.commit()
    project_id = project.project_id
    session.expunge_all()

    session.execute(text("DELETE FROM projects WHERE project_id = :id"), {"id": project_id})
    session.commit()
    remaining = session.execute(
        text("SELECT COUNT(*) FROM project_assignments WHERE project_id = :id"),
        {"id": project_id},
    ).scalar()
    assert remaining == 0


# ---- DEF-002: a defect may only belong to an execution whose result is Failed ----------


def failed_and_other_executions(make, other_result):
    """One Failed execution, plus a second execution with `other_result` (None means no result yet)."""
    tester = make.user("Tester")
    test_case = make.test_case(make.project(creator=tester), tester)
    environment = make.environment()
    failed = make.execution(test_case, environment, tester)
    make.result(failed, "Failed")
    other = make.execution(test_case, environment, tester)
    if other_result:
        make.result(other, other_result)
    return tester, failed, other


def test_defect_is_accepted_for_a_failed_execution(session, make):
    tester, failed, _ = failed_and_other_executions(make, "Passed")
    session.flush()
    defect = make.defect(failed, tester)
    session.commit()
    assert defect.defect_id is not None


@pytest.mark.parametrize("other_result", ["Passed", "Blocked", "Skipped", None])
def test_defect_is_rejected_for_an_execution_that_did_not_fail(session, make, other_result):
    tester, _, other = failed_and_other_executions(make, other_result)
    session.flush()
    make.defect(other, tester)
    with pytest.raises(REJECTED, match="Failed result"):
        session.commit()


def test_defect_cannot_be_moved_to_an_execution_that_did_not_fail(session, make):
    tester, failed, other = failed_and_other_executions(make, "Passed")
    session.flush()
    defect = make.defect(failed, tester)
    session.commit()
    defect.execution = other
    with pytest.raises(REJECTED, match="Failed result"):
        session.commit()


def test_defect_can_be_moved_to_another_failed_execution(session, make):
    tester, failed, other = failed_and_other_executions(make, "Failed")
    session.flush()
    defect = make.defect(failed, tester)
    session.commit()
    defect.execution = other
    session.commit()
    assert defect.execution_id == other.execution_id


def test_result_with_defects_cannot_be_changed_to_passed(session, make):
    tester, failed, _ = failed_and_other_executions(make, None)
    session.flush()
    make.defect(failed, tester)
    session.commit()
    failed.result.status = Status.lookup(Status.RESULT, "Passed")
    with pytest.raises(REJECTED, match="must stay a Failed result"):
        session.commit()


def test_result_with_defects_cannot_be_deleted(session, make):
    tester, failed, _ = failed_and_other_executions(make, None)
    session.flush()
    make.defect(failed, tester)
    session.commit()
    with pytest.raises(REJECTED):
        session.execute(text("DELETE FROM test_results WHERE execution_id = :id"), {"id": failed.execution_id})
        session.commit()


def test_result_without_defects_can_still_change(session, make):
    _, failed, _ = failed_and_other_executions(make, None)
    session.flush()
    failed.result.status = Status.lookup(Status.RESULT, "Passed")
    session.commit()
    assert failed.result.status.status_name == "Passed"
