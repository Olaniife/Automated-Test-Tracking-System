"""Saving changes and turning database errors into clear messages for users."""

from flask import flash
from sqlalchemy.exc import IntegrityError, OperationalError

from app.extensions import db

# MySQL error numbers
DUPLICATE_ENTRY = 1062
ROW_IS_REFERENCED = 1451
NO_REFERENCED_ROW = 1452
CHECK_CONSTRAINT_VIOLATED = 3819


def database_error_message(error):
    """Return a plain-language message for a database error."""
    args = getattr(getattr(error, "orig", None), "args", ())
    code = args[0] if args else None
    if code == DUPLICATE_ENTRY:
        return "A record with the same value already exists."
    if code == ROW_IS_REFERENCED:
        return "This record cannot be deleted because other records depend on it."
    if code == NO_REFERENCED_ROW:
        return "A selected related record no longer exists."
    if code == CHECK_CONSTRAINT_VIOLATED:
        return "One of the values is not allowed."
    return "The change could not be saved."


def commit_changes(success_message=None):
    """Save the current changes.

    Returns True when the changes were saved. When MySQL rejects them, the changes are
    rolled back, a clear message is shown, and False is returned. MySQL reports CHECK
    rule failures as OperationalError and key or NOT NULL failures as IntegrityError,
    so both are handled.
    """
    try:
        db.session.commit()
    except (IntegrityError, OperationalError) as error:
        db.session.rollback()
        flash(f"{database_error_message(error)} Nothing was saved.", "danger")
        return False
    if success_message:
        flash(success_message, "success")
    return True


def has_errors(form):
    return any(field.errors for field in form)
