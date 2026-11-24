"""Assigning, updating, and resolving defects."""

from app.extensions import db
from app.models import Defect
from tests.helpers import database, page_text


def defect_state(app, defect_id):
    with database(app):
        defect = db.session.get(Defect, defect_id)
        if defect is None:
            return None
        return {
            "status": defect.status.status_name,
            "assigned_to": defect.assigned_to,
            "assigned_date": defect.assigned_date,
            "resolved_date": defect.resolved_date,
            "closed_date": defect.closed_date,
            "corrective_action": defect.corrective_action,
            "severity": defect.severity,
            "title": defect.title,
        }


def assign(sign_in, people, records):
    return sign_in("Test Manager").post(
        f"/defects/{records.defect}/assign", data={"assigned_to": people["Developer"].id}
    )


def resolution(lookup_ids, status, corrective_action="Fixed the password check", notes=""):
    return {
        "status_id": lookup_ids.defect[status],
        "corrective_action": corrective_action,
        "resolution_notes": notes,
    }


def test_test_manager_assigns_defect_to_developer(app, sign_in, people, records):
    response = assign(sign_in, people, records)
    assert response.status_code == 302
    state = defect_state(app, records.defect)
    assert state["assigned_to"] == people["Developer"].id
    assert state["status"] == "Assigned"
    assert state["assigned_date"] is not None


def test_defects_can_only_be_assigned_to_active_developers(app, sign_in, people, records):
    response = sign_in("Test Manager").post(
        f"/defects/{records.defect}/assign", data={"assigned_to": people["Tester"].id}
    )
    assert "Not a valid choice." in page_text(response)
    assert defect_state(app, records.defect)["assigned_to"] is None


def test_assigned_developer_resolves_defect(app, sign_in, people, records, lookup_ids):
    assign(sign_in, people, records)
    developer = sign_in("Developer")
    developer.post(f"/defects/{records.defect}/resolution", data=resolution(lookup_ids, "In Progress", ""))
    assert defect_state(app, records.defect)["status"] == "In Progress"

    response = developer.post(
        f"/defects/{records.defect}/resolution",
        data=resolution(lookup_ids, "Resolved"),
        follow_redirects=True,
    )
    assert f"Defect #{records.defect} is now Resolved." in page_text(response)
    state = defect_state(app, records.defect)
    assert state["status"] == "Resolved"
    assert state["resolved_date"] is not None
    assert state["corrective_action"] == "Fixed the password check"


def test_resolving_needs_a_corrective_action(app, sign_in, people, records, lookup_ids):
    assign(sign_in, people, records)
    response = sign_in("Developer").post(
        f"/defects/{records.defect}/resolution", data=resolution(lookup_ids, "Resolved", "  ")
    )
    assert "Describe the corrective action" in page_text(response)
    assert defect_state(app, records.defect)["status"] == "Assigned"


def test_developer_cannot_update_a_defect_assigned_to_someone_else(sign_in, records):
    response = sign_in("Developer").get(f"/defects/{records.defect}/resolution")
    assert response.status_code == 403


def test_developer_cannot_close_or_reopen(app, sign_in, people, records, lookup_ids):
    assign(sign_in, people, records)
    for status in ("Closed", "Reopened", "Open"):
        response = sign_in("Developer").post(
            f"/defects/{records.defect}/resolution", data=resolution(lookup_ids, status)
        )
        assert "Not a valid choice." in page_text(response)
    assert defect_state(app, records.defect)["status"] == "Assigned"


def test_status_needing_a_developer_cannot_be_chosen_before_assignment(app, sign_in, records, lookup_ids):
    response = sign_in("Administrator").post(
        f"/defects/{records.defect}/resolution", data=resolution(lookup_ids, "In Progress", "")
    )
    assert "Assign a developer before choosing this status." in page_text(response)


def test_administrator_closes_and_reopens_defect(app, sign_in, people, records, lookup_ids):
    assign(sign_in, people, records)
    admin = sign_in("Administrator")
    admin.post(f"/defects/{records.defect}/resolution", data=resolution(lookup_ids, "Closed"))
    closed = defect_state(app, records.defect)
    assert closed["status"] == "Closed"
    assert closed["resolved_date"] is not None and closed["closed_date"] is not None

    refused = sign_in("Test Manager").get(f"/defects/{records.defect}/assign", follow_redirects=True)
    assert "Closed defects cannot be reassigned." in page_text(refused)

    admin.post(f"/defects/{records.defect}/resolution", data=resolution(lookup_ids, "Reopened", ""))
    reopened = defect_state(app, records.defect)
    assert reopened["status"] == "Reopened"
    assert reopened["resolved_date"] is None and reopened["closed_date"] is None


def test_reassigning_a_reopened_defect_sets_it_back_to_assigned(app, sign_in, people, records, lookup_ids):
    assign(sign_in, people, records)
    sign_in("Administrator").post(
        f"/defects/{records.defect}/resolution", data=resolution(lookup_ids, "Reopened", "")
    )
    assign(sign_in, people, records)
    assert defect_state(app, records.defect)["status"] == "Assigned"


def test_tester_edits_defect_details(app, sign_in, records, lookup_ids):
    response = sign_in("Tester").post(
        f"/defects/{records.defect}/edit",
        data={
            "title": "Clearer title",
            "description": "More detail",
            "severity": "Minor",
            "priority_id": lookup_ids.priority["Low"],
        },
    )
    assert response.status_code == 302
    state = defect_state(app, records.defect)
    assert state["title"] == "Clearer title" and state["severity"] == "Minor"


def test_defect_list_filters(app, sign_in, people, records, lookup_ids):
    client = sign_in("Developer")

    def listed(**filters):
        text = page_text(client.get("/defects/", query_string=dict(filters, project=records.project)))
        return f'/defects/{records.defect}"' in text

    assert listed()
    assert listed(severity="Major")
    assert not listed(severity="Trivial")
    assert listed(assigned="none")
    assert listed(status=lookup_ids.defect["Open"])
    assert not listed(priority=lookup_ids.priority["Low"])

    assign(sign_in, people, records)
    assert not listed(assigned="none")
    assert listed(assigned=str(people["Developer"].id))


def test_developer_dashboard_lists_assigned_defects(app, sign_in, people, records):
    assign(sign_in, people, records)
    text = page_text(sign_in("Developer").get("/dashboard"))
    assert "Defects assigned to me" in text
    assert f'/defects/{records.defect}"' in text


def test_administrator_deletes_defect(app, sign_in, records):
    response = sign_in("Administrator").post(f"/defects/{records.defect}/delete", follow_redirects=True)
    assert f"Defect #{records.defect} was deleted." in page_text(response)
    assert defect_state(app, records.defect) is None
