from datetime import datetime

from flask import Blueprint, abort, flash, redirect, render_template, url_for
from flask_login import current_user, login_required

from app.extensions import db
from app.forms.common import ActionForm
from app.forms.defect_forms import AssignDefectForm, DefectForm, ResolutionForm
from app.models import Defect, Status, TestCase, TestExecution
from app.utils.lookups import (
    developer_choices,
    int_arg,
    priority_choices,
    project_choices,
    status_choices,
    text_arg,
    user_choices,
)
from app.utils.permissions import DEVELOPER, permission_required
from app.utils.saving import commit_changes, has_errors

bp = Blueprint("defects", __name__, url_prefix="/defects")

# Statuses a Developer may choose when updating a defect they are assigned to.
# Closing and reopening are verification steps, so they are left to the Administrator.
DEVELOPER_STATUSES = ("In Progress", "Resolved")
UNRESOLVED_STATUSES = ("Open", "Assigned", "In Progress", "Reopened")


def can_update_resolution(user, defect):
    """Administrators can update any defect; Developers only the ones assigned to them."""
    if not user.can("update_defect_resolution"):
        return False
    if user.has_role(DEVELOPER):
        return defect.assigned_to == user.user_id
    return True


@bp.route("/")
@login_required
def list_defects():
    search, severity = text_arg("q"), text_arg("severity")
    priority_id, status_id, project_id = int_arg("priority"), int_arg("status"), int_arg("project")
    assigned = text_arg("assigned")

    query = (
        db.select(Defect)
        .join(Defect.execution)
        .join(TestExecution.test_case)
        .order_by(Defect.reported_date.desc(), Defect.defect_id.desc())
    )
    if search:
        query = query.where(Defect.title.contains(search, autoescape=True))
    if severity in Defect.SEVERITIES:
        query = query.where(Defect.severity == severity)
    if priority_id:
        query = query.where(Defect.priority_id == priority_id)
    if status_id:
        query = query.where(Defect.status_id == status_id)
    if project_id:
        query = query.where(TestCase.project_id == project_id)
    if assigned == "none":
        query = query.where(Defect.assigned_to.is_(None))
    elif assigned.isdigit():
        query = query.where(Defect.assigned_to == int(assigned))
    defects = db.session.execute(query.limit(500)).scalars().all()
    return render_template(
        "defects/list.html",
        defects=defects,
        severities=Defect.SEVERITIES,
        priorities=priority_choices(),
        statuses=status_choices(Status.DEFECT),
        projects=project_choices(),
        users=user_choices(),
        filters={
            "q": search,
            "severity": severity,
            "priority": priority_id,
            "status": status_id,
            "project": project_id,
            "assigned": assigned,
        },
    )


@bp.route("/<int:defect_id>")
@login_required
def defect_detail(defect_id):
    defect = db.get_or_404(Defect, defect_id)
    return render_template(
        "defects/detail.html",
        defect=defect,
        can_update_resolution=can_update_resolution(current_user, defect),
        action_form=ActionForm(),
    )


@bp.route("/<int:defect_id>/edit", methods=["GET", "POST"])
@permission_required("create_defects")
def edit_defect(defect_id):
    defect = db.get_or_404(Defect, defect_id)
    form = DefectForm(obj=defect)
    form.priority_id.choices = priority_choices()
    if form.validate_on_submit():
        defect.title = form.title.data.strip()
        defect.description = form.description.data.strip()
        defect.severity = form.severity.data
        defect.priority_id = form.priority_id.data
        if commit_changes(f"Defect #{defect.defect_id} was updated."):
            return redirect(url_for("defects.defect_detail", defect_id=defect.defect_id))
    return render_template(
        "shared/form.html",
        form=form,
        title=f"Edit defect #{defect.defect_id}",
        cancel_url=url_for("defects.defect_detail", defect_id=defect.defect_id),
    )


