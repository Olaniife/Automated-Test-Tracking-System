from flask_wtf import FlaskForm
from wtforms import EmailField, PasswordField, SelectField, StringField
from wtforms.validators import DataRequired, Email, EqualTo, Length, Optional, Regexp


class UserForm(FlaskForm):
    first_name = StringField("First name", validators=[DataRequired(), Length(max=50)])
    last_name = StringField("Last name", validators=[DataRequired(), Length(max=50)])
    username = StringField(
        "Username",
        validators=[
            DataRequired(),
            Length(min=3, max=50),
            Regexp(
                r"^[A-Za-z0-9_.-]+$",
                message="Use letters, numbers, dots, dashes, or underscores only.",
            ),
        ],
    )
    email = EmailField("Email", validators=[DataRequired(), Email(), Length(max=255)])
    role_id = SelectField("Role", coerce=int, validators=[DataRequired()])
    password = PasswordField(
        "Password",
        description="At least 8 characters. Leave blank when editing to keep the current password.",
        validators=[Optional(), Length(min=8, max=128)],
    )
    confirm_password = PasswordField(
        "Confirm password", validators=[EqualTo("password", message="The passwords do not match.")]
    )
