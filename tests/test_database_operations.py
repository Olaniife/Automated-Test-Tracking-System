"""Checks Sprint 3 database indexes and stored procedures."""

from sqlalchemy import text


def test_project_summary_procedure(session, make):
    manager = make.user("Test Manager")
    project = make.project(creator=manager)
    tester = make.user("Tester")
    test_case = make.test_case(project, tester)
    execution = make.execution(test_case, make.environment(), tester)
    execution.result = make.result(execution, "Passed")
    session.commit()

    row = session.execute(
        text("CALL sp_get_project_summary(:project_id)"),
        {"project_id": project.project_id},
    ).mappings().one()

    assert row["project_id"] == project.project_id
    assert row["test_case_count"] == 1
    assert row["execution_count"] == 1
    assert row["passed_count"] == 1


def test_failed_executions_procedure(session, make):
    tester = make.user("Tester")
    project = make.project(creator=make.user("Test Manager"))
    test_case = make.test_case(project, tester)
    execution = make.execution(test_case, make.environment(), tester)
    execution.result = make.result(execution, "Failed")
    session.commit()

    rows = session.execute(
        text("CALL sp_get_failed_executions(:project_id)"),
        {"project_id": project.project_id},
    ).mappings().all()

    assert len(rows) == 1
    assert rows[0]["execution_id"] == execution.execution_id


def test_deactivate_environment_procedure(session, make):
    environment = make.environment()
    session.commit()
    environment_id = environment.environment_id

    session.execute(
        text("CALL sp_deactivate_environment(:environment_id)"),
        {"environment_id": environment_id},
    )
    session.commit()

    is_active = session.execute(
        text("SELECT is_active FROM test_environments WHERE environment_id = :environment_id"),
        {"environment_id": environment_id},
    ).scalar_one()
    assert not is_active
