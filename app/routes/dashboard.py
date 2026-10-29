from flask import Blueprint

bp = Blueprint("dashboard", __name__)


@bp.route("/")
def index():
    # Placeholder until the dashboard template and sign-in are added in Sprint 4.
    return "Automated Test Tracking System: backend is running."
