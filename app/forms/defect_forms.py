from flask_wtf import FlaskForm
from wtforms import SelectField, StringField, TextAreaField
from wtforms.validators import DataRequired, Length, Optional

from app.models import Defect


class DefectForm(FlaskForm):
    title = StringField("Title", validators=[DataRequired(), Length(max=150)])
    description = TextAreaField("Description", validators=[DataRequired(), Length(max=5000)])
    severity = SelectField(
        "Severity",
        choices=list(Defect.SEVERITIES),
        validators=[DataRequired()],
    )
    priority_id = SelectField("Priority", coerce=int, validators=[DataRequired()])


class AssignDefectForm(FlaskForm):
    assigned_to = SelectField(
        "Developer", coerce=int, description="Only active Developers are listed.", validators=[DataRequired()]
    )


class ResolutionForm(FlaskForm):
    status_id = SelectField("Status", coerce=int, validators=[DataRequired()])
    corrective_action = TextAreaField("Corrective action", validators=[Optional(), Length(max=5000)])
    resolution_notes = TextAreaField("Resolution notes", validators=[Optional(), Length(max=5000)])
