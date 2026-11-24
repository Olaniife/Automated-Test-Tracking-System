from flask_wtf import FlaskForm
from wtforms import DateField, IntegerField, SelectField
from wtforms.validators import NumberRange, Optional, ValidationError

from app.utils.lookups import optional_int


class ReportFilterForm(FlaskForm):
    """Filters for the reports. Sent in the address (GET), so no security token is needed.

    Each report shows only the filters it uses (see app/services/reports.py).
    """

    class Meta:
        csrf = False

    project_id = SelectField("Project", coerce=optional_int, validators=[Optional()])
    test_case_id = SelectField("Test case", coerce=optional_int, validators=[Optional()])
    environment_id = SelectField("Environment", coerce=optional_int, validators=[Optional()])
    result_status_id = SelectField("Result", coerce=optional_int, validators=[Optional()])
    project_status_id = SelectField("Project status", coerce=optional_int, validators=[Optional()])
    severity = SelectField("Severity", validators=[Optional()])
    assigned_to = SelectField("Assigned developer", coerce=optional_int, validators=[Optional()])
    tester_id = SelectField("Tester", coerce=optional_int, validators=[Optional()])
    date_from = DateField("From", validators=[Optional()])
    date_to = DateField("To", validators=[Optional()])
    min_failures = IntegerField(
        "Minimum failures",
        default=2,
        validators=[Optional(), NumberRange(min=2, max=100, message="Enter a number from 2 to 100.")],
    )

    def validate_date_to(self, field):
        if field.data and self.date_from.data and field.data < self.date_from.data:
            raise ValidationError("The end date cannot be before the start date.")
