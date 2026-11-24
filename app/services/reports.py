"""The six approved reports (FR-13).

Each report is a function that takes the chosen filters and returns a ReportResult:
the column headings, the rows, and a few summary numbers. The same result is shown as
a web page and saved as a CSV file, so both always contain the same information.
"""

from dataclasses import dataclass, field
from datetime import date, datetime, timedelta

from flask import url_for
from sqlalchemy import and_, case, func

from app.extensions import db
from app.models import (
    Defect,
    Priority,
    Project,
    ProjectAssignment,
    Status,
    TestCase,
    TestEnvironment,
    TestExecution,
    TestResult,
    User,
)

RESOLVED_STATUSES = ("Resolved", "Closed")
SEVERITY_ORDER = ("Critical", "Major", "Minor", "Trivial")
RESULT_NAMES = ("Passed", "Failed", "Blocked", "Skipped")
ROW_LIMIT = 1000


@dataclass
class Column:
    key: str
    label: str
    kind: str = "text"  # text, number, percent, date, datetime, status, severity, link


@dataclass
class ReportFilters:
    project_id: int | None = None
    test_case_id: int | None = None
    environment_id: int | None = None
    result_status_id: int | None = None
    project_status_id: int | None = None
    severity: str | None = None
    assigned_to: int | None = None
    tester_id: int | None = None
    date_from: date | None = None
    date_to: date | None = None
    min_failures: int = 2


@dataclass
class ReportResult:
    columns: list
    rows: list
    summary: list = field(default_factory=list)
    truncated: bool = False


@dataclass
class Report:
    slug: str
    title: str
    description: str
    filters: tuple
    build: object


def link(text, endpoint, **values):
    return {"text": text, "url": url_for(endpoint, **values)}


def percent(part, whole):
    """Part of whole as a percentage with one decimal place, or None when whole is 0."""
    return round(100 * part / whole, 1) if whole else None


def as_int(value):
    return int(value or 0)


def date_range(column, filters):
    """Conditions for a date or datetime column. The end date includes the whole day."""
    conditions = []
    if filters.date_from:
        conditions.append(column >= datetime.combine(filters.date_from, datetime.min.time()))
    if filters.date_to:
        end = datetime.combine(filters.date_to + timedelta(days=1), datetime.min.time())
        conditions.append(column < end)
    return conditions


def limited(query):
    rows = db.session.execute(query.limit(ROW_LIMIT + 1)).all()
    return rows[:ROW_LIMIT], len(rows) > ROW_LIMIT


def execution_conditions(filters):
    """Filters shared by the reports that look at test executions."""
    conditions = date_range(TestExecution.execution_date, filters)
    if filters.project_id:
        conditions.append(TestCase.project_id == filters.project_id)
    if filters.test_case_id:
        conditions.append(TestExecution.test_case_id == filters.test_case_id)
    if filters.environment_id:
        conditions.append(TestExecution.environment_id == filters.environment_id)
    if filters.tester_id:
        conditions.append(TestExecution.executed_by == filters.tester_id)
    return conditions


def defect_counts(execution_ids):
    if not execution_ids:
        return {}
    return dict(
        db.session.execute(
            db.select(Defect.execution_id, func.count(Defect.defect_id))
            .where(Defect.execution_id.in_(execution_ids))
            .group_by(Defect.execution_id)
        ).all()
    )


def test_case_link(test_case):
    return link(
        f"{test_case.case_code}: {test_case.title}",
        "test_cases.test_case_detail",
        test_case_id=test_case.test_case_id,
    )


# 1. Failed Test Executions ----------------------------------------------------------


