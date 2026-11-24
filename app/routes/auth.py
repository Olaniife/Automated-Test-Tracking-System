from urllib.parse import urlsplit

from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required, login_user, logout_user
from sqlalchemy import or_

from app.extensions import db
from app.forms.auth_forms import LoginForm
from app.forms.common import ActionForm
from app.models import User

bp = Blueprint("auth", __name__)

INVALID_LOGIN = "Invalid username/email or password."


def safe_next_url(target):
    """Only allow redirects to pages on this site, never to another website."""
    if not target or not target.startswith("/") or target.startswith("//"):
        return None
    parts = urlsplit(target)
    if parts.scheme or parts.netloc:
        return None
    return target


@bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard.index"))

    form = LoginForm()
    if form.validate_on_submit():
        login_value = form.login.data.strip()
        user = db.session.execute(
            db.select(User).where(or_(User.username == login_value, User.email == login_value))
        ).scalar_one_or_none()

        if user is None or not user.check_password(form.password.data):
            flash(INVALID_LOGIN, "danger")
        elif not user.is_active:
            flash("This account has been deactivated. Please contact an Administrator.", "danger")
        else:
            login_user(user)
            flash(f"Welcome, {user.first_name}.", "success")
            return redirect(safe_next_url(request.args.get("next")) or url_for("dashboard.index"))

    return render_template("auth/login.html", form=form)


@bp.route("/logout", methods=["POST"])
@login_required
def logout():
    if ActionForm().validate_on_submit():
        logout_user()
        flash("You have been signed out.", "info")
    return redirect(url_for("auth.login"))
