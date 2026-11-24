from flask_wtf import FlaskForm
from wtforms import SelectField, StringField, TextAreaField
from wtforms.validators import DataRequired, Length, Regexp


class TestCaseForm(FlaskForm):
    __test__ = False  # stops pytest from mistaking this form for a test class

    project_id = SelectField("Project", coerce=int, validators=[DataRequired()])
    case_code = StringField(
        "Test case ID",
        description="For example, TC-001. Must be unique within the project.",
        validators=[
            DataRequired(),
            Length(max=20),
            Regexp(r"^[A-Za-z0-9_.-]+$", message="Use letters, numbers, dots, dashes, or underscores only."),
        ],
    )
    title = StringField("Title", validators=[DataRequired(), Length(max=150)])
    description = TextAreaField("Description and steps", validators=[DataRequired(), Length(max=5000)])
    expected_result = TextAreaField("Expected result", validators=[DataRequired(), Length(max=5000)])
    priority_id = SelectField("Priority", coerce=int, validators=[DataRequired()])
    status_id = SelectField("Status", coerce=int, validators=[DataRequired()])
