from flask import Blueprint, flash, redirect, render_template, url_for
from flask_login import current_user, login_required
from sqlalchemy import or_

from app.extensions import db
from app.forms.common import ActionForm
from app.forms.test_case_forms import TestCaseForm
from app.models import Status, TestCase
from app.utils.lookups import int_arg, priority_choices, project_choices, status_choices, text_arg
from app.utils.permissions import permission_required
from app.utils.saving import commit_changes, has_errors

bp = Blueprint("test_cases", __name__, url_prefix="/test-cases")


def prepare_form(form):
    form.project_id.choices = project_choices()
    form.priority_id.choices = priority_choices()
    form.status_id.choices = status_choices(Status.TEST_CASE)


def check_unique(form, test_case_id=None):
    query = db.select(TestCase.test_case_id).where(
        TestCase.project_id == form.project_id.data,
        TestCase.case_code == form.case_code.data.strip(),
    )
    if test_case_id is not None:
        query = query.where(TestCase.test_case_id != test_case_id)
    if db.session.execute(query).first():
        form.case_code.errors.append("This test case ID is already used in the selected project.")


def fill_test_case(test_case, form):
    test_case.project_id = form.project_id.data
    test_case.case_code = form.case_code.data.strip()
    test_case.title = form.title.data.strip()
    test_case.description = form.description.data.strip()
    test_case.expected_result = form.expected_result.data.strip()
    test_case.priority_id = form.priority_id.data
    test_case.status_id = form.status_id.data


@bp.route("/")
@login_required
def list_test_cases():
    search = text_arg("q")
    project_id, status_id, priority_id = int_arg("project"), int_arg("status"), int_arg("priority")
    query = db.select(TestCase).join(TestCase.project).order_by(TestCase.project_id, TestCase.case_code)
    if search:
        query = query.where(
            or_(
                TestCase.case_code.contains(search, autoescape=True),
                TestCase.title.contains(search, autoescape=True),
            )
        )
    if project_id:
        query = query.where(TestCase.project_id == project_id)
    if status_id:
        query = query.where(TestCase.status_id == status_id)
    if priority_id:
        query = query.where(TestCase.priority_id == priority_id)
    test_cases = db.session.execute(query).scalars().all()
    return render_template(
        "test_cases/list.html",
        test_cases=test_cases,
        projects=project_choices(),
        statuses=status_choices(Status.TEST_CASE),
        priorities=priority_choices(),
        filters={"q": search, "project": project_id, "status": status_id, "priority": priority_id},
    )


@bp.route("/new", methods=["GET", "POST"])
@permission_required("manage_test_cases")
def new_test_case():
    form = TestCaseForm()
    prepare_form(form)
    if not form.is_submitted():
        form.project_id.data = int_arg("project_id")
        form.status_id.data = Status.lookup(Status.TEST_CASE, "Active").status_id
    if form.validate_on_submit():
        check_unique(form)
        if not has_errors(form):
            test_case = TestCase(created_by=current_user.user_id)
            fill_test_case(test_case, form)
            db.session.add(test_case)
            if commit_changes(f"The test case {test_case.case_code} was created."):
                return redirect(url_for("test_cases.test_case_detail", test_case_id=test_case.test_case_id))
    return render_template(
        "shared/form.html",
        form=form,
        title="New test case",
        cancel_url=url_for("test_cases.list_test_cases"),
    )


@bp.route("/<int:test_case_id>")
@login_required
def test_case_detail(test_case_id):
    test_case = db.get_or_404(TestCase, test_case_id)
    return render_template("test_cases/detail.html", test_case=test_case, action_form=ActionForm())


@bp.route("/<int:test_case_id>/edit", methods=["GET", "POST"])
@permission_required("manage_test_cases")
def edit_test_case(test_case_id):
    test_case = db.get_or_404(TestCase, test_case_id)
    form = TestCaseForm(obj=test_case)
    prepare_form(form)
    if form.validate_on_submit():
        check_unique(form, test_case_id=test_case.test_case_id)
        if not has_errors(form):
            fill_test_case(test_case, form)
            if commit_changes(f"The test case {test_case.case_code} was updated."):
                return redirect(url_for("test_cases.test_case_detail", test_case_id=test_case.test_case_id))
    return render_template(
        "shared/form.html",
        form=form,
        title=f"Edit test case: {test_case.case_code}",
        cancel_url=url_for("test_cases.test_case_detail", test_case_id=test_case.test_case_id),
    )


@bp.route("/<int:test_case_id>/delete", methods=["POST"])
@permission_required("manage_test_cases")
def delete_test_case(test_case_id):
    test_case = db.get_or_404(TestCase, test_case_id)
    if ActionForm().validate_on_submit():
        if test_case.executions:
            test_case.status_id = Status.lookup(Status.TEST_CASE, "Inactive").status_id
            if commit_changes(
                f"{test_case.case_code} has execution history, so it was marked Inactive "
                "instead of being deleted. Its history is kept."
            ):
                flash("Inactive test cases cannot be used for new executions.", "info")
            return redirect(url_for("test_cases.test_case_detail", test_case_id=test_case.test_case_id))
        code = test_case.case_code
        db.session.delete(test_case)
        if commit_changes(f"The test case {code} was deleted."):
            return redirect(url_for("test_cases.list_test_cases"))
    return redirect(url_for("test_cases.test_case_detail", test_case_id=test_case_id))
