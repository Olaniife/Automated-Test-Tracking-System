"""Managing projects and project team members (Administrator and Test Manager)."""

import pytest

from app.extensions import db
from app.models import Project, ProjectAssignment
from tests.helpers import database, page_text, unique


def project_form(lookup_ids, **changes):
    data = {
        "project_name": unique("Mobile App"),
        "description": "Release 1 testing",
        "start_date": "2026-09-01",
        "end_date": "2026-12-15",
        "status_id": lookup_ids.project["Active"],
    }
    data.update(changes)
    return data


def find_project(app, name):
    with database(app):
        project = db.session.execute(db.select(Project).filter_by(project_name=name)).scalar_one_or_none()
        if project is None:
            return None
        return {
            "id": project.project_id,
            "created_by": project.created_by,
            "status": project.status.status_name,
        }


def test_test_manager_creates_project(app, sign_in, people, lookup_ids):
    data = project_form(lookup_ids)
    response = sign_in("Test Manager").post("/projects/new", data=data, follow_redirects=True)
    assert f"The project {data['project_name']} was created." in page_text(response)
    project = find_project(app, data["project_name"])
    assert project["created_by"] == people["Test Manager"].id
    assert project["status"] == "Active"


@pytest.mark.parametrize(
    "changes, message",
    [
        ({"end_date": "2026-08-01"}, "The end date cannot be before the start date."),
        ({"start_date": "not-a-date"}, "Not a valid date value."),
        ({"project_name": ""}, "This field is required."),
        ({"status_id": 999}, "Not a valid choice."),
    ],
)
def test_invalid_project_details_are_rejected(app, sign_in, lookup_ids, changes, message):
    data = project_form(lookup_ids, **changes)
    response = sign_in("Test Manager").post("/projects/new", data=data)
    assert response.status_code == 200
    assert message in page_text(response)
    if data["project_name"]:
        assert find_project(app, data["project_name"]) is None


def test_project_name_must_be_unique(app, sign_in, records, lookup_ids):
    with database(app):
        existing = db.session.get(Project, records.project).project_name
    data = project_form(lookup_ids, project_name=existing)
    response = sign_in("Test Manager").post("/projects/new", data=data)
    assert "A project with this name already exists." in page_text(response)


def test_edit_project(app, sign_in, records, lookup_ids):
    data = project_form(lookup_ids, status_id=lookup_ids.project["On Hold"])
    response = sign_in("Administrator").post(f"/projects/{records.project}/edit", data=data)
    assert response.status_code == 302
    assert find_project(app, data["project_name"])["status"] == "On Hold"


def test_add_and_remove_team_member(app, sign_in, people, records):
    manager = sign_in("Test Manager")
    developer = people["Developer"]
    response = manager.post(
        f"/projects/{records.project}/members",
        data={"user_id": developer.id, "responsibility": "Fixes defects"},
        follow_redirects=True,
    )
    assert "The team member was added to the project." in page_text(response)
    with database(app):
        assignment = db.session.get(ProjectAssignment, (records.project, developer.id))
        assert assignment.responsibility == "Fixes defects"

    again = manager.post(f"/projects/{records.project}/members", data={"user_id": developer.id})
    assert "Not a valid choice." in page_text(again)

    manager.post(f"/projects/{records.project}/members/{developer.id}/remove")
    with database(app):
        assert db.session.get(ProjectAssignment, (records.project, developer.id)) is None


def test_project_with_test_cases_cannot_be_deleted(app, sign_in, records):
    response = sign_in("Test Manager").post(f"/projects/{records.project}/delete", follow_redirects=True)
    assert "cannot be deleted" in page_text(response)
    with database(app):
        assert db.session.get(Project, records.project) is not None


def test_delete_empty_project_also_removes_its_team_list(app, sign_in, people, lookup_ids):
    manager = sign_in("Test Manager")
    data = project_form(lookup_ids)
    manager.post("/projects/new", data=data)
    project_id = find_project(app, data["project_name"])["id"]
    manager.post(f"/projects/{project_id}/members", data={"user_id": people["Tester"].id})

    response = manager.post(f"/projects/{project_id}/delete", follow_redirects=True)
    assert "was deleted" in page_text(response)
    assert find_project(app, data["project_name"]) is None
    with database(app):
        assert db.session.get(ProjectAssignment, (project_id, people["Tester"].id)) is None


def test_project_list_search_and_status_filter(app, sign_in, records, lookup_ids):
    client = sign_in("Developer")
    with database(app):
        name = db.session.get(Project, records.project).project_name
    assert name in page_text(client.get("/projects/", query_string={"q": name}))
    assert name not in page_text(client.get("/projects/", query_string={"q": "no-such-project"}))
    assert name not in page_text(
        client.get("/projects/", query_string={"status": lookup_ids.project["Completed"]})
    )
