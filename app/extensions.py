from flask_login import AnonymousUserMixin, LoginManager
from flask_sqlalchemy import SQLAlchemy
from flask_wtf import CSRFProtect


class AnonymousUser(AnonymousUserMixin):
    """The user before signing in. Has no permissions."""

    def can(self, permission):
        return False

    def has_role(self, role_name):
        return False


db = SQLAlchemy()
login_manager = LoginManager()
login_manager.login_view = "auth.login"
login_manager.login_message = "Please sign in to continue."
login_manager.login_message_category = "warning"
login_manager.anonymous_user = AnonymousUser
csrf = CSRFProtect()
