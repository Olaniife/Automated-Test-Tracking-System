import click
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError, OperationalError

from app.extensions import db
from app.models import Role, User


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
                "WHERE table_schema = DATABASE()"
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
