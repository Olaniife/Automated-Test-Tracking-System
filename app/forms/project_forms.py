from flask_wtf import FlaskForm
from wtforms import DateField, SelectField, StringField, TextAreaField
from wtforms.validators import DataRequired, InputRequired, Length, Optional, ValidationError


class ProjectForm(FlaskForm):
    project_name = StringField("Project name", validators=[DataRequired(), Length(max=100)])
    description = TextAreaField("Description", validators=[Optional(), Length(max=5000)])
    start_date = DateField("Start date", validators=[InputRequired()])
    end_date = DateField("End date", validators=[Optional()])
    status_id = SelectField("Status", coerce=int, validators=[DataRequired()])

    def validate_end_date(self, field):
        if field.data and self.start_date.data and field.data < self.start_date.data:
            raise ValidationError("The end date cannot be before the start date.")


class MemberForm(FlaskForm):
    user_id = SelectField("Team member", coerce=int, validators=[DataRequired()])
    responsibility = StringField(
        "Responsibility", description="For example, Lead tester.", validators=[Optional(), Length(max=100)]
    )
