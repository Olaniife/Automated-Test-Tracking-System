"""Managing test environments (Administrator manages, everyone can view)."""

from app.extensions import db
from app.models import TestEnvironment
from tests.helpers import database, page_text, unique


def environment_form(**changes):
    data = {
        "environment_name": unique("Ubuntu 24.04 Firefox"),
        "operating_system": "Ubuntu 24.04",
        "browser": "Firefox",
        "software_version": "2.0.0",
        "configuration": "8 GB memory",
        "is_active": "y",
    }
    data.update(changes)
    return data


def find_environment(app, name):
    with database(app):
        environment = db.session.execute(
            db.select(TestEnvironment).filter_by(environment_name=name)
        ).scalar_one_or_none()
        return None if environment is None else (environment.environment_id, environment.is_active)


def test_create_environment(app, sign_in):
    data = environment_form()
    response = sign_in("Administrator").post("/environments/new", data=data, follow_redirects=True)
    assert f"The environment {data['environment_name']} was added." in page_text(response)
    assert find_environment(app, data["environment_name"])[1] is True


def test_environment_name_must_be_unique(app, sign_in, records):
    with database(app):
        existing = db.session.get(TestEnvironment, records.environment).environment_name
    response = sign_in("Administrator").post(
        "/environments/new", data=environment_form(environment_name=existing)
    )
    assert "An environment with this name already exists." in page_text(response)


def test_operating_system_is_required(app, sign_in):
    data = environment_form(operating_system="   ")
    response = sign_in("Administrator").post("/environments/new", data=data)
    assert "This field is required." in page_text(response)
    assert find_environment(app, data["environment_name"]) is None


def test_edit_environment_and_mark_inactive(app, sign_in, records):
    data = environment_form()
    data.pop("is_active")  # an unticked box is not sent by the browser
    response = sign_in("Administrator").post(f"/environments/{records.environment}/edit", data=data)
    assert response.status_code == 302
    assert find_environment(app, data["environment_name"]) == (records.environment, False)


def test_delete_unused_environment(app, sign_in):
    admin = sign_in("Administrator")
    data = environment_form()
    admin.post("/environments/new", data=data)
    environment_id, _ = find_environment(app, data["environment_name"])
    response = admin.post(f"/environments/{environment_id}/delete", follow_redirects=True)
    assert "was deleted" in page_text(response)
    assert find_environment(app, data["environment_name"]) is None


def test_environment_used_by_executions_cannot_be_deleted(app, sign_in, records):
    response = sign_in("Administrator").post(
        f"/environments/{records.environment}/delete", follow_redirects=True
    )
    assert "cannot be deleted" in page_text(response)
    with database(app):
        assert db.session.get(TestEnvironment, records.environment) is not None


def test_testers_can_view_but_not_change_environments(sign_in, records):
    text = page_text(sign_in("Tester").get("/environments/"))
    assert "Test environments" in text
    assert "New environment" not in text
    assert f"/environments/{records.environment}/edit" not in text