def failed_tests(filters):
    query = (
        db.select(TestExecution, TestResult)
        .join(TestExecution.result)
        .join(TestResult.status)
        .join(TestExecution.test_case)
        .where(Status.status_name == "Failed", *execution_conditions(filters))
        .order_by(TestExecution.execution_date.desc(), TestExecution.execution_id.desc())
    )
    found, truncated = limited(query)
    defects = defect_counts([execution.execution_id for execution, _ in found])
    rows = [
        {
            "execution": link(f"#{execution.execution_id}", "executions.execution_detail",
                              execution_id=execution.execution_id),
            "date": execution.execution_date,
            "project": execution.test_case.project.project_name,
            "test_case": test_case_link(execution.test_case),
            "environment": execution.environment.environment_name,
            "tester": execution.tester.full_name,
            "actual_result": result.actual_result,
            "defects": defects.get(execution.execution_id, 0),
        }
        for execution, result in found
    ]
    return ReportResult(
        columns=[
            Column("execution", "Execution", "link"),
            Column("date", "Date", "datetime"),
            Column("project", "Project"),
            Column("test_case", "Test case", "link"),
            Column("environment", "Environment"),
            Column("tester", "Tester"),
            Column("actual_result", "Actual result"),
            Column("defects", "Defects", "number"),
        ],
        rows=rows,
        summary=[
            ("Failed executions", len(rows)),
            ("Test cases affected", len({row["test_case"]["url"] for row in rows})),
            ("Failures without a defect", sum(1 for row in rows if row["defects"] == 0)),
        ],
        truncated=truncated,
    )


# 2. Unresolved Defects --------------------------------------------------------------


def unresolved_defects(filters):
    severity_rank = case(
        {name: rank for rank, name in enumerate(SEVERITY_ORDER)}, value=Defect.severity, else_=99
    )
    conditions = [Status.status_name.not_in(RESOLVED_STATUSES)]
    conditions += date_range(Defect.reported_date, filters)
    if filters.project_id:
        conditions.append(TestCase.project_id == filters.project_id)
    if filters.environment_id:
        conditions.append(TestExecution.environment_id == filters.environment_id)
    if filters.severity:
        conditions.append(Defect.severity == filters.severity)
    if filters.assigned_to:
        conditions.append(Defect.assigned_to == filters.assigned_to)
    query = (
        db.select(Defect)
        .join(Defect.status)
        .join(Defect.priority)
        .join(Defect.execution)
        .join(TestExecution.test_case)
        .where(*conditions)
        .order_by(severity_rank, Priority.sort_order.desc(), Defect.reported_date, Defect.defect_id)
    )
    found, truncated = limited(query)
    today = date.today()
    rows = []
    for (defect,) in found:
        rows.append(
            {
                "defect": link(f"#{defect.defect_id}", "defects.defect_detail", defect_id=defect.defect_id),
                "title": defect.title,
                "project": defect.execution.test_case.project.project_name,
                "severity": defect.severity,
                "priority": defect.priority.priority_name,
                "status": defect.status.status_name,
                "assigned_to": defect.assignee.full_name if defect.assignee else "Not assigned",
                "reported": defect.reported_date,
                "days_open": (today - defect.reported_date.date()).days,
            }
        )
    return ReportResult(
        columns=[
            Column("defect", "Defect", "link"),
            Column("title", "Title"),
            Column("project", "Project"),
            Column("severity", "Severity", "severity"),
            Column("priority", "Priority"),
            Column("status", "Status", "status"),
            Column("assigned_to", "Assigned to"),
            Column("reported", "Reported", "date"),
            Column("days_open", "Days open", "number"),
        ],
        rows=rows,
        summary=[
            ("Unresolved defects", len(rows)),
            ("Critical", sum(1 for row in rows if row["severity"] == "Critical")),
            ("Not assigned", sum(1 for row in rows if row["assigned_to"] == "Not assigned")),
            ("Oldest (days open)", max((row["days_open"] for row in rows), default=0)),
        ],
        truncated=truncated,
    )


# 3. Repeated Test Failures ----------------------------------------------------------


