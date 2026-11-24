from datetime import datetime

from flask_wtf import FlaskForm
from wtforms.validators import ValidationError


class ActionForm(FlaskForm):
    """An empty form used by single-button actions (sign out, delete, deactivate).

    It carries only the CSRF token, so these actions cannot be triggered from
    another website.
    """


class NotInFuture:
    """Rejects dates and times later than now."""

    def __init__(self, message="The date and time cannot be in the future."):
        self.message = message

    def __call__(self, form, field):
        if field.data and field.data > datetime.now():
            raise ValidationError(self.message)
