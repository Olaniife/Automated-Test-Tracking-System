from flask_wtf import FlaskForm
from wtforms import DateTimeLocalField, SelectField, TextAreaField
from wtforms.validators import DataRequired, InputRequired, Length, Optional

from app.forms.common import NotInFuture


class ExecutionForm(FlaskForm):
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


class ResultForm(FlaskForm):
    status_id = SelectField("Result", coerce=int, validators=[DataRequired()])
    actual_result = TextAreaField("Actual result", validators=[DataRequired(), Length(max=5000)])
    notes = TextAreaField("Notes", validators=[Optional(), Length(max=5000)])
