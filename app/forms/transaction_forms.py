from flask_wtf import FlaskForm
from wtforms import BooleanField, DateTimeLocalField, SelectField, StringField, TextAreaField
from wtforms.validators import DataRequired, InputRequired, Length, Optional

from app.forms.common import NotInFuture


class TestRunForm(FlaskForm):
    """Record an execution, its result, and (for a failure) a defect in one step."""

    __test__ = False  # stops pytest from mistaking this form for a test class

    test_case_id = SelectField(
        "Test case", coerce=int, description="Only active test cases can be run.", validators=[DataRequired()]
    )
    environment_id = SelectField(
        "Environment",
        coerce=int,
        description="Only active environments are listed.",
        validators=[DataRequired()],
    )
    execution_date = DateTimeLocalField(
        "Execution date and time", format="%Y-%m-%dT%H:%M", validators=[InputRequired(), NotInFuture()]
    )
    configuration_notes = TextAreaField("Configuration notes", validators=[Optional(), Length(max=2000)])
    status_id = SelectField("Result", coerce=int, validators=[DataRequired()])
    actual_result = TextAreaField("Actual result", validators=[DataRequired(), Length(max=5000)])
    notes = TextAreaField("Notes", validators=[Optional(), Length(max=5000)])
    create_defect = BooleanField("Create a defect for this failure")
    defect_title = StringField("Defect title", validators=[Optional(), Length(max=150)])
    defect_description = TextAreaField("Defect description", validators=[Optional(), Length(max=5000)])
    defect_severity = SelectField("Severity", validators=[Optional()])
    defect_priority_id = SelectField("Priority", coerce=int, validators=[Optional()])


class RetestForm(FlaskForm):
    """Run the defect's test case again to check the fix."""

    environment_id = SelectField(
        "Environment",
        coerce=int,
        description="Only active environments are listed.",
        validators=[DataRequired()],
    )
    execution_date = DateTimeLocalField(
        "Execution date and time", format="%Y-%m-%dT%H:%M", validators=[InputRequired(), NotInFuture()]
    )
    configuration_notes = TextAreaField("Configuration notes", validators=[Optional(), Length(max=2000)])
    status_id = SelectField(
        "Result",
        coerce=int,
        description="Passed closes the defect. Failed reopens it.",
        validators=[DataRequired()],
    )
    actual_result = TextAreaField("Actual result", validators=[DataRequired(), Length(max=5000)])


class HandoverForm(FlaskForm):
    """Move a Developer's unresolved defects to another Developer."""

    to_user_id = SelectField(
        "Hand the defects to",
        coerce=int,
        description="Only other active Developers are listed.",
        validators=[DataRequired()],
    )
    deactivate = BooleanField("Also deactivate this account")
