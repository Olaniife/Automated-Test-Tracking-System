"""The six reports: correct numbers from a known set of records, filters, validation, and CSV."""

import csv
import io

import pytest

from tests.helpers import ROLES, create_people, create_report_data, page_text, sign_in_as


@pytest.fixture(scope="module")
def data(app):
    people = create_people(app)
    data = create_report_data(app, people)
    data.clients = {role: sign_in_as(app, people[role]) for role in ROLES}
    return data


def export(data, slug, **filters):
    """Download a report as CSV (as a Test Manager) and return its rows as dictionaries."""
    response = data.clients["Test Manager"].get(f"/reports/{slug}/export", query_string=filters)
    assert response.status_code == 200, page_text(response)
    assert response.mimetype == "text/csv"
    return list(csv.DictReader(io.StringIO(page_text(response))))


def column(rows, name):
    return [row[name] for row in rows]


# 1. Failed Test Executions


def test_failed_tests_lists_every_failure_newest_first(data):
    rows = export(data, "failed-tests", project_id=data.project)
    runs = data.runs
    assert column(rows, "Execution") == [f"#{runs['b1']}", f"#{runs['a2']}", f"#{runs['a1']}"]
    assert column(rows, "Date") == ["2026-03-05 11:00", "2026-03-05 10:00", "2026-03-01 10:00"]
    assert column(rows, "Defects") == ["0", "2", "2"]
    assert column(rows, "Environment") == [data.env1_name, data.env2_name, data.env1_name]


@pytest.mark.parametrize(
    "filters, expected",
    [
        ({"environment_id": "env1"}, ["b1", "a1"]),
        ({"test_case_id": "A"}, ["a2", "a1"]),
        ({"date_from": "2026-03-05", "date_to": "2026-03-05"}, ["b1", "a2"]),
        ({"date_from": "2026-03-06"}, []),
    ],
)
def test_failed_tests_filters(data, filters, expected):
    values = {
        key: (getattr(data, value) if value in ("env1", "env2") else data.cases.get(value, value))
        for key, value in filters.items()
    }
    rows = export(data, "failed-tests", project_id=data.project, **values)
    assert column(rows, "Execution") == [f"#{data.runs[name]}" for name in expected]


def test_failed_tests_page_shows_the_summary(data):
    text = page_text(data.clients["Tester"].get("/reports/failed-tests", query_string={"project_id": data.project}))
    assert "Failed executions" in text
    assert "Failures without a defect" in text
    assert f"#{data.runs['a1']}" in text


# 2. Unresolved Defects


def test_unresolved_defects_lists_open_work_most_severe_first(data):
    rows = export(data, "unresolved-defects", project_id=data.project)
    assert column(rows, "Defect") == [f"#{data.defects['d1']}", f"#{data.defects['d2']}"]
    assert column(rows, "Severity") == ["Critical", "Major"]
    assert column(rows, "Status") == ["Assigned", "Open"]
    assert rows[1]["Assigned to"] == "Not assigned"


@pytest.mark.parametrize(
    "filters, expected",
    [
        ({"severity": "Major"}, ["d2"]),
        ({"assigned_to": "developer"}, ["d1"]),
        ({"environment_id": "env1"}, ["d1"]),
        ({"date_from": "2026-03-02"}, ["d2"]),
    ],
)
def test_unresolved_defects_filters(data, filters, expected):
    values = {key: getattr(data, value, value) for key, value in filters.items()}
    rows = export(data, "unresolved-defects", project_id=data.project, **values)
    assert column(rows, "Defect") == [f"#{data.defects[name]}" for name in expected]


def test_csv_values_cannot_run_as_spreadsheet_formulas(data):
    rows = export(data, "unresolved-defects", project_id=data.project, severity="Major")
    assert rows[0]["Title"] == "'=SUM(1,1) report check"


# 3. Repeated Test Failures


def test_repeated_failures_finds_test_cases_that_failed_more_than_once(data):
    rows = export(data, "repeated-failures", project_id=data.project)
    assert len(rows) == 1
    row = rows[0]
    assert row["Test case"].startswith(data.codes["A"])
    assert (row["Failures"], row["Runs"], row["Failure rate"]) == ("2", "3", "66.7")
    assert row["Last failure"] == "2026-03-05 10:00"
    assert row["Latest result"] == "Passed"


@pytest.mark.parametrize(
    "filters, expected_count",
    [
        ({"min_failures": 3}, 0),
        ({"environment_id": "env1"}, 0),
        ({"date_to": "2026-03-05"}, 1),
    ],
)
def test_repeated_failures_filters(data, filters, expected_count):
    values = {key: getattr(data, value) if value == "env1" else value for key, value in filters.items()}
    assert len(export(data, "repeated-failures", project_id=data.project, **values)) == expected_count


# 4. Test Execution History


def test_execution_history_lists_every_run(data):
    rows = export(data, "execution-history", project_id=data.project)
    assert len(rows) == 7
    results = column(rows, "Result")
    assert sorted(results) == sorted(["Failed", "Failed", "Passed", "Failed", "Passed", "Blocked", "Not recorded"])
    assert rows[0]["Execution"] == f"#{data.runs['b2']}"  # newest first


def test_execution_history_summary(data):
    text = page_text(data.clients["Developer"].get("/reports/execution-history",
                                                   query_string={"project_id": data.project}))
    for label in ("Executions", "Passed", "Failed", "Blocked", "Skipped", "Not recorded"):
        assert label in text


