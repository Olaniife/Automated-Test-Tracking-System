"""Choices for drop-down lists, and small helpers for reading filter values."""

from flask import request

from app.extensions import db
from app.models import Priority, Project, Role, Status, TestCase, TestEnvironment, User

DEVELOPER_ROLE = "Developer"
CLOSED_DEFECT_STATUSES = ("Resolved", "Closed")


def int_arg(name):
    """Return a whole-number filter value from the address bar, or None."""
    try:
        return int(request.args.get(name, ""))
    except ValueError:
        return None


def text_arg(name):
    return request.args.get(name, "").strip()


def optional_int(value):
    """Turn a drop-down value into a whole number, or None for the blank "All" choice."""
    if value in (None, ""):
        return None
    return int(value)


def with_blank(choices, label):
    """Put a blank "All ..." choice in front of a drop-down list used as a filter."""
    return [("", label)] + list(choices)


def test_case_choices():
    test_cases = db.session.execute(
        db.select(TestCase).join(TestCase.project).order_by(Project.project_name, TestCase.case_code)
    ).scalars()
    return [(test_case.test_case_id, test_case_label(test_case)) for test_case in test_cases]


def status_choices(category):
    statuses = db.session.execute(
        db.select(Status).filter_by(category=category).order_by(Status.status_id)
    ).scalars()
    return [(status.status_id, status.status_name) for status in statuses]


def priority_choices():
    priorities = db.session.execute(db.select(Priority).order_by(Priority.sort_order)).scalars()
    return [(priority.priority_id, priority.priority_name) for priority in priorities]


def role_choices():
    roles = db.session.execute(db.select(Role).order_by(Role.role_id)).scalars()
    return [(role.role_id, role.role_name) for role in roles]


def project_choices():
    projects = db.session.execute(db.select(Project).order_by(Project.project_name)).scalars()
    return [(project.project_id, project.project_name) for project in projects]


def test_case_label(test_case):
    return f"{test_case.project.project_name} / {test_case.case_code}: {test_case.title}"


def active_test_case_choices(include=None):
    """Test cases that can be run: those with the Active status, plus `include` if given."""
    active = Status.lookup(Status.TEST_CASE, "Active")
    test_cases = list(
        db.session.execute(
            db.select(TestCase)
            .filter_by(status_id=active.status_id)
            .join(TestCase.project)
            .order_by(Project.project_name, TestCase.case_code)
        ).scalars()
    )
    if include is not None and include not in test_cases:
        test_cases.append(include)
    return [(test_case.test_case_id, test_case_label(test_case)) for test_case in test_cases]


def environment_choices():
    environments = db.session.execute(
        db.select(TestEnvironment).order_by(TestEnvironment.environment_name)
    ).scalars()
    return [(env.environment_id, env.environment_name) for env in environments]


def active_environment_choices(include=None):
    environments = list(
        db.session.execute(
            db.select(TestEnvironment)
            .filter_by(is_active=True)
            .order_by(TestEnvironment.environment_name)
        ).scalars()
    )
    if include is not None and include not in environments:
        environments.append(include)
    return [(env.environment_id, env.environment_name) for env in environments]


def user_choices():
    users = db.session.execute(db.select(User).order_by(User.last_name, User.first_name)).scalars()
    return [(user.user_id, user.full_name) for user in users]


def developer_choices():
    developers = db.session.execute(
        db.select(User)
        .join(User.role)
        .where(Role.role_name == DEVELOPER_ROLE, User.is_active.is_(True))
        .order_by(User.last_name, User.first_name)
    ).scalars()
    return [(user.user_id, user.full_name) for user in developers]