def repeated_failures(filters):
    is_failed = Status.status_name == "Failed"
    failures = func.sum(case((is_failed, 1), else_=0))
    query = (
        db.select(
            TestCase.test_case_id,
            failures.label("failures"),
            func.count(TestExecution.execution_id).label("runs"),
            func.count(TestResult.result_id).label("recorded"),
            func.max(case((is_failed, TestExecution.execution_date))).label("last_failure"),
        )
        .select_from(TestCase)
        .join(TestExecution, TestExecution.test_case_id == TestCase.test_case_id)
        .outerjoin(TestResult, TestResult.execution_id == TestExecution.execution_id)
        .outerjoin(Status, Status.status_id == TestResult.status_id)
        .where(*execution_conditions(filters))
        .group_by(TestCase.test_case_id)
        .having(failures >= filters.min_failures)
        .order_by(failures.desc(), func.max(case((is_failed, TestExecution.execution_date))).desc())
    )
    found, truncated = limited(query)
    test_cases = {
        test_case.test_case_id: test_case
        for test_case in db.session.execute(
            db.select(TestCase).where(TestCase.test_case_id.in_([row.test_case_id for row in found]))
        ).scalars()
    }
    rows = []
    for row in found:
        test_case = test_cases[row.test_case_id]
        latest = db.session.execute(
            db.select(TestExecution)
            .join(TestExecution.test_case)
            .where(TestExecution.test_case_id == row.test_case_id, *execution_conditions(filters))
            .order_by(TestExecution.execution_date.desc(), TestExecution.execution_id.desc())
            .limit(1)
        ).scalar_one()
        rows.append(
            {
                "project": test_case.project.project_name,
                "test_case": test_case_link(test_case),
                "failures": as_int(row.failures),
                "runs": as_int(row.runs),
                "failure_rate": percent(as_int(row.failures), as_int(row.recorded)),
                "last_failure": row.last_failure,
                "latest_result": latest.result.status.status_name if latest.result else "Not recorded",
            }
        )
    return ReportResult(
        columns=[
            Column("project", "Project"),
            Column("test_case", "Test case", "link"),
            Column("failures", "Failures", "number"),
            Column("runs", "Runs", "number"),
            Column("failure_rate", "Failure rate", "percent"),
            Column("last_failure", "Last failure", "datetime"),
            Column("latest_result", "Latest result", "status"),
        ],
        rows=rows,
        summary=[
            ("Test cases failing repeatedly", len(rows)),
            ("Total failures", sum(row["failures"] for row in rows)),
            ("Still failing (latest run Failed)", sum(1 for row in rows if row["latest_result"] == "Failed")),
        ],
        truncated=truncated,
    )


# 4. Test Execution History ----------------------------------------------------------


def execution_history(filters):
    conditions = execution_conditions(filters)
    if filters.result_status_id:
        conditions.append(TestResult.status_id == filters.result_status_id)
    query = (
        db.select(TestExecution)
        .join(TestExecution.test_case)
        .outerjoin(TestExecution.result)
        .where(*conditions)
        .order_by(TestExecution.execution_date.desc(), TestExecution.execution_id.desc())
    )
    found, truncated = limited(query)
    executions = [execution for (execution,) in found]
    defects = defect_counts([execution.execution_id for execution in executions])
    rows = [
        {
            "execution": link(f"#{execution.execution_id}", "executions.execution_detail",
                              execution_id=execution.execution_id),
            "date": execution.execution_date,
            "project": execution.test_case.project.project_name,
            "test_case": test_case_link(execution.test_case),
            "environment": execution.environment.environment_name,
            "tester": execution.tester.full_name,
            "result": execution.result.status.status_name if execution.result else "Not recorded",
            "defects": defects.get(execution.execution_id, 0),
        }
        for execution in executions
    ]
    counts = {name: sum(1 for row in rows if row["result"] == name) for name in RESULT_NAMES}
    return ReportResult(
        columns=[
            Column("execution", "Execution", "link"),
            Column("date", "Date", "datetime"),
            Column("project", "Project"),
            Column("test_case", "Test case", "link"),
            Column("environment", "Environment"),
            Column("tester", "Tester"),
            Column("result", "Result", "status"),
            Column("defects", "Defects", "number"),
        ],
        rows=rows,
        summary=[("Executions", len(rows))]
        + [(name, counts[name]) for name in RESULT_NAMES]
        + [("Not recorded", sum(1 for row in rows if row["result"] == "Not recorded"))],
        truncated=truncated,
    )


# 5. Test Results by Environment -----------------------------------------------------


def result_count(name):
    return func.sum(case((Status.status_name == name, 1), else_=0))


