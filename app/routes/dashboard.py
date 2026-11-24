from flask import Blueprint, redirect, render_template, url_for
from flask_login import current_user, login_required

from app.extensions import db
from app.models import Defect, Project, Status, TestCase, TestExecution, TestResult
from app.utils.lookups import CLOSED_DEFECT_STATUSES, DEVELOPER_ROLE

bp = Blueprint("dashboard", __name__)


def count(query):
    return db.session.scalar(db.select(db.func.count()).select_from(query.subquery()))


@bp.route("/")
@login_required
def home():
    return redirect(url_for("dashboard.index"))


@bp.route("/dashboard")
@login_required
def index():
    unresolved = (
        db.select(Defect.defect_id)
        .join(Defect.status)
        .where(Status.status_name.not_in(CLOSED_DEFECT_STATUSES))
    )
    totals = {
        "projects": count(db.select(Project.project_id)),
        "test_cases": count(db.select(TestCase.test_case_id)),
        "executions": count(db.select(TestExecution.execution_id)),
        "unresolved_defects": count(unresolved),
    }

    result_counts = dict(
        db.session.execute(
            db.select(Status.status_name, db.func.count(TestResult.result_id))
            .select_from(Status)
            .outerjoin(TestResult, TestResult.status_id == Status.status_id)
            .where(Status.category == Status.RESULT)
            .group_by(Status.status_id, Status.status_name)
            .order_by(Status.status_id)
        ).all()
    )

    recent_executions = db.session.execute(
        db.select(TestExecution).order_by(TestExecution.execution_date.desc()).limit(5)
    ).scalars().all()

    my_defects = []
    if current_user.has_role(DEVELOPER_ROLE):
        my_defects = db.session.execute(
            db.select(Defect)
            .join(Defect.status)
            .where(
                Defect.assigned_to == current_user.user_id,
                Status.status_name.not_in(CLOSED_DEFECT_STATUSES),
            )
            .order_by(Defect.reported_date.desc())
        ).scalars().all()

    return render_template(
        "dashboard/index.html",
        totals=totals,
        result_counts=result_counts,
        recent_executions=recent_executions,
        my_defects=my_defects,
    )