@bp.route("/<int:defect_id>/assign", methods=["GET", "POST"])
@permission_required("assign_defects")
def assign_defect(defect_id):
    defect = db.get_or_404(Defect, defect_id)
    if defect.status.status_name == "Closed":
        flash("Closed defects cannot be reassigned. Reopen the defect first.", "danger")
        return redirect(url_for("defects.defect_detail", defect_id=defect.defect_id))

    form = AssignDefectForm(obj=defect)
    form.assigned_to.choices = developer_choices()
    if not form.assigned_to.choices:
        flash("There are no active Developer accounts to assign this defect to.", "warning")
    if form.validate_on_submit():
        defect.assigned_to = form.assigned_to.data
        defect.assigned_date = datetime.now()
        if defect.status.status_name in ("Open", "Reopened"):
            defect.status_id = Status.lookup(Status.DEFECT, "Assigned").status_id
        if commit_changes(f"Defect #{defect.defect_id} was assigned."):
            return redirect(url_for("defects.defect_detail", defect_id=defect.defect_id))
    return render_template(
        "shared/form.html",
        form=form,
        title=f"Assign defect #{defect.defect_id}",
        subtitle=defect.title,
        cancel_url=url_for("defects.defect_detail", defect_id=defect.defect_id),
    )


@bp.route("/<int:defect_id>/resolution", methods=["GET", "POST"])
@permission_required("update_defect_resolution")
def update_resolution(defect_id):
    defect = db.get_or_404(Defect, defect_id)
    if not can_update_resolution(current_user, defect):
        abort(403)

    form = ResolutionForm(obj=defect)
    choices = status_choices(Status.DEFECT)
    if current_user.has_role(DEVELOPER):
        current_status = defect.status.status_name
        choices = [
            (status_id, name)
            for status_id, name in choices
            if name in DEVELOPER_STATUSES or name == current_status
        ]
    form.status_id.choices = choices

    if form.validate_on_submit():
        new_status = db.session.get(Status, form.status_id.data)
        corrective_action = (form.corrective_action.data or "").strip()
        if new_status.status_name in ("Resolved", "Closed") and not corrective_action:
            form.corrective_action.errors.append(
                "Describe the corrective action before marking the defect Resolved or Closed."
            )
        if new_status.status_name in ("Assigned", "In Progress") and defect.assigned_to is None:
            form.status_id.errors.append("Assign a developer before choosing this status.")
        if not has_errors(form):
            apply_status(defect, new_status)
            defect.corrective_action = corrective_action or None
            defect.resolution_notes = (form.resolution_notes.data or "").strip() or None
            if commit_changes(f"Defect #{defect.defect_id} is now {new_status.status_name}."):
                return redirect(url_for("defects.defect_detail", defect_id=defect.defect_id))
    return render_template(
        "shared/form.html",
        form=form,
        title=f"Update defect #{defect.defect_id}",
        subtitle=defect.title,
        cancel_url=url_for("defects.defect_detail", defect_id=defect.defect_id),
    )


def apply_status(defect, new_status):
    """Change the status and keep the resolved and closed dates in step with it."""
    now = datetime.now()
    name = new_status.status_name
    defect.status_id = new_status.status_id
    if name == "Resolved":
        defect.resolved_date = defect.resolved_date or now
        defect.closed_date = None
    elif name == "Closed":
        defect.resolved_date = defect.resolved_date or now
        defect.closed_date = defect.closed_date or now
    elif name in UNRESOLVED_STATUSES:
        defect.resolved_date = None
        defect.closed_date = None


@bp.route("/<int:defect_id>/delete", methods=["POST"])
@permission_required("delete_records")
def delete_defect(defect_id):
    defect = db.get_or_404(Defect, defect_id)
    if ActionForm().validate_on_submit():
        execution_id = defect.execution_id
        db.session.delete(defect)
        if commit_changes(f"Defect #{defect_id} was deleted."):
            return redirect(url_for("executions.execution_detail", execution_id=execution_id))
    return redirect(url_for("defects.defect_detail", defect_id=defect_id))
