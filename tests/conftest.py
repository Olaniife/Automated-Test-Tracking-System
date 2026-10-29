import re
import uuid
from datetime import date, datetime
from pathlib import Path

import pytest
from sqlalchemy import create_engine
from sqlalchemy.engine import URL, make_url

from app import create_app
from app.extensions import db
from app.models import (
    Priority,
    Project,
    Role,
    Status,
    TestCase,
    TestEnvironment,
    TestExecution,
    User,
)

SCHEMA_FILE = Path(__file__).resolve().parents[1] / "database" / "draft_schema.sql"


def load_schema(database_uri):
    """Rebuild the test database from the draft schema script."""
    url = make_url(database_uri)
    test_db = url.database
    if not test_db.endswith("_test"):
        raise RuntimeError(
            f"Refusing to rebuild '{test_db}': the test database name must end in _test."
        )
    script = SCHEMA_FILE.read_text(encoding="utf-8")
    script = re.sub(r"\bautomated_test_tracking\b", test_db, script)
    script = "\n".join(
        line for line in script.splitlines() if not line.lstrip().startswith("--")
    )
    statements = [part.strip() for part in script.split(";") if part.strip()]

    # Connect to the server without selecting a database, so the test database can be
    # dropped and created. (URL.set(database=None) keeps the old name, so build a new URL.)
    server_url = URL.create(
        drivername=url.drivername,
        username=url.username,
        password=url.password,
        host=url.host,
        port=url.port,
        query=url.query,
    )
    engine = create_engine(server_url)
    try:
        with engine.begin() as connection:
            connection.exec_driver_sql(f"DROP DATABASE IF EXISTS `{test_db}`")
            for statement in statements:
                connection.exec_driver_sql(statement)
    finally:
        engine.dispose()


def unique(prefix):
    return f"{prefix}-{uuid.uuid4().hex[:8]}"


@pytest.fixture(scope="session")
def app():
    app = create_app("testing")
    load_schema(app.config["SQLALCHEMY_DATABASE_URI"])
    yield app
    with app.app_context():
        db.engine.dispose()


@pytest.fixture()
def session(app):
    with app.app_context():
        yield db.session
        db.session.rollback()
        db.session.remove()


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
        user.set_password("sample-password")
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


@pytest.fixture()
def make(session):
    return SampleData(session)
