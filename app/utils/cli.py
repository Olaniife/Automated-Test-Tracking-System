from datetime import date, datetime, timedelta

import click
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError, OperationalError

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

# One sample account for each role: (username, first name, last name, role)
SAMPLE_ACCOUNTS = (
    ("sample.admin", "Alex", "Morgan", "Administrator"),
    ("sample.manager", "Jordan", "Lee", "Test Manager"),
    ("sample.tester", "Taylor", "Kim", "Tester"),
    ("sample.developer", "Riley", "Chen", "Developer"),
)


def register_commands(app):
    @app.cli.command("db-check")
    def db_check():
        """Confirm that Flask can reach MySQL."""
        try:
            version = db.session.execute(text("SELECT VERSION()")).scalar()
        except OperationalError as error:
            raise click.ClickException(f"Could not connect to MySQL: {error.orig}") from error
        database = db.session.execute(text("SELECT DATABASE()")).scalar()
        tables = db.session.execute(
            text(
                "SELECT COUNT(*) FROM information_schema.tables "
                "WHERE table_schema = DATABASE() AND table_type = 'BASE TABLE'"
            )
        ).scalar()
        click.echo(f"Connected to MySQL {version}")
        click.echo(f"Database: {database} ({tables} tables)")

    @app.cli.command("create-admin")
    @click.option("--username", prompt=True)
    @click.option("--email", prompt=True)
    @click.option("--first-name", prompt=True)
    @click.option("--last-name", prompt=True)
    @click.password_option()
    def create_admin(username, email, first_name, last_name, password):
        """Create the first Administrator account."""
        role = db.session.execute(
            db.select(Role).filter_by(role_name="Administrator")
        ).scalar_one_or_none()
        if role is None:
            raise click.ClickException(
                "The Administrator role is missing. Load the database schema first."
            )
        user = User(
            role=role,
            username=username,
            email=email,
            first_name=first_name,
            last_name=last_name,
        )
        user.set_password(password)
        db.session.add(user)
        try:
            db.session.commit()
        except IntegrityError as error:
            db.session.rollback()
            raise click.ClickException("That username or email is already in use.") from error
        click.echo(f"Administrator account '{username}' created.")

    @app.cli.command("seed-sample-data")
    @click.password_option(help="Password given to every sample account.")
    def seed_sample_data(password):
        """Add sample accounts and records so the pages can be tried out.

        For development and demonstrations only. Do not run it on the real database.
        """
        if db.session.execute(db.select(User).filter_by(username="sample.admin")).first():
            raise click.ClickException("The sample data has already been added.")
        with db.session.no_autoflush:  # save everything together at the end
            load_sample_data(password)
        click.echo("Sample data added. Sign in as one of these accounts:")
        for username, first_name, last_name, role_name in SAMPLE_ACCOUNTS:
            click.echo(f"  {username:<18} {role_name}")


def load_sample_data(password):
    def role(name):
        return db.session.execute(db.select(Role).filter_by(role_name=name)).scalar_one()

    def priority(name):
        return db.session.execute(db.select(Priority).filter_by(priority_name=name)).scalar_one()

    users = {}
    for username, first_name, last_name, role_name in SAMPLE_ACCOUNTS:
        user = User(
            role=role(role_name),
            username=username,
            email=f"{username}@example.com",
            first_name=first_name,
            last_name=last_name,
        )
        user.set_password(password)
        db.session.add(user)
        users[role_name] = user

    windows = TestEnvironment(
        environment_name="Sample: Windows 11, Chrome",
        operating_system="Windows 11",
        browser="Chrome",
        software_version="1.0.0",
    )
    mac = TestEnvironment(
        environment_name="Sample: macOS 14, Safari",
        operating_system="macOS 14",
        browser="Safari",
        software_version="1.0.0",
    )
    db.session.add_all([windows, mac])

    project = Project(
        project_name="Sample: Student Portal",
        description="Sample project used to try out the system.",
        start_date=date.today() - timedelta(days=30),
        status=Status.lookup(Status.PROJECT, "Active"),
        creator=users["Test Manager"],
    )
    db.session.add(project)
    for role_name, responsibility in (
        ("Test Manager", "Test lead"),
        ("Tester", "Functional testing"),
        ("Developer", "Defect fixes"),
    ):
        db.session.add(
            ProjectAssignment(project=project, user=users[role_name], responsibility=responsibility)
        )

    tester = users["Tester"]
    cases = []
    for code, title, level, status_name in (
        ("TC-001", "Sign in with a valid account", "High", "Active"),
        ("TC-002", "Reject a wrong password", "High", "Active"),
        ("TC-003", "Reset a forgotten password", "Medium", "Draft"),
    ):
        test_case = TestCase(
            project=project,
            case_code=code,
            title=title,
            description=f"Steps for: {title}.",
            expected_result="The system responds as described in the requirement.",
            priority=priority(level),
            status=Status.lookup(Status.TEST_CASE, status_name),
            creator=tester,
        )
        db.session.add(test_case)
        cases.append(test_case)

    now = datetime.now().replace(second=0, microsecond=0)
    passed = TestExecution(
        test_case=cases[0], environment=windows, tester=tester, execution_date=now - timedelta(days=2)
    )
    failed = TestExecution(
        test_case=cases[1], environment=mac, tester=tester, execution_date=now - timedelta(days=1)
    )
    db.session.add_all([passed, failed])
    db.session.add_all(
        [
            TestResult(
                execution=passed,
                status=Status.lookup(Status.RESULT, "Passed"),
                actual_result="The dashboard was shown.",
            ),
            TestResult(
                execution=failed,
                status=Status.lookup(Status.RESULT, "Failed"),
                actual_result="The account was signed in with a wrong password.",
            ),
        ]
    )
    # The database accepts a defect only for an execution whose Failed result is already stored.
    db.session.flush()
    db.session.add(
        Defect(
            execution=failed,
            title="Wrong password is accepted",
            description="Signing in with a wrong password opens the dashboard.",
            severity="Critical",
            priority=priority("Critical"),
            status=Status.lookup(Status.DEFECT, "Assigned"),
            reporter=tester,
            assignee=users["Developer"],
            reported_date=now - timedelta(hours=1),
            assigned_date=now,
        )
    )
    db.session.commit()