@pytest.mark.parametrize(
    "filters, expected",
    [
        ({"date_from": "2026-03-07", "date_to": "2026-03-08"}, {"c1", "c2"}),
        ({"test_case_id": "C"}, {"c1", "c2"}),
        ({"environment_id": "env2"}, {"a2", "b2", "c2"}),
    ],
)
def test_execution_history_filters(data, filters, expected):
    values = {
        key: getattr(data, value) if value in ("env1", "env2") else data.cases.get(value, value)
        for key, value in filters.items()
    }
    rows = export(data, "execution-history", project_id=data.project, **values)
    assert set(column(rows, "Execution")) == {f"#{data.runs[name]}" for name in expected}


def test_execution_history_result_filter(app, data):
    with app.app_context():
        from app.models import Status

        failed = Status.lookup(Status.RESULT, "Failed").status_id
    rows = export(data, "execution-history", project_id=data.project, result_status_id=failed)
    assert set(column(rows, "Execution")) == {f"#{data.runs[name]}" for name in ("a1", "a2", "b1")}


# 5. Test Results by Environment


def test_results_by_environment_counts_and_pass_rates(data):
    rows = export(data, "results-by-environment", project_id=data.project)
    assert column(rows, "Environment") == [data.env1_name, data.env2_name]
    first, second = rows
    assert [first[key] for key in ("Runs", "Passed", "Failed", "Blocked", "Skipped", "Not recorded")] == [
        "4", "1", "2", "1", "0", "0"
    ]
    assert first["Pass rate"] == "25.0"
    assert [second[key] for key in ("Runs", "Passed", "Failed", "Blocked", "Skipped", "Not recorded")] == [
        "3", "1", "1", "0", "0", "1"
    ]
    assert second["Pass rate"] == "50.0"  # the run without a result is not counted


def test_results_by_environment_overall_pass_rate(data):
    text = page_text(data.clients["Tester"].get("/reports/results-by-environment",
                                                query_string={"project_id": data.project}))
    assert "Overall pass rate" in text
    assert "33.3%" in text


# 6. Overall Project Testing Status


def test_project_status_summarises_each_project(data):
    rows = {row["Project"]: row for row in export(data, "project-status")}
    project = rows[data.project_name]
    assert {key: project[key] for key in project if key not in ("Project", "Last run")} == {
        "Status": "Active",
        "Team": "2",
        "Test cases": "5",
        "Active": "4",
        "Active, never run": "1",
        "Runs": "7",
        "Passed": "2",
        "Failed": "3",
        "Pass rate": "33.3",
        "Unresolved defects": "2",
        "Critical": "1",
    }
    assert project["Last run"] == "2026-03-10 11:00"

    other = rows[data.other_project_name]
    assert (other["Status"], other["Runs"], other["Active, never run"], other["Pass rate"]) == (
        "On Hold", "0", "1", ""
    )


def test_project_status_filter_by_status(app, data):
    with app.app_context():
        from app.models import Status

        on_hold = Status.lookup(Status.PROJECT, "On Hold").status_id
    rows = export(data, "project-status", project_status_id=on_hold)
    names = column(rows, "Project")
    assert data.other_project_name in names
    assert data.project_name not in names


# Validation, permissions, and pages


@pytest.mark.parametrize(
    "slug, filters, message",
    [
        ("failed-tests", {"date_from": "2026-03-10", "date_to": "2026-03-01"}, "The end date cannot be before the start date."),
        ("repeated-failures", {"min_failures": "1"}, "Enter a number from 2 to 100."),
        ("execution-history", {"project_id": "abc"}, "Invalid Choice: could not coerce."),
        ("execution-history", {"date_from": "March 1"}, "Not a valid date value."),
    ],
)
def test_invalid_filters_are_explained_and_the_report_is_not_run(data, slug, filters, message):
    response = data.clients["Test Manager"].get(f"/reports/{slug}", query_string=filters)
    text = page_text(response)
    assert response.status_code == 200
    assert message in text
    assert "Please correct the filters" in text
    assert 'id="report-table"' not in text
    export_response = data.clients["Test Manager"].get(f"/reports/{slug}/export", query_string=filters)
    assert export_response.status_code == 400


def test_unknown_report_is_not_found(data):
    assert data.clients["Tester"].get("/reports/no-such-report").status_code == 404


def test_download_button_only_for_roles_that_generate_reports(data):
    url = "/reports/failed-tests"
    assert "Download CSV" in page_text(data.clients["Test Manager"].get(url))
    assert "Download CSV" in page_text(data.clients["Administrator"].get(url))
    assert "Download CSV" not in page_text(data.clients["Tester"].get(url))
    assert "Download CSV" not in page_text(data.clients["Developer"].get(url))


def test_report_menu_lists_all_six_reports(data):
    text = page_text(data.clients["Developer"].get("/reports/"))
    for title in (
        "Failed Test Executions",
        "Unresolved Defects",
        "Repeated Test Failures",
        "Test Execution History",
        "Test Results by Environment",
        "Overall Project Testing Status",
    ):
        assert title in text


def test_csv_file_name_and_headings(data):
    response = data.clients["Administrator"].get("/reports/project-status/export")
    assert response.headers["Content-Disposition"].startswith('attachment; filename="project-status-')
    first_line = page_text(response).splitlines()[0]
    assert first_line.startswith("Project,Status,Team,Test cases")