def results_by_environment(filters):
    query = (
        db.select(
            TestEnvironment,
            func.count(TestExecution.execution_id).label("runs"),
            func.count(TestResult.result_id).label("recorded"),
            *[result_count(name).label(name.lower()) for name in RESULT_NAMES],
        )
        .select_from(TestEnvironment)
        .join(TestExecution, TestExecution.environment_id == TestEnvironment.environment_id)
        .join(TestCase, TestCase.test_case_id == TestExecution.test_case_id)
        .outerjoin(TestResult, TestResult.execution_id == TestExecution.execution_id)
        .outerjoin(Status, Status.status_id == TestResult.status_id)
        .where(*execution_conditions(filters))
        .group_by(TestEnvironment.environment_id)
        .order_by(TestEnvironment.environment_name)
    )
    found, truncated = limited(query)
    rows = []
    for row in found:
        environment = row[0]
        runs, recorded = as_int(row.runs), as_int(row.recorded)
        values = {name.lower(): as_int(getattr(row, name.lower())) for name in RESULT_NAMES}
        rows.append(
            {
                "environment": environment.environment_name,
                "operating_system": environment.operating_system,
                "browser": environment.browser or "",
                "runs": runs,
                **values,
                "not_recorded": runs - recorded,
                "pass_rate": percent(values["passed"], recorded),
            }
        )
    total_recorded = sum(row["runs"] - row["not_recorded"] for row in rows)
    return ReportResult(
        columns=[
            Column("environment", "Environment"),
            Column("operating_system", "Operating system"),
            Column("browser", "Browser"),
            Column("runs", "Runs", "number"),
            Column("passed", "Passed", "number"),
            Column("failed", "Failed", "number"),
            Column("blocked", "Blocked", "number"),
            Column("skipped", "Skipped", "number"),
            Column("not_recorded", "Not recorded", "number"),
            Column("pass_rate", "Pass rate", "percent"),
        ],
        rows=rows,
        summary=[
            ("Environments", len(rows)),
            ("Runs", sum(row["runs"] for row in rows)),
            ("Overall pass rate", percent(sum(row["passed"] for row in rows), total_recorded)),
        ],
        truncated=truncated,
    )


# 6. Overall Project Testing Status --------------------------------------------------


def grouped(query):
    """Run a query whose first column is project_id and return {project_id: row}."""
    return {row[0]: row for row in db.session.execute(query).all()}


