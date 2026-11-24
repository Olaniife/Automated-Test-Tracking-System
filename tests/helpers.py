"""Sample records and small helpers shared by the tests."""

import uuid
from collections import namedtuple
from contextlib import contextmanager
from datetime import date, datetime
from types import SimpleNamespace

from app.extensions import db
from app.models import (
    Defect,
    Priority,
    Project,
    Role,
    Status,
    TestCase,
    TestEnvironment,
    TestExecution,
    TestResult,
    User,
)
from app.utils.permissions import ADMINISTRATOR, DEVELOPER, TEST_MANAGER, TESTER

SAMPLE_PASSWORD = "sample-password"
ROLES = (ADMINISTRATOR, TEST_MANAGER, TESTER, DEVELOPER)

# A signed-in test account: its id, username, email, and role
Account = namedtuple("Account", "id username email role")


def unique(prefix):
    return f"{prefix}-{uuid.uuid4().hex[:8]}"


class SampleData:
    """Creates sample records for tests. Records are added to the session but not committed."""

    def __init__(self, session):
        self.session = session

    def role(self, role_name):
        return self.session.execute(db.select(Role).filter_by(role_name=role_name)).scalar_one()

    def priority(self, priority_name):
        return self.session.execute(
            db.select(Priority).filter_by(priority_name=priority_name)
        ).scalar_one()

    def user(self, role_name="Tester", **fields):
        username = unique("user")
        user = User(
            role=self.role(role_name),
            first_name="Sample",
            last_name=role_name,
            username=username,
            email=f"{username}@example.com",
        )
        user.set_password(SAMPLE_PASSWORD)
        for name, value in fields.items():
            setattr(user, name, value)
        self.session.add(user)
        return user

    def project(self, creator, **fields):
        project = Project(
            project_name=unique("Project"),
            description="Sample project for automated tests",
            start_date=date(2026, 9, 1),
            status=Status.lookup(Status.PROJECT, "Active"),
            creator=creator,
        )
        for name, value in fields.items():
            setattr(project, name, value)
        self.session.add(project)
        return project

    def environment(self):
        environment = TestEnvironment(
            environment_name=unique("Windows 11 Chrome"),
            operating_system="Windows 11",
            browser="Chrome",
            software_version="1.0.0",
        )
        self.session.add(environment)
        return environment

    def test_case(self, project, creator):
        test_case = TestCase(
            project=project,
            case_code=unique("TC"),
            title="Sign in with a valid account",
            description="Open the sign-in page and enter a valid username and password.",
            expected_result="The dashboard is shown.",
            priority=self.priority("High"),
            status=Status.lookup(Status.TEST_CASE, "Active"),
            creator=creator,
        )
        self.session.add(test_case)
        return test_case

    def execution(self, test_case, environment, tester, when=None):
        execution = TestExecution(
            test_case=test_case,
            environment=environment,
            tester=tester,
            execution_date=when or datetime(2026, 10, 1, 10, 0),
        )
        self.session.add(execution)
        return execution


    def result(self, execution, status_name="Failed"):
        result = TestResult(
            execution=execution,
            status=Status.lookup(Status.RESULT, status_name),
            actual_result=f"Sample {status_name.lower()} result",
        )
        self.session.add(result)
        return result

    def defect(self, execution, reporter, status_name="Open", **fields):
        defect = Defect(
            execution=execution,
            title="Sample defect",
            description="Steps to reproduce the sample defect.",
            severity="Major",
            priority=self.priority("High"),
            status=Status.lookup(Status.DEFECT, status_name),
            reporter=reporter,
        )
        for name, value in fields.items():
            setattr(defect, name, value)
        self.session.add(defect)
        return defect


# Helpers for tests that use the web pages ------------------------------------------
#
# Page tests must not keep an application context open while they send requests,
# because the requests would then share it. Records are set up and checked inside
# short `database(app)` blocks instead, and only plain ids are passed around.


@contextmanager
def database(app):
    """Open a short database session. Changes are committed when the block ends."""
    with app.app_context():
        try:
            yield SampleData(db.session)
            db.session.commit()
        finally:
            db.session.remove()


def create_people(app):
    """Add one active account for each role and return them as {role name: Account}."""
    with database(app) as make:
        users = {role_name: make.user(role_name) for role_name in ROLES}
        make.session.flush()
        people = {
            role_name: Account(user.user_id, user.username, user.email, role_name)
            for role_name, user in users.items()
        }
    return people


def create_records(app, people):
    """Add one of each main record, linked together, and return their ids.

    The execution has a Failed result and an Open defect that is not assigned yet.
    A second execution of the same test case has no result yet.
    """
    with database(app) as make:
        manager = make.session.get(User, people[TEST_MANAGER].id)
        tester = make.session.get(User, people[TESTER].id)
        environment = make.environment()
        project = make.project(manager)
        test_case = make.test_case(project, tester)
        execution = make.execution(test_case, environment, tester)
        make.result(execution, "Failed")
        defect = make.defect(execution, tester)
        later = datetime(2026, 10, 2, 9, 0)
        open_execution = make.execution(test_case, environment, tester, when=later)
        make.session.flush()
        records = SimpleNamespace(
            environment=environment.environment_id,
            project=project.project_id,
            test_case=test_case.test_case_id,
            execution=execution.execution_id,
            open_execution=open_execution.execution_id,
            defect=defect.defect_id,
        )
    return records


def sign_in_as(app, account, password=SAMPLE_PASSWORD):
    client = app.test_client()
    response = client.post("/login", data={"login": account.username, "password": password})
    assert response.status_code == 302, f"Could not sign in as {account.username}"
    return client


def page_text(response):
    return response.get_data(as_text=True)
