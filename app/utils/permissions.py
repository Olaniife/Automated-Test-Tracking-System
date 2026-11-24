"""The approved permissions matrix and the decorator that enforces it on routes."""

from functools import wraps

from flask import abort
from flask_login import current_user, login_required

ADMINISTRATOR = "Administrator"
TEST_MANAGER = "Test Manager"
TESTER = "Tester"
DEVELOPER = "Developer"
ALL_ROLES = frozenset({ADMINISTRATOR, TEST_MANAGER, TESTER, DEVELOPER})

PERMISSIONS = {
    "manage_users": {ADMINISTRATOR},
    "view_environments": ALL_ROLES,
    "manage_environments": {ADMINISTRATOR},
    "manage_projects": {ADMINISTRATOR, TEST_MANAGER},
    "manage_test_cases": {ADMINISTRATOR, TESTER},
    "record_executions": {ADMINISTRATOR, TESTER},
    "create_defects": {ADMINISTRATOR, TESTER},
    "assign_defects": {ADMINISTRATOR, TEST_MANAGER},
    "update_defect_resolution": {ADMINISTRATOR, DEVELOPER},
    "delete_records": {ADMINISTRATOR},
    "search_records": ALL_ROLES,
    "view_reports": ALL_ROLES,
    "generate_reports": {ADMINISTRATOR, TEST_MANAGER},
}


def role_has_permission(role_name, permission):
    return role_name in PERMISSIONS[permission]


def permission_required(permission):
    """Allow the page only if the signed-in user's role has this permission."""
    if permission not in PERMISSIONS:
        raise ValueError(f"Unknown permission: {permission}")

    def decorator(view):
        @wraps(view)
        @login_required
        def wrapped(*args, **kwargs):
            if not current_user.can(permission):
                abort(403)
            return view(*args, **kwargs)

        return wrapped

    return decorator
