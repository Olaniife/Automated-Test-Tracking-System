"""Search across projects, test cases, executions, and defects (FR-12).

Each filter applies to the record types it makes sense for (see FILTER_APPLIES_TO).
When a filter is set, record types it does not apply to are left out of the results,
so every record shown matches every filter that was chosen.
"""

from dataclasses import dataclass
from datetime import datetime, timedelta

from sqlalchemy import exists, or_

from app.extensions import db
from app.models import (
    Defect,
    Project,
    ProjectAssignment,
    Status,
    TestCase,
    TestExecution,
    TestResult,
)

RESULT_LIMIT = 50
RECORD_TYPES = ("projects", "test_cases", "executions", "defects")
STATUS_CATEGORY_TYPES = {
    Status.PROJECT: "projects",
    Status.TEST_CASE: "test_cases",
    Status.RESULT: "executions",
    Status.DEFECT: "defects",
}
FILTER_APPLIES_TO = {
    "project_id": {"projects", "test_cases", "executions", "defects"},
    "test_case_id": {"test_cases", "executions", "defects"},
    "environment_id": {"executions", "defects"},
    "assigned_to": {"projects", "executions", "defects"},
    "severity": {"defects"},
}


@dataclass
class SearchCriteria:
    q: str = ""
    record_type: str = ""
    project_id: int | None = None
    test_case_id: int | None = None
    status: Status | None = None
    environment_id: int | None = None
    assigned_to: int | None = None
    severity: str = ""
    date_from: object = None
    date_to: object = None


@dataclass
class SearchSection:
    record_type: str
    items: list
    total: int


def record_types_for(criteria):
    """The record types that every chosen filter applies to."""
    types = set(RECORD_TYPES)
    if criteria.record_type:
        types &= {criteria.record_type}
    for name, applies_to in FILTER_APPLIES_TO.items():
        if getattr(criteria, name):
            types &= applies_to
    if criteria.status is not None:
        types &= {STATUS_CATEGORY_TYPES[criteria.status.category]}
    return [record_type for record_type in RECORD_TYPES if record_type in types]


def date_conditions(column, criteria):
    conditions = []
    if criteria.date_from:
        conditions.append(column >= datetime.combine(criteria.date_from, datetime.min.time()))
    if criteria.date_to:
        conditions.append(column < datetime.combine(criteria.date_to + timedelta(days=1), datetime.min.time()))
    return conditions


def words(criteria, *columns):
    if not criteria.q:
        return []
    return [or_(*[column.contains(criteria.q, autoescape=True) for column in columns])]


def project_query(criteria):
    conditions = words(criteria, Project.project_name, Project.description)
    conditions += date_conditions(Project.start_date, criteria)
    if criteria.project_id:
        conditions.append(Project.project_id == criteria.project_id)
    if criteria.status is not None:
        conditions.append(Project.status_id == criteria.status.status_id)
    if criteria.assigned_to:
        conditions.append(
            exists().where(
                ProjectAssignment.project_id == Project.project_id,
                ProjectAssignment.user_id == criteria.assigned_to,
            )
        )
    return db.select(Project).where(*conditions).order_by(Project.project_name)


def test_case_query(criteria):
    conditions = words(
        criteria, TestCase.case_code, TestCase.title, TestCase.description, TestCase.expected_result
    )
    conditions += date_conditions(TestCase.created_at, criteria)
    if criteria.project_id:
        conditions.append(TestCase.project_id == criteria.project_id)
    if criteria.test_case_id:
        conditions.append(TestCase.test_case_id == criteria.test_case_id)
    if criteria.status is not None:
        conditions.append(TestCase.status_id == criteria.status.status_id)
    return (
        db.select(TestCase)
        .join(TestCase.project)
        .where(*conditions)
        .order_by(Project.project_name, TestCase.case_code)
    )


def execution_query(criteria):
    conditions = words(
        criteria,
        TestCase.case_code,
        TestCase.title,
        TestExecution.configuration_notes,
        TestResult.actual_result,
        TestResult.notes,
    )
    conditions += date_conditions(TestExecution.execution_date, criteria)
    if criteria.project_id:
        conditions.append(TestCase.project_id == criteria.project_id)
    if criteria.test_case_id:
        conditions.append(TestExecution.test_case_id == criteria.test_case_id)
    if criteria.environment_id:
        conditions.append(TestExecution.environment_id == criteria.environment_id)
    if criteria.assigned_to:
        conditions.append(TestExecution.executed_by == criteria.assigned_to)
    if criteria.status is not None:
        conditions.append(TestResult.status_id == criteria.status.status_id)
    return (
        db.select(TestExecution)
        .join(TestExecution.test_case)
        .outerjoin(TestExecution.result)
        .where(*conditions)
        .order_by(TestExecution.execution_date.desc(), TestExecution.execution_id.desc())
    )


def defect_query(criteria):
    conditions = words(
        criteria, Defect.title, Defect.description, Defect.corrective_action, Defect.resolution_notes
    )
    conditions += date_conditions(Defect.reported_date, criteria)
    if criteria.project_id:
        conditions.append(TestCase.project_id == criteria.project_id)
    if criteria.test_case_id:
        conditions.append(TestExecution.test_case_id == criteria.test_case_id)
    if criteria.environment_id:
        conditions.append(TestExecution.environment_id == criteria.environment_id)
    if criteria.assigned_to:
        conditions.append(Defect.assigned_to == criteria.assigned_to)
    if criteria.severity:
        conditions.append(Defect.severity == criteria.severity)
    if criteria.status is not None:
        conditions.append(Defect.status_id == criteria.status.status_id)
    return (
        db.select(Defect)
        .join(Defect.execution)
        .join(TestExecution.test_case)
        .where(*conditions)
        .order_by(Defect.reported_date.desc(), Defect.defect_id.desc())
    )


QUERIES = {
    "projects": project_query,
    "test_cases": test_case_query,
    "executions": execution_query,
    "defects": defect_query,
}


def run_search(criteria):
    """Return one SearchSection per record type that the criteria apply to."""
    sections = []
    for record_type in record_types_for(criteria):
        query = QUERIES[record_type](criteria)
        total = db.session.scalar(db.select(db.func.count()).select_from(query.order_by(None).subquery()))
        items = db.session.execute(query.limit(RESULT_LIMIT)).scalars().all()
        sections.append(SearchSection(record_type, items, total))
    return sections
