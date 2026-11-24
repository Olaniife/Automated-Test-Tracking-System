from flask import Blueprint, flash, redirect, render_template, url_for

from app.extensions import db
from app.forms.common import ActionForm
from app.forms.environment_forms import EnvironmentForm
from app.models import TestEnvironment, TestExecution
from app.utils.permissions import permission_required
from app.utils.saving import commit_changes, has_errors

bp = Blueprint("environments", __name__, url_prefix="/environments")


def check_unique(form, environment_id=None):
    query = db.select(TestEnvironment.environment_id).where(
        TestEnvironment.environment_name == form.environment_name.data.strip()
    )
    if environment_id is not None:
        query = query.where(TestEnvironment.environment_id != environment_id)
    if db.session.execute(query).first():
        form.environment_name.errors.append("An environment with this name already exists.")


def fill_environment(environment, form):
    environment.environment_name = form.environment_name.data.strip()
    environment.operating_system = form.operating_system.data.strip()
    environment.browser = (form.browser.data or "").strip() or None
    environment.software_version = (form.software_version.data or "").strip() or None
    environment.configuration = (form.configuration.data or "").strip() or None
    environment.is_active = form.is_active.data


@bp.route("/")
@permission_required("view_environments")
def list_environments():
    environments = db.session.execute(
        db.select(TestEnvironment).order_by(TestEnvironment.environment_name)
    ).scalars().all()
    return render_template(
        "environments/list.html", environments=environments, action_form=ActionForm()
    )


@bp.route("/new", methods=["GET", "POST"])
@permission_required("manage_environments")
def new_environment():
    form = EnvironmentForm()
    if form.validate_on_submit():
        check_unique(form)
        if not has_errors(form):
            environment = TestEnvironment()
            fill_environment(environment, form)
            db.session.add(environment)
            if commit_changes(f"The environment {environment.environment_name} was added."):
                return redirect(url_for("environments.list_environments"))
    return render_template(
        "shared/form.html",
        form=form,
        title="New test environment",
        cancel_url=url_for("environments.list_environments"),
    )


@bp.route("/<int:environment_id>/edit", methods=["GET", "POST"])
@permission_required("manage_environments")
def edit_environment(environment_id):
    environment = db.get_or_404(TestEnvironment, environment_id)
    form = EnvironmentForm(obj=environment)
    if form.validate_on_submit():
        check_unique(form, environment_id=environment.environment_id)
        if not has_errors(form):
            fill_environment(environment, form)
            if commit_changes(f"The environment {environment.environment_name} was updated."):
                return redirect(url_for("environments.list_environments"))
    return render_template(
        "shared/form.html",
        form=form,
        title=f"Edit environment: {environment.environment_name}",
        cancel_url=url_for("environments.list_environments"),
    )


@bp.route("/<int:environment_id>/delete", methods=["POST"])
@permission_required("manage_environments")
def delete_environment(environment_id):
    environment = db.get_or_404(TestEnvironment, environment_id)
    if ActionForm().validate_on_submit():
        used = db.session.scalar(
            db.select(db.func.count(TestExecution.execution_id)).where(
                TestExecution.environment_id == environment.environment_id
            )
        )
        if used:
            flash(
                f"{environment.environment_name} is used by {used} execution(s), so it cannot be "
                "deleted. Edit it and clear Active instead.",
                "danger",
            )
        else:
            name = environment.environment_name
            db.session.delete(environment)
            commit_changes(f"The environment {name} was deleted.")
    return redirect(url_for("environments.list_environments"))
