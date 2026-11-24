from flask import Blueprint, render_template, request

from app.extensions import db
from app.forms.search_forms import RECORD_TYPES, SearchForm
from app.models import Defect, Status
from app.services.search import FILTER_APPLIES_TO, SearchCriteria, run_search
from app.utils.lookups import (
    environment_choices,
    project_choices,
    test_case_choices,
    user_choices,
    with_blank,
)
from app.utils.permissions import permission_required

bp = Blueprint("search", __name__, url_prefix="/search")

CATEGORY_LABELS = {
    Status.PROJECT: "Project",
    Status.TEST_CASE: "Test case",
    Status.RESULT: "Result",
    Status.DEFECT: "Defect",
}


def grouped_status_choices():
    """Every status, labelled with its record type, for example "Result: Failed"."""
    statuses = db.session.execute(db.select(Status).order_by(Status.status_id)).scalars()
    return [
        (status.status_id, f"{CATEGORY_LABELS[status.category]}: {status.status_name}")
        for status in statuses
    ]


def prepare_form(form):
    form.record_type.choices = RECORD_TYPES
    form.project_id.choices = with_blank(project_choices(), "All projects")
    form.test_case_id.choices = with_blank(test_case_choices(), "All test cases")
    form.status_id.choices = with_blank(grouped_status_choices(), "Any status")
    form.environment_id.choices = with_blank(environment_choices(), "All environments")
    form.assigned_to.choices = with_blank(user_choices(), "Anyone")
    form.severity.choices = with_blank([(name, name) for name in Defect.SEVERITIES], "Any severity")


@bp.route("/")
@permission_required("search_records")
def search():
    form = SearchForm(formdata=request.args)
    prepare_form(form)
    sections, searched = [], False
    if request.args and form.validate():
        if form.has_criteria():
            searched = True
            criteria = SearchCriteria(
                q=(form.q.data or "").strip(),
                record_type=form.record_type.data or "",
                project_id=form.project_id.data,
                test_case_id=form.test_case_id.data,
                status=db.session.get(Status, form.status_id.data) if form.status_id.data else None,
                environment_id=form.environment_id.data,
                assigned_to=form.assigned_to.data,
                severity=form.severity.data or "",
                date_from=form.date_from.data,
                date_to=form.date_to.data,
            )
            sections = run_search(criteria)
        else:
            form.q.errors.append("Enter a word or choose at least one filter.")
    return render_template(
        "search/index.html",
        form=form,
        sections=sections,
        searched=searched,
        filter_applies_to=FILTER_APPLIES_TO,
    )
