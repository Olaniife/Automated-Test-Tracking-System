from app.extensions import db
from app.models import Priority, Role, Status


def test_roles_match_the_requirements(session):
    roles = set(session.execute(db.select(Role.role_name)).scalars())
    assert roles == {"Administrator", "Test Manager", "Tester", "Developer"}


def test_result_statuses_match_the_requirements(session):
    statuses = (
        session.execute(
            db.select(Status.status_name)
            .filter_by(category=Status.RESULT)
            .order_by(Status.status_id)
        )
        .scalars()
        .all()
    )
    assert statuses == ["Passed", "Failed", "Blocked", "Skipped"]


def test_priorities_are_in_order(session):
    priorities = (
        session.execute(db.select(Priority.priority_name).order_by(Priority.sort_order))
        .scalars()
        .all()
    )
    assert priorities == ["Low", "Medium", "High", "Critical"]
