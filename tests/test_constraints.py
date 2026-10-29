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
