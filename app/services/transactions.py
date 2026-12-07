"""Predefined transactions: actions that change several records together.

Each function checks its business rules first and raises TransactionRefused (with a
message for the user) if one is broken. Otherwise it adds every change to the session
without saving. The route then saves everything with one commit, so either all of the
changes are saved or, if MySQL rejects any of them, none are. record_test_run sends the execution
and result to MySQL (flush, not commit) before it adds a defect, because the database requires
the Failed result to exist first.
"""

from datetime import datetime

from app.extensions import db
from app.models import Defect, Status, TestExecution, TestResult
from app.utils.permissions import DEVELOPER

UNRESOLVED_STATUSES = ("Open", "Assigned", "In Progress", "Reopened")


class TransactionRefused(Exception):
    """A business rule stops the transaction. The message is shown to the user."""


def apply_status(defect, new_status, when=None):
    """Change a defect's status and keep the resolved and closed dates in step with it."""
    now = when or datetime.now()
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


def record_test_run(
    *,
    test_case,
    environment,
    tester,
    execution_date,
    result_status,
    actual_result,
    configuration_notes=None,
    notes=None,
    defect=None,
):
    """Record an execution and its result, plus a defect when the result is Failed.

    `defect` is None or a dict with title, description, severity, and priority_id.
    Returns (execution, new defect or None).
    """
    with db.session.no_autoflush:
        if test_case.status.status_name != "Active":
            raise TransactionRefused("Only active test cases can be run.")
        if not environment.is_active:
            raise TransactionRefused("Only active environments can be used for new executions.")
        if result_status.category != Status.RESULT:
            raise TransactionRefused("Choose Passed, Failed, Blocked, or Skipped as the result.")
        if defect is not None and result_status.status_name != "Failed":
            raise TransactionRefused("A defect can only be created when the result is Failed.")
        open_status = Status.lookup(Status.DEFECT, "Open") if defect is not None else None

        execution = TestExecution(
            test_case=test_case,
            environment=environment,
            tester=tester,
            execution_date=execution_date,
            configuration_notes=configuration_notes or None,
        )
        result = TestResult(
            execution=execution,
            status=result_status,
            actual_result=actual_result,
            notes=notes or None,
        )
        db.session.add_all([execution, result])

        new_defect = None
        if defect is not None:
            # The database only accepts a defect for an execution whose Failed result already exists
            # (rule DEF-002), so send the execution and result to MySQL first. Nothing is committed here:
            # the route's single commit still saves all three rows together, and a rollback removes them.
            db.session.flush()
            new_defect = Defect(
                execution=execution,
                title=defect["title"],
                description=defect["description"],
                severity=defect["severity"],
                priority_id=defect["priority_id"],
                status=open_status,
                reporter=tester,
            )
            db.session.add(new_defect)
    return execution, new_defect


def retest_defect(*, defect, environment, tester, execution_date, result_status, actual_result,
                  configuration_notes=None):
    """Run a Resolved defect's test case again: Passed closes the defect, Failed reopens it.

    The new execution, its result, and the defect's new status are saved together.
    Returns the new execution.
    """
    with db.session.no_autoflush:
        if defect.status.status_name != "Resolved":
            raise TransactionRefused("Only a Resolved defect can be retested.")
        if result_status.status_name not in ("Passed", "Failed"):
            raise TransactionRefused("A retest result must be Passed or Failed.")
        passed = result_status.status_name == "Passed"
        new_status = Status.lookup(Status.DEFECT, "Closed" if passed else "Reopened")
        execution, _ = record_test_run(
            test_case=defect.execution.test_case,
            environment=environment,
            tester=tester,
            execution_date=execution_date,
            result_status=result_status,
            actual_result=actual_result,
            configuration_notes=configuration_notes,
        )
        apply_status(defect, new_status)
        note = (
            f"Retest {result_status.status_name.lower()} on {execution_date:%Y-%m-%d %H:%M} "
            f"in {environment.environment_name} (by {tester.full_name})."
        )
        defect.resolution_notes = f"{defect.resolution_notes}\n{note}" if defect.resolution_notes else note
    return execution


def unresolved_defects_of(user):
    return db.session.execute(
        db.select(Defect)
        .join(Defect.status)
        .where(Defect.assigned_to == user.user_id, Status.status_name.in_(UNRESOLVED_STATUSES))
        .order_by(Defect.defect_id)
    ).scalars().all()


def hand_over_defects(*, from_user, to_user, deactivate=False):
    """Move all of a Developer's unresolved defects to another active Developer.

    Each defect becomes Assigned to the new Developer with today's assigned date. When
    `deactivate` is true, the first account is deactivated in the same transaction.
    Returns the defects that were moved.
    """
    if to_user.user_id == from_user.user_id:
        raise TransactionRefused("Choose a different Developer.")
    if not to_user.is_active or not to_user.has_role(DEVELOPER):
        raise TransactionRefused("Defects can only be handed to an active Developer.")
    defects = unresolved_defects_of(from_user)
    if not defects:
        raise TransactionRefused(f"{from_user.full_name} has no unresolved defects to hand over.")
    with db.session.no_autoflush:
        assigned = Status.lookup(Status.DEFECT, "Assigned")
        now = datetime.now()
        for defect in defects:
            defect.assignee = to_user
            defect.assigned_date = now
            apply_status(defect, assigned)
        if deactivate:
            from_user.is_active = False
    return defects
