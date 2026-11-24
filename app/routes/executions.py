from datetime import datetime, timedelta

from flask import Blueprint, flash, redirect, render_template, url_for
from flask_login import current_user, login_required

from app.extensions import db
from app.forms.common import ActionForm
from app.forms.defect_forms import DefectForm
from app.forms.execution_forms import ExecutionForm, ResultForm
from app.forms.transaction_forms import TestRunForm
from app.models import Defect, Status, TestCase, TestEnvironment, TestExecution, TestResult
from app.services.transactions import TransactionRefused, record_test_run
from app.utils.lookups import (
    active_environment_choices,
    active_test_case_choices,
    environment_choices,
    int_arg,
    priority_choices,
    project_choices,
    status_choices,
    text_arg,
)
from app.utils.permissions import permission_required
from app.utils.saving import commit_changes, has_errors

bp = Blueprint("executions", __name__, url_prefix="/executions")


def date_arg(name):
    try:
        return datetime.strptime(text_arg(name), "%Y-%m-%d")
    except ValueError:
        return None


def is_failed(execution):
    return execution.result is not None and execution.result.status.status_name == "Failed"


def refuse_if_result_recorded(execution, message):
    """Executions with a result are history and are not changed (FR-08)."""
    if execution.result is None:
        return None
    flash(message, "warning")
    return redirect(url_for("executions.execution_detail", execution_id=execution.execution_id))


@bp.route("/")
@login_required
def list_executions():
    project_id, test_case_id = int_arg("project"), int_arg("test_case")
    environment_id, status_id = int_arg("environment"), int_arg("status")
    date_from, date_to = date_arg("from"), date_arg("to")
    no_result = text_arg("status") == "none"

    query = (
        db.select(TestExecution)
        .join(TestExecution.test_case)
        .outerjoin(TestExecution.result)
        .order_by(TestExecution.execution_date.desc())
    )
    if project_id:
        query = query.where(TestCase.project_id == project_id)
    if test_case_id:
        query = query.where(TestExecution.test_case_id == test_case_id)
    if environment_id:
        query = query.where(TestExecution.environment_id == environment_id)
    if status_id:
        query = query.where(TestResult.status_id == status_id)
    if no_result:
        query = query.where(TestResult.result_id.is_(None))
    if date_from:
        query = query.where(TestExecution.execution_date >= date_from)
    if date_to:
        query = query.where(TestExecution.execution_date < date_to + timedelta(days=1))
    executions = db.session.execute(query.limit(500)).scalars().all()
    return render_template(
        "executions/list.html",
        executions=executions,
        projects=project_choices(),
        environments=environment_choices(),
        statuses=status_choices(Status.RESULT),
        filters={
            "project": project_id,
            "test_case": test_case_id,
            "environment": environment_id,
            "status": "none" if no_result else status_id,
            "from": text_arg("from"),
            "to": text_arg("to"),
        },
    )


@bp.route("/new", methods=["GET", "POST"])
@permission_required("record_executions")
def new_execution():
    form = ExecutionForm()
    form.test_case_id.choices = active_test_case_choices()
    form.environment_id.choices = active_environment_choices()
    if not form.is_submitted():
        form.test_case_id.data = int_arg("test_case_id")
        form.execution_date.data = datetime.now().replace(second=0, microsecond=0)
    if form.validate_on_submit():
        execution = TestExecution(
            test_case_id=form.test_case_id.data,
            environment_id=form.environment_id.data,
            executed_by=current_user.user_id,
            execution_date=form.execution_date.data,
            configuration_notes=(form.configuration_notes.data or "").strip() or None,
        )
        db.session.add(execution)
        if commit_changes("The execution was recorded. Now record its result."):
            return redirect(url_for("executions.record_result", execution_id=execution.execution_id))
    return render_template(
        "shared/form.html",
        form=form,
        title="Record a test execution",
        cancel_url=url_for("executions.list_executions"),
    )


@bp.route("/record-run", methods=["GET", "POST"])
@permission_required("record_executions")
def record_run():
    """Predefined transaction: an execution, its result, and (for a failure) a defect, saved together."""
    form = TestRunForm()
    form.test_case_id.choices = active_test_case_choices()
    form.environment_id.choices = active_environment_choices()
    form.status_id.choices = status_choices(Status.RESULT)
    form.defect_severity.choices = [("", "Choose a severity")] + [(name, name) for name in Defect.SEVERITIES]
    form.defect_priority_id.choices = [(0, "Choose a priority")] + priority_choices()
    if not form.is_submitted():
        form.test_case_id.data = int_arg("test_case_id")
        form.execution_date.data = datetime.now().replace(second=0, microsecond=0)

    if form.validate_on_submit():
        result_status = db.session.get(Status, form.status_id.data)
        defect = None
        if form.create_defect.data:
            if result_status.status_name != "Failed":
                form.create_defect.errors.append("A defect can only be created when the result is Failed.")
            for field in (form.defect_title, form.defect_description, form.defect_severity):
                if not (field.data or "").strip():
                    field.errors.append("This field is required when creating a defect.")
            if not form.defect_priority_id.data:
                form.defect_priority_id.errors.append("This field is required when creating a defect.")
            defect = {
                "title": (form.defect_title.data or "").strip(),
                "description": (form.defect_description.data or "").strip(),
                "severity": form.defect_severity.data,
                "priority_id": form.defect_priority_id.data,
            }
        if not has_errors(form):
            try:
                execution, new_defect = record_test_run(
                    test_case=db.session.get(TestCase, form.test_case_id.data),
                    environment=db.session.get(TestEnvironment, form.environment_id.data),
                    tester=current_user._get_current_object(),
                    execution_date=form.execution_date.data,
                    result_status=result_status,
                    actual_result=form.actual_result.data.strip(),
                    configuration_notes=(form.configuration_notes.data or "").strip(),
                    notes=(form.notes.data or "").strip(),
                    defect=defect,
                )
            except TransactionRefused as refusal:
                db.session.rollback()
                flash(str(refusal), "danger")
            else:
                message = "The test run was recorded"
                message += " with a new defect." if new_defect else "."
                if commit_changes(message):
                    return redirect(url_for("executions.execution_detail", execution_id=execution.execution_id))
    return render_template("executions/record_run.html", form=form)


