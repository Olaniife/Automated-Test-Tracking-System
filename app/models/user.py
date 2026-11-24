from flask_login import UserMixin
from werkzeug.security import check_password_hash, generate_password_hash

from app.extensions import db, login_manager
from app.utils.permissions import role_has_permission


class Role(db.Model):
    __tablename__ = "roles"

    role_id = db.Column(db.Integer, primary_key=True)
    role_name = db.Column(db.String(50), nullable=False, unique=True)
    description = db.Column(db.String(255))

    users = db.relationship("User", back_populates="role", passive_deletes="all")

    def __repr__(self):
        return f"<Role {self.role_name}>"


class User(UserMixin, db.Model):
    __tablename__ = "users"

    user_id = db.Column(db.Integer, primary_key=True)
    role_id = db.Column(db.Integer, db.ForeignKey("roles.role_id"), nullable=False)
    first_name = db.Column(db.String(50), nullable=False)
    last_name = db.Column(db.String(50), nullable=False)
    username = db.Column(db.String(50), nullable=False, unique=True)
    email = db.Column(db.String(255), nullable=False, unique=True)
    password_hash = db.Column(db.String(255), nullable=False)
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(db.DateTime, nullable=False, server_default=db.func.now())
    updated_at = db.Column(db.DateTime, onupdate=db.func.now())

    role = db.relationship("Role", back_populates="users")
    assignments = db.relationship(
        "ProjectAssignment", back_populates="user", passive_deletes="all"
    )
    executions = db.relationship("TestExecution", back_populates="tester", passive_deletes="all")
    reported_defects = db.relationship(
        "Defect",
        back_populates="reporter",
        foreign_keys="Defect.reported_by",
        passive_deletes="all",
    )
    assigned_defects = db.relationship(
        "Defect",
        back_populates="assignee",
        foreign_keys="Defect.assigned_to",
        passive_deletes="all",
    )

    def get_id(self):
        """Tell Flask-Login which value identifies this user in the session."""
        return str(self.user_id)

    def set_password(self, password):
        """Store a secure hash of the password, never the password itself."""
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    @property
    def full_name(self):
        return f"{self.first_name} {self.last_name}"

    def can(self, permission):
        """True when this user's role has the permission in the approved matrix."""
        return self.role is not None and role_has_permission(self.role.role_name, permission)

    def has_role(self, role_name):
        return self.role is not None and self.role.role_name == role_name

    def __repr__(self):
        return f"<User {self.username}>"


@login_manager.user_loader
def load_user(user_id):
    user = db.session.get(User, int(user_id))
    if user is None or not user.is_active:
        return None  # a deactivated account is signed out on its next request
    return user
