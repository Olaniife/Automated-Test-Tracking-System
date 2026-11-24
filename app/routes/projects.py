from flask import Blueprint, flash, redirect, render_template, url_for
from flask_login import current_user, login_required

from app.extensions import db
from app.forms.common import ActionForm
from app.forms.project_forms import MemberForm, ProjectForm
from app.models import Project, ProjectAssignment, Status, TestCase, User
from app.utils.lookups import int_arg, status_choices, text_arg
from app.utils.permissions import permission_required
from app.utils.saving import commit_changes, has_errors

bp = Blueprint("projects", __name__, url_prefix="/projects")


def check_unique(form, project_id=None):
    query = db.select(Project.project_id).where(Project.project_name == form.project_name.data.strip())
    if project_id is not None:
        query = query.where(Project.project_id != project_id)
    if db.session.execute(query).first():
        form.project_name.errors.append("A project with this name already exists.")


def fill_project(project, form):
    project.project_name = form.project_name.data.strip()
    project.description = (form.description.data or "").strip() or None
    project.start_date = form.start_date.data
    project.end_date = form.end_date.data
    project.status_id = form.status_id.data


@bp.route("/")
@login_required
def list_projects():
    search, status_id = text_arg("q"), int_arg("status")
    query = db.select(Project).order_by(Project.project_name)
    if search:
        query = query.where(Project.project_name.contains(search, autoescape=True))
    if status_id:
        query = query.where(Project.status_id == status_id)
    projects = db.session.execute(query).scalars().all()
    return render_template(
        "projects/list.html",
        projects=projects,
        statuses=status_choices(Status.PROJECT),
        filters={"q": search, "status": status_id},
    )


@bp.route("/new", methods=["GET", "POST"])
@permission_required("manage_projects")
def new_project():
    form = ProjectForm()
    form.status_id.choices = status_choices(Status.PROJECT)
    if form.validate_on_submit():
        check_unique(form)
        if not has_errors(form):
            project = Project(created_by=current_user.user_id)
            fill_project(project, form)
            db.session.add(project)
            if commit_changes(f"The project {project.project_name} was created."):
                return redirect(url_for("projects.project_detail", project_id=project.project_id))
    return render_template(
        "shared/form.html", form=form, title="New project", cancel_url=url_for("projects.list_projects")
    )


@bp.route("/<int:project_id>")
@login_required
def project_detail(project_id):
    project = db.get_or_404(Project, project_id)
    test_cases = db.session.execute(
        db.select(TestCase).filter_by(project_id=project.project_id).order_by(TestCase.case_code)
    ).scalars().all()
    return render_template(
        "projects/detail.html", project=project, test_cases=test_cases, action_form=ActionForm()
    )


@bp.route("/<int:project_id>/edit", methods=["GET", "POST"])
@permission_required("manage_projects")
def edit_project(project_id):
    project = db.get_or_404(Project, project_id)
    form = ProjectForm(obj=project)
    form.status_id.choices = status_choices(Status.PROJECT)
    if form.validate_on_submit():
        check_unique(form, project_id=project.project_id)
        if not has_errors(form):
            fill_project(project, form)
            if commit_changes(f"The project {project.project_name} was updated."):
                return redirect(url_for("projects.project_detail", project_id=project.project_id))
    return render_template(
        "shared/form.html",
        form=form,
        title=f"Edit project: {project.project_name}",
        cancel_url=url_for("projects.project_detail", project_id=project.project_id),
    )


@bp.route("/<int:project_id>/delete", methods=["POST"])
@permission_required("manage_projects")
def delete_project(project_id):
    project = db.get_or_404(Project, project_id)
    if ActionForm().validate_on_submit():
        if project.test_cases:
            flash(
                f"{project.project_name} has test cases, so it cannot be deleted. "
                "Change its status instead.",
                "danger",
            )
            return redirect(url_for("projects.project_detail", project_id=project.project_id))
        name = project.project_name
        db.session.delete(project)
        if commit_changes(f"The project {name} was deleted."):
            return redirect(url_for("projects.list_projects"))
    return redirect(url_for("projects.project_detail", project_id=project_id))


@bp.route("/<int:project_id>/members", methods=["GET", "POST"])
@permission_required("manage_projects")
def project_members(project_id):
    project = db.get_or_404(Project, project_id)
    member_ids = {assignment.user_id for assignment in project.assignments}
    candidates = db.session.execute(
        db.select(User).filter_by(is_active=True).order_by(User.last_name, User.first_name)
    ).scalars()
    form = MemberForm()
    form.user_id.choices = [
        (user.user_id, f"{user.full_name} ({user.role.role_name})")
        for user in candidates
        if user.user_id not in member_ids
    ]
    if form.validate_on_submit():
        assignment = ProjectAssignment(
            project_id=project.project_id,
            user_id=form.user_id.data,
            responsibility=(form.responsibility.data or "").strip() or None,
        )
        db.session.add(assignment)
        if commit_changes("The team member was added to the project."):
            return redirect(url_for("projects.project_members", project_id=project.project_id))
    return render_template(
        "projects/members.html", project=project, form=form, action_form=ActionForm()
    )


@bp.route("/<int:project_id>/members/<int:user_id>/remove", methods=["POST"])
@permission_required("manage_projects")
def remove_member(project_id, user_id):
    assignment = db.get_or_404(ProjectAssignment, (project_id, user_id))
    if ActionForm().validate_on_submit():
        db.session.delete(assignment)
        commit_changes("The team member was removed from the project.")
    return redirect(url_for("projects.project_members", project_id=project_id))