def project_status(filters):
    conditions = []
    if filters.project_id:
        conditions.append(Project.project_id == filters.project_id)
    if filters.project_status_id:
        conditions.append(Project.status_id == filters.project_status_id)
    projects, truncated = limited(db.select(Project).where(*conditions).order_by(Project.project_name))
    projects = [project for (project,) in projects]

    is_active_case = case((Status.status_name == "Active", 1), else_=0)
    cases = grouped(
        db.select(TestCase.project_id, func.count(TestCase.test_case_id), func.sum(is_active_case))
        .select_from(TestCase)
        .join(TestCase.status)
        .group_by(TestCase.project_id)
    )
    runs = grouped(
        db.select(
            TestCase.project_id,
            func.count(TestExecution.execution_id),
            func.count(TestResult.result_id),
            result_count("Passed"),
            result_count("Failed"),
            func.max(TestExecution.execution_date),
        )
        .select_from(TestCase)
        .join(TestExecution, TestExecution.test_case_id == TestCase.test_case_id)
        .outerjoin(TestResult, TestResult.execution_id == TestExecution.execution_id)
        .outerjoin(Status, Status.status_id == TestResult.status_id)
        .group_by(TestCase.project_id)
    )
    never_run = grouped(
        db.select(TestCase.project_id, func.count(TestCase.test_case_id))
        .select_from(TestCase)
        .join(TestCase.status)
        .outerjoin(TestExecution, TestExecution.test_case_id == TestCase.test_case_id)
        .where(Status.status_name == "Active", TestExecution.execution_id.is_(None))
        .group_by(TestCase.project_id)
    )
    open_defects = grouped(
        db.select(
            TestCase.project_id,
            func.count(Defect.defect_id),
            func.sum(case((Defect.severity == "Critical", 1), else_=0)),
        )
        .select_from(Defect)
        .join(Defect.status)
        .join(Defect.execution)
        .join(TestExecution.test_case)
        .where(Status.status_name.not_in(RESOLVED_STATUSES))
        .group_by(TestCase.project_id)
    )
    team = grouped(
        db.select(ProjectAssignment.project_id, func.count(ProjectAssignment.user_id)).group_by(
            ProjectAssignment.project_id
        )
    )

    rows = []
    for project in projects:
        pid = project.project_id
        case_row, run_row = cases.get(pid), runs.get(pid)
        recorded = as_int(run_row[2]) if run_row else 0
        passed = as_int(run_row[3]) if run_row else 0
        rows.append(
            {
                "project": link(project.project_name, "projects.project_detail", project_id=pid),
                "status": project.status.status_name,
                "team": as_int(team[pid][1]) if pid in team else 0,
                "test_cases": as_int(case_row[1]) if case_row else 0,
                "active_cases": as_int(case_row[2]) if case_row else 0,
                "never_run": as_int(never_run[pid][1]) if pid in never_run else 0,
                "runs": as_int(run_row[1]) if run_row else 0,
                "passed": passed,
                "failed": as_int(run_row[4]) if run_row else 0,
                "pass_rate": percent(passed, recorded),
                "open_defects": as_int(open_defects[pid][1]) if pid in open_defects else 0,
                "critical": as_int(open_defects[pid][2]) if pid in open_defects else 0,
                "last_run": run_row[5] if run_row else None,
            }
        )
    return ReportResult(
        columns=[
            Column("project", "Project", "link"),
            Column("status", "Status", "status"),
            Column("team", "Team", "number"),
            Column("test_cases", "Test cases", "number"),
            Column("active_cases", "Active", "number"),
            Column("never_run", "Active, never run", "number"),
            Column("runs", "Runs", "number"),
            Column("passed", "Passed", "number"),
            Column("failed", "Failed", "number"),
            Column("pass_rate", "Pass rate", "percent"),
            Column("open_defects", "Unresolved defects", "number"),
            Column("critical", "Critical", "number"),
            Column("last_run", "Last run", "datetime"),
        ],
        rows=rows,
        summary=[
            ("Projects", len(rows)),
            ("Runs", sum(row["runs"] for row in rows)),
            ("Unresolved defects", sum(row["open_defects"] for row in rows)),
            ("Critical unresolved", sum(row["critical"] for row in rows)),
        ],
        truncated=truncated,
    )


REPORTS = {
    report.slug: report
    for report in (
        Report(
            "failed-tests",
            "Failed Test Executions",
            "Every execution whose result is Failed, newest first, with the number of defects raised from it.",
            ("project_id", "test_case_id", "environment_id", "date_from", "date_to"),
            failed_tests,
        ),
        Report(
            "unresolved-defects",
            "Unresolved Defects",
            "Defects that are not Resolved or Closed, most severe and highest priority first.",
            ("project_id", "environment_id", "severity", "assigned_to", "date_from", "date_to"),
            unresolved_defects,
        ),
        Report(
            "repeated-failures",
            "Repeated Test Failures",
            "Test cases that failed at least the chosen number of times, with their latest result.",
            ("project_id", "environment_id", "date_from", "date_to", "min_failures"),
            repeated_failures,
        ),
        Report(
            "execution-history",
            "Test Execution History",
            "Every execution and its result, newest first.",
            ("project_id", "test_case_id", "environment_id", "result_status_id", "tester_id",
             "date_from", "date_to"),
            execution_history,
        ),
        Report(
            "results-by-environment",
            "Test Results by Environment",
            "Runs and results for each test environment, with the pass rate.",
            ("project_id", "test_case_id", "date_from", "date_to"),
            results_by_environment,
        ),
        Report(
            "project-status",
            "Overall Project Testing Status",
            "One line per project: test cases, runs, results, pass rate, and unresolved defects.",
            ("project_id", "project_status_id"),
            project_status,
        ),
    )
}
