from flask_wtf import FlaskForm
from wtforms import BooleanField, StringField, TextAreaField
from wtforms.validators import DataRequired, Length, Optional


class EnvironmentForm(FlaskForm):
    environment_name = StringField("Environment name", validators=[DataRequired(), Length(max=100)])
    operating_system = StringField("Operating system", validators=[DataRequired(), Length(max=50)])
    browser = StringField("Browser", validators=[Optional(), Length(max=50)])
    software_version = StringField("Software version", validators=[Optional(), Length(max=50)])
    configuration = TextAreaField("Configuration", validators=[Optional(), Length(max=2000)])
    is_active = BooleanField("Active (available for new executions)", default=True)
