import re
from pathlib import Path
from types import SimpleNamespace

import pytest
from sqlalchemy import create_engine
from sqlalchemy.engine import URL, make_url

from app import create_app
from app.extensions import db
from app.models import Priority, Role, Status
from tests.helpers import SampleData, create_people, create_records, sign_in_as

SCHEMA_FILE = Path(__file__).resolve().parents[1] / "database" / "draft_schema.sql"
INTEGRITY_FILE = Path(__file__).resolve().parents[1] / "database" / "proposed_integrity_fixes.sql"


def split_statements(script):
    """Split a SQL script into statements, honouring DELIMITER lines (used for triggers and functions)."""
    delimiter = ";"
    statements, current = [], []
    for line in script.splitlines():
        stripped = line.strip()
        if stripped.upper().startswith("DELIMITER "):
            delimiter = stripped.split(None, 1)[1]
            continue
        if not stripped or stripped.startswith("--"):
            continue
        current.append(line)
        if stripped.endswith(delimiter):
            statement = "\n".join(current).rstrip()
            statements.append(statement[: -len(delimiter)].strip())
            current = []
    return [item for item in statements if item]


def load_schema(database_uri):
    """Rebuild the test database from the draft schema script."""
    url = make_url(database_uri)
    test_db = url.database
    if not test_db.endswith("_test"):
        raise RuntimeError(
            f"Refusing to rebuild '{test_db}': the test database name must end in _test."
        )
    statements = []
    for path in (SCHEMA_FILE, INTEGRITY_FILE):
        script = re.sub(r"\bautomated_test_tracking\b", test_db, path.read_text(encoding="utf-8"))
        statements.extend(split_statements(script))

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


@pytest.fixture()
def make(session):
    return SampleData(session)


@pytest.fixture()
def client(app):
    return app.test_client()


@pytest.fixture()
def people(app):
    return create_people(app)


@pytest.fixture()
def records(app, people):
    return create_records(app, people)


@pytest.fixture()
def sign_in(app, people):
    """sign_in(role name) returns a test browser signed in with that role."""
    clients = {}

    def sign_in(role_name):
        if role_name not in clients:
            clients[role_name] = sign_in_as(app, people[role_name])
        return clients[role_name]

    return sign_in


@pytest.fixture()
def lookup_ids(app):
    """Ids of the lookup values, for example lookup_ids.result["Failed"]."""
    with app.app_context():
        statuses = db.session.execute(db.select(Status)).scalars().all()
        priorities = db.session.execute(db.select(Priority)).scalars().all()
        roles = db.session.execute(db.select(Role)).scalars().all()
        ids = SimpleNamespace(
            project={s.status_name: s.status_id for s in statuses if s.category == Status.PROJECT},
            test_case={s.status_name: s.status_id for s in statuses if s.category == Status.TEST_CASE},
            result={s.status_name: s.status_id for s in statuses if s.category == Status.RESULT},
            defect={s.status_name: s.status_id for s in statuses if s.category == Status.DEFECT},
            priority={p.priority_name: p.priority_id for p in priorities},
            role={r.role_name: r.role_id for r in roles},
        )
        db.session.remove()
    return ids
