from datetime import datetime

from app.models import (
    Defect,
    Project,
    ProjectAssignment,
    Status,
    TestCase,
    TestResult,
)
from app.models.user import load_user


def test_create_and_read_back_a_full_testing_record(session, make):
    tester = make.user("Tester")
    developer = make.user("Developer")
    project = make.project(creator=tester)
    project.assignments.append(ProjectAssignment(user=tester, responsibility="Lead tester"))
    environment = make.environment()
    test_case = make.test_case(project, tester)
    execution = make.execution(test_case, environment, tester)
    execution.result = TestResult(
        status=Status.lookup(Status.RESULT, "Failed"),
        actual_result="An error page was shown.",
    )
    defect = Defect(
        execution=execution,
        title="Sign-in fails",
        description="Signing in with a valid account shows an error page.",
        severity="Major",
        priority=make.priority("High"),
        status=Status.lookup(Status.DEFECT, "Assigned"),
        reporter=tester,
        assignee=developer,
        reported_date=datetime(2026, 10, 1, 9, 0),
        assigned_date=datetime(2026, 10, 1, 11, 0),
    )
    session.add(defect)
    session.commit()

    project_id, defect_id = project.project_id, defect.defect_id
    tester_id, case_code = tester.user_id, test_case.case_code
    environment_name = environment.environment_name
    session.expire_all()  # forget everything so the next reads come from MySQL

    saved_project = session.get(Project, project_id)
    assert saved_project.created_at is not None  # filled in by MySQL
    assert saved_project.assignments[0].user.user_id == tester_id

    saved_case = saved_project.test_cases[0]
    assert saved_case.case_code == case_code
    assert saved_case.priority.priority_name == "High"

    saved_execution = saved_case.executions[0]
    assert saved_execution.environment.environment_name == environment_name
    assert saved_execution.tester.user_id == tester_id
    assert saved_execution.result.status.status_name == "Failed"

    saved_defect = session.get(Defect, defect_id)
    assert saved_defect.execution.execution_id == saved_execution.execution_id
    assert saved_defect.reporter.user_id == tester_id
    assert saved_defect.assignee.role.role_name == "Developer"
    assert saved_defect in saved_defect.assignee.assigned_defects


def test_update_is_saved(session, make):
    tester = make.user("Tester")
    test_case = make.test_case(make.project(creator=tester), tester)
    session.commit()
    assert test_case.updated_at is None

    test_case.title = "Sign in with an email address"
    session.commit()
    test_case_id = test_case.test_case_id
    session.expire_all()

    saved = session.get(TestCase, test_case_id)
    assert saved.title == "Sign in with an email address"
    assert saved.updated_at is not None


def test_delete_is_saved(session, make):
    tester = make.user("Tester")
    execution = make.execution(
        make.test_case(make.project(creator=tester), tester), make.environment(), tester
    )
    make.result(execution, "Failed")
    session.flush()
    defect = Defect(
        execution=execution,
        title="Entered by mistake",
        description="This defect is deleted by the test.",
        severity="Minor",
        priority=make.priority("Low"),
        status=Status.lookup(Status.DEFECT, "Open"),
        reporter=tester,
    )
    session.add(defect)
    session.commit()
    defect_id = defect.defect_id

    session.delete(defect)
    session.commit()
    session.expire_all()
    assert session.get(Defect, defect_id) is None


def test_execution_history_is_kept(session, make):
    tester = make.user("Tester")
    environment = make.environment()
    test_case = make.test_case(make.project(creator=tester), tester)
    first = make.execution(test_case, environment, tester, when=datetime(2026, 10, 1, 9, 0))
    first.result = TestResult(status=Status.lookup(Status.RESULT, "Failed"), actual_result="Error")
    second = make.execution(test_case, environment, tester, when=datetime(2026, 10, 2, 9, 0))
    second.result = TestResult(status=Status.lookup(Status.RESULT, "Passed"), actual_result="OK")
    session.commit()
    test_case_id = test_case.test_case_id
    session.expire_all()

    saved = session.get(TestCase, test_case_id)
    assert [e.result.status.status_name for e in saved.executions] == ["Failed", "Passed"]


def test_passwords_are_stored_as_hashes(session, make):
    user = make.user("Administrator")
    session.commit()
    assert user.password_hash != "sample-password"
    assert user.check_password("sample-password")
    assert not user.check_password("wrong-password")
    assert user.is_active is True


def test_sign_in_loader_finds_the_user(session, make):
    user = make.user("Tester")
    session.commit()
    assert load_user(user.get_id()).user_id == user.user_id
