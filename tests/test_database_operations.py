"""Checks Sprint 3 and Sprint 5 database operations."""

from sqlalchemy import text


def test_project_summary_procedure(session, make):
    project = make.project(creator=make.user("Test Manager"))
    tester = make.user("Tester")
    test_case = make.test_case(project, tester)
    execution = make.execution(test_case, make.environment(), tester)
    execution.result = make.result(execution, "Passed")
    session.commit()

    row = session.execute(
        text("CALL sp_get_project_summary(:project_id)"),
        {"project_id": project.project_id},
    ).mappings().one()

    assert row["test_case_count"] == 1
    assert row["execution_count"] == 1
    assert row["passed_count"] == 1


def test_failed_executions_procedure_and_view(session, make):
    project = make.project(creator=make.user("Test Manager"))
    tester = make.user("Tester")
    test_case = make.test_case(project, tester)
    execution = make.execution(test_case, make.environment(), tester)
    execution.result = make.result(execution, "Failed")
    session.commit()

    procedure_rows = session.execute(
        text("CALL sp_get_failed_executions(:project_id)"),
        {"project_id": project.project_id},
    ).mappings().all()
    view_rows = session.execute(
        text("SELECT * FROM vw_failed_executions WHERE project_id = :project_id"),
        {"project_id": project.project_id},
    ).mappings().all()

    assert len(procedure_rows) == 1
    assert len(view_rows) == 1
    assert view_rows[0]["execution_id"] == execution.execution_id


def test_project_summary_view(session, make):
    project = make.project(creator=make.user("Test Manager"))
    session.commit()

    row = session.execute(
        text("SELECT * FROM vw_project_execution_summary WHERE project_id = :project_id"),
        {"project_id": project.project_id},
    ).mappings().one()

    assert row["project_name"] == project.project_name
    assert row["test_case_count"] == 0


def test_unresolved_defects_procedure(session, make):
    project = make.project(creator=make.user("Test Manager"))
    tester = make.user("Tester")
    test_case = make.test_case(project, tester)
    execution = make.execution(test_case, make.environment(), tester)
    execution.result = make.result(execution, "Failed")
    defect = make.defect(execution, tester)
    session.commit()

    rows = session.execute(
        text("CALL sp_get_unresolved_defects(:project_id)"),
        {"project_id": project.project_id},
    ).mappings().all()

    assert len(rows) == 1
    assert rows[0]["defect_id"] == defect.defect_id
