"""Sample records and small helpers shared by the tests."""

import uuid
from collections import namedtuple
from contextlib import contextmanager
from datetime import date, datetime, timedelta
from types import SimpleNamespace

from app.extensions import db
from app.models import (
    Defect,
    Priority,
    Project,
    ProjectAssignment,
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
        # The database requires a Resolved or Closed defect to carry its dates (DEF-003).
        reported = fields.get("reported_date") or datetime.now()
        if status_name in ("Resolved", "Closed") and defect.resolved_date is None:
            defect.resolved_date = reported + timedelta(hours=1)
        if status_name == "Closed" and defect.closed_date is None:
            defect.closed_date = defect.resolved_date + timedelta(hours=1)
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


def create_report_data(app, people):
    """A project with known executions and defects, so report numbers can be checked exactly.

    Project P has test cases A, B, C, D (Active) and X (Inactive), two environments, and
    seven executions in March 2026:

        a1  A  E1  03-01 10:00  Failed   defects d1 (Critical, Assigned) and d4 (Trivial, Closed)
        a2  A  E2  03-05 10:00  Failed   defects d2 (Major, Open, not assigned) and d3 (Minor, Resolved)
        a3  A  E1  03-10 10:00  Passed
        b1  B  E1  03-05 11:00  Failed   no defect
        b2  B  E2  03-10 11:00  Passed
        c1  C  E1  03-07 09:00  Blocked
        c2  C  E2  03-08 09:00  no result

    Project Q (On Hold) has one Active test case that was never run.
    """
    with database(app) as make:
        manager = make.session.get(User, people[TEST_MANAGER].id)
        tester = make.session.get(User, people[TESTER].id)
        developer = make.session.get(User, people[DEVELOPER].id)
        project = make.project(manager, project_name=unique("Report Project"), start_date=date(2026, 3, 1))
        other = make.project(
            manager,
            project_name=unique("Report Project Q"),
            status=Status.lookup(Status.PROJECT, "On Hold"),
        )
        for user in (tester, developer):
            make.session.add(ProjectAssignment(project=project, user=user))
        env1 = make.environment()
        env1.environment_name = unique("Report Env 1")
        env2 = make.environment()
        env2.environment_name = unique("Report Env 2")
        cases = {name: make.test_case(project, tester) for name in "ABCDX"}
        cases["X"].status = Status.lookup(Status.TEST_CASE, "Inactive")
        other_case = make.test_case(other, tester)

        def run(name, environment, day, hour, result):
            execution = make.execution(cases[name], environment, tester, when=datetime(2026, 3, day, hour, 0))
            if result:
                make.result(execution, result)
            return execution

        runs = {
            "a1": run("A", env1, 1, 10, "Failed"),
            "a2": run("A", env2, 5, 10, "Failed"),
            "a3": run("A", env1, 10, 10, "Passed"),
            "b1": run("B", env1, 5, 11, "Failed"),
            "b2": run("B", env2, 10, 11, "Passed"),
            "c1": run("C", env1, 7, 9, "Blocked"),
            "c2": run("C", env2, 8, 9, None),
        }
        priority = make.priority
        defects = {
            "d1": make.defect(runs["a1"], tester, "Assigned", severity="Critical", priority=priority("High"),
                              assignee=developer, reported_date=datetime(2026, 3, 1, 12, 0)),
            "d2": make.defect(runs["a2"], tester, "Open", severity="Major", priority=priority("Critical"),
                              title="=SUM(1,1) report check", reported_date=datetime(2026, 3, 5, 12, 0)),
            "d3": make.defect(runs["a2"], tester, "Resolved", severity="Minor", assignee=developer,
                              reported_date=datetime(2026, 3, 5, 13, 0)),
            "d4": make.defect(runs["a1"], tester, "Closed", severity="Trivial",
                              reported_date=datetime(2026, 3, 1, 13, 0)),
        }
        make.session.flush()
        data = SimpleNamespace(
            project=project.project_id,
            project_name=project.project_name,
            other_project=other.project_id,
            other_project_name=other.project_name,
            env1=env1.environment_id,
            env1_name=env1.environment_name,
            env2=env2.environment_id,
            env2_name=env2.environment_name,
            cases={name: test_case.test_case_id for name, test_case in cases.items()},
            codes={name: test_case.case_code for name, test_case in cases.items()},
            other_case=other_case.test_case_id,
            runs={name: execution.execution_id for name, execution in runs.items()},
            defects={name: defect.defect_id for name, defect in defects.items()},
            tester=tester.user_id,
            developer=developer.user_id,
        )
    return data
