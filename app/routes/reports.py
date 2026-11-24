import csv
import io
from datetime import date, datetime

from flask import Blueprint, Response, abort, render_template, request
from flask_login import current_user

from app.forms.report_forms import ReportFilterForm
from app.models import Defect, Status
from app.services.reports import REPORTS, ReportFilters
from app.utils.lookups import (
    developer_choices,
    environment_choices,
    project_choices,
    status_choices,
    test_case_choices,
    user_choices,
    with_blank,
)
from app.utils.permissions import permission_required

bp = Blueprint("reports", __name__, url_prefix="/reports")

FILTER_FIELDS = (
    "project_id",
    "test_case_id",
    "environment_id",
    "result_status_id",
    "project_status_id",
    "severity",
    "assigned_to",
    "tester_id",
    "date_from",
    "date_to",
    "min_failures",
)


def prepare_form(form, report):
    form.project_id.choices = with_blank(project_choices(), "All projects")
    form.test_case_id.choices = with_blank(test_case_choices(), "All test cases")
    form.environment_id.choices = with_blank(environment_choices(), "All environments")
    form.result_status_id.choices = with_blank(status_choices(Status.RESULT), "All results")
    form.project_status_id.choices = with_blank(status_choices(Status.PROJECT), "All statuses")
    form.severity.choices = with_blank([(name, name) for name in Defect.SEVERITIES], "All severities")
    form.assigned_to.choices = with_blank(developer_choices(), "Anyone")
    form.tester_id.choices = with_blank(user_choices(), "Anyone")
    return [form[name] for name in report.filters]


def run_report(slug):
    """Validate the filters and build the report. Returns (report, form, fields, result or None)."""
    report = REPORTS.get(slug)
    if report is None:
        abort(404)
    form = ReportFilterForm(formdata=request.args)
    fields = prepare_form(form, report)
    if not form.validate():
        return report, form, fields, None
    filters = ReportFilters(**{name: form[name].data for name in report.filters if form[name].data})
    if filters.min_failures is None:
        filters.min_failures = 2
    return report, form, fields, report.build(filters)


@bp.route("/")
@permission_required("view_reports")
def index():
    return render_template("reports/index.html", reports=REPORTS.values())


@bp.route("/<slug>")
@permission_required("view_reports")
def show(slug):
    report, form, fields, result = run_report(slug)
    return render_template(
        "reports/report.html",
        report=report,
        form=form,
        fields=fields,
        result=result,
        can_export=current_user.can("generate_reports"),
    )


def csv_value(value, kind):
    if value is None:
        return ""
    if kind == "link":
        value = value["text"]
    elif kind == "datetime" and isinstance(value, datetime):
        value = value.strftime("%Y-%m-%d %H:%M")
    elif kind == "date" and isinstance(value, (date, datetime)):
        value = value.strftime("%Y-%m-%d")
    text = str(value)
    # Stop spreadsheet programs from treating a value as a formula.
    if text[:1] in ("=", "+", "-", "@") and kind not in ("number", "percent"):
        text = "'" + text
    return text


@bp.route("/<slug>/export")
@permission_required("generate_reports")
def export(slug):
    report, form, fields, result = run_report(slug)
    if result is None:
        abort(400)
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow([column.label for column in result.columns])
    for row in result.rows:
        writer.writerow([csv_value(row.get(column.key), column.kind) for column in result.columns])
    filename = f"{report.slug}-{date.today():%Y-%m-%d}.csv"
    return Response(
        buffer.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