@bp.route("/<int:execution_id>")
@login_required
def execution_detail(execution_id):
    execution = db.get_or_404(TestExecution, execution_id)
    return render_template(
        "executions/detail.html",
        execution=execution,
        can_create_defect=is_failed(execution),
        action_form=ActionForm(),
    )


@bp.route("/<int:execution_id>/edit", methods=["GET", "POST"])
@permission_required("record_executions")
def edit_execution(execution_id):
    execution = db.get_or_404(TestExecution, execution_id)
    refused = refuse_if_result_recorded(
        execution,
        "This execution already has a result, so its details can no longer be changed. "
        "To run the test again, record a new execution.",
    )
    if refused:
        return refused
    form = ExecutionForm(obj=execution)
    form.test_case_id.choices = active_test_case_choices(include=execution.test_case)
    form.environment_id.choices = active_environment_choices(include=execution.environment)
    if form.validate_on_submit():
        execution.test_case_id = form.test_case_id.data
        execution.environment_id = form.environment_id.data
        execution.execution_date = form.execution_date.data
        execution.configuration_notes = (form.configuration_notes.data or "").strip() or None
        if commit_changes("The execution was updated."):
            return redirect(url_for("executions.execution_detail", execution_id=execution.execution_id))
    return render_template(
        "shared/form.html",
        form=form,
        title=f"Edit execution #{execution.execution_id}",
        cancel_url=url_for("executions.execution_detail", execution_id=execution.execution_id),
    )


@bp.route("/<int:execution_id>/result", methods=["GET", "POST"])
@permission_required("record_executions")
def record_result(execution_id):
    execution = db.get_or_404(TestExecution, execution_id)
    refused = refuse_if_result_recorded(
        execution,
        "This execution already has a result. To run the test again, record a new execution.",
    )
    if refused:
        return refused
    form = ResultForm()
    form.status_id.choices = status_choices(Status.RESULT)
    if form.validate_on_submit():
        result = TestResult(
            execution_id=execution.execution_id,
            status_id=form.status_id.data,
            actual_result=form.actual_result.data.strip(),
            notes=(form.notes.data or "").strip() or None,
        )
        db.session.add(result)
        if commit_changes("The result was saved."):
            return redirect(url_for("executions.execution_detail", execution_id=execution.execution_id))
    return render_template(
        "shared/form.html",
        form=form,
        title=f"Record the result of execution #{execution.execution_id}",
        subtitle=f"{execution.test_case.case_code}: {execution.test_case.title}",
        cancel_url=url_for("executions.execution_detail", execution_id=execution.execution_id),
    )


@bp.route("/<int:execution_id>/delete", methods=["POST"])
@permission_required("delete_records")
def delete_execution(execution_id):
    execution = db.get_or_404(TestExecution, execution_id)
    if ActionForm().validate_on_submit():
        if execution.defects:
            flash("This execution has defects linked to it, so it cannot be deleted.", "danger")
            return redirect(url_for("executions.execution_detail", execution_id=execution_id))
        if execution.result is not None:
            db.session.delete(execution.result)
        db.session.delete(execution)
        if commit_changes(f"Execution #{execution_id} was deleted."):
            return redirect(url_for("executions.list_executions"))
    return redirect(url_for("executions.execution_detail", execution_id=execution_id))


@bp.route("/<int:execution_id>/defects/new", methods=["GET", "POST"])
@permission_required("create_defects")
def new_defect(execution_id):
    execution = db.get_or_404(TestExecution, execution_id)
    if not is_failed(execution):
        flash("A defect can only be created from an execution whose result is Failed.", "danger")
        return redirect(url_for("executions.execution_detail", execution_id=execution_id))

    form = DefectForm()
    form.priority_id.choices = priority_choices()
    if not form.is_submitted():
        form.title.data = execution.test_case.title
    if form.validate_on_submit():
        defect = Defect(
            execution_id=execution.execution_id,
            title=form.title.data.strip(),
            description=form.description.data.strip(),
            severity=form.severity.data,
            priority_id=form.priority_id.data,
            status_id=Status.lookup(Status.DEFECT, "Open").status_id,
            reported_by=current_user.user_id,
        )
        db.session.add(defect)
        if commit_changes("The defect was created."):
            return redirect(url_for("defects.defect_detail", defect_id=defect.defect_id))
    return render_template(
        "shared/form.html",
        form=form,
        title=f"New defect from execution #{execution.execution_id}",
        subtitle=f"{execution.test_case.case_code}: {execution.test_case.title}",
        cancel_url=url_for("executions.execution_detail", execution_id=execution.execution_id),
    )

