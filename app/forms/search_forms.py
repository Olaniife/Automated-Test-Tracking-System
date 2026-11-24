from flask_wtf import FlaskForm
from wtforms import DateField, SearchField, SelectField
from wtforms.validators import Length, Optional, ValidationError

from app.utils.lookups import optional_int

RECORD_TYPES = [
    ("", "All records"),
    ("projects", "Projects"),
    ("test_cases", "Test cases"),
    ("executions", "Executions"),
    ("defects", "Defects"),
]


class SearchForm(FlaskForm):
    """The search page's form. Sent in the address (GET), so no security token is needed."""

    class Meta:
        csrf = False

    q = SearchField("Words", validators=[Optional(), Length(max=100)])
    record_type = SelectField("Show", validators=[Optional()])
    project_id = SelectField("Project", coerce=optional_int, validators=[Optional()])
    test_case_id = SelectField("Test case", coerce=optional_int, validators=[Optional()])
    status_id = SelectField("Status", coerce=optional_int, validators=[Optional()])
    environment_id = SelectField("Environment", coerce=optional_int, validators=[Optional()])
    assigned_to = SelectField("Assigned user", coerce=optional_int, validators=[Optional()])
    severity = SelectField("Severity", validators=[Optional()])
    date_from = DateField("From", validators=[Optional()])
    date_to = DateField("To", validators=[Optional()])

    def validate_date_to(self, field):
        if field.data and self.date_from.data and field.data < self.date_from.data:
            raise ValidationError("The end date cannot be before the start date.")

    def has_criteria(self):
        """True when at least one word or filter was entered."""
        return any(
            field.data not in (None, "")
            for name, field in self._fields.items()
            if name != "record_type"
        )
