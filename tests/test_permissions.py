"""The approved permissions matrix, checked page by page for every role."""

import pytest

from app.utils.permissions import (
    ADMINISTRATOR as ADMIN,
    DEVELOPER as DEV,
    PERMISSIONS,
    TEST_MANAGER as MANAGER,
    TESTER,
    permission_required,
    role_has_permission,
)
from tests.helpers import ROLES, create_people, create_records, page_text, sign_in_as

# (page, roles that may open it). {id} values are filled in from the sample records.
PAGES = [
    ("/dashboard", ROLES),
    ("/projects/", ROLES),
    ("/projects/{project}", ROLES),
    ("/projects/new", (ADMIN, MANAGER)),
    ("/projects/{project}/edit", (ADMIN, MANAGER)),
    ("/projects/{project}/members", (ADMIN, MANAGER)),
    ("/test-cases/", ROLES),
    ("/test-cases/{test_case}", ROLES),
    ("/test-cases/new", (ADMIN, TESTER)),
    ("/test-cases/{test_case}/edit", (ADMIN, TESTER)),
    ("/environments/", ROLES),
    ("/environments/new", (ADMIN,)),
    ("/environments/{environment}/edit", (ADMIN,)),
    ("/executions/", ROLES),
    ("/executions/{execution}", ROLES),
    ("/executions/new", (ADMIN, TESTER)),
    ("/executions/{open_execution}/edit", (ADMIN, TESTER)),
    ("/executions/{open_execution}/result", (ADMIN, TESTER)),
    ("/executions/{execution}/defects/new", (ADMIN, TESTER)),
    ("/defects/", ROLES),
    ("/defects/{defect}", ROLES),
    ("/defects/{defect}/edit", (ADMIN, TESTER)),
    ("/defects/{defect}/assign", (ADMIN, MANAGER)),
    # The sample defect is not assigned, so a Developer may not update it yet.
    ("/defects/{defect}/resolution", (ADMIN,)),
    ("/users/", (ADMIN,)),
    ("/users/new", (ADMIN,)),
    ("/executions/record-run", (ADMIN, TESTER)),
    ("/search/", ROLES),
    ("/search/?q=Sample", ROLES),
    ("/reports/", ROLES),
]
REPORT_SLUGS = (
    "failed-tests",
    "unresolved-defects",
    "repeated-failures",
    "execution-history",
    "results-by-environment",
    "project-status",
)
# Every role can view the reports; only Administrators and Test Managers can download them.
PAGES += [(f"/reports/{slug}", ROLES) for slug in REPORT_SLUGS]
PAGES += [(f"/reports/{slug}/export", (ADMIN, MANAGER)) for slug in REPORT_SLUGS]

# (action, roles that may do it). Sent as POST requests.
ACTIONS = [
    ("/environments/{environment}/delete", (ADMIN,)),
    ("/projects/{project}/delete", (ADMIN, MANAGER)),
    ("/test-cases/{test_case}/delete", (ADMIN, TESTER)),
    ("/executions/{execution}/delete", (ADMIN,)),
    ("/defects/{defect}/delete", (ADMIN,)),
    ("/users/{tester}/deactivate", (ADMIN,)),
]


@pytest.fixture(scope="module")
def setup(app):
    people = create_people(app)
    records = create_records(app, people)
    ids = dict(vars(records), tester=people[TESTER].id)
    clients = {role: sign_in_as(app, people[role]) for role in ROLES}
    return ids, clients


@pytest.mark.parametrize("page, allowed", PAGES)
@pytest.mark.parametrize("role", ROLES)
def test_page_access(setup, page, allowed, role):
    ids, clients = setup
    response = clients[role].get(page.format(**ids))
    if role in allowed:
        assert response.status_code == 200, f"{role} should be able to open {page}"
    else:
        assert response.status_code == 403, f"{role} should not be able to open {page}"
        assert "You do not have permission" in page_text(response)


REFUSED_ACTIONS = [
    (action, role) for action, allowed in ACTIONS for role in ROLES if role not in allowed
]


@pytest.mark.parametrize("action, role", REFUSED_ACTIONS)
def test_actions_are_refused_for_other_roles(setup, action, role):
    """Only refusals are checked here, so the sample records stay in place. Allowed
    actions are checked in the tests for each record type."""
    ids, clients = setup
    assert clients[role].post(action.format(**ids)).status_code == 403


@pytest.mark.parametrize(
    "role, link_text, shown",
    [
        (ADMIN, "Users</a>", True),
        (MANAGER, "Users</a>", False),
        (TESTER, "Record test run", True),
        (DEV, "Record test run", False),
        (MANAGER, "New project", True),
        (TESTER, "New project", False),
    ],
)
def test_dashboard_only_shows_allowed_links(setup, role, link_text, shown):
    _, clients = setup
    assert (link_text in page_text(clients[role].get("/dashboard"))) is shown


def test_matrix_matches_the_approved_design():
    expected = {
        "manage_users": {ADMIN},
        "view_environments": set(ROLES),
        "manage_environments": {ADMIN},
        "manage_projects": {ADMIN, MANAGER},
        "manage_test_cases": {ADMIN, TESTER},
        "record_executions": {ADMIN, TESTER},
        "create_defects": {ADMIN, TESTER},
        "assign_defects": {ADMIN, MANAGER},
        "update_defect_resolution": {ADMIN, DEV},
        "delete_records": {ADMIN},
        "search_records": set(ROLES),
        "view_reports": set(ROLES),
        "generate_reports": {ADMIN, MANAGER},
    }
    assert {name: set(roles) for name, roles in PERMISSIONS.items()} == expected
    assert role_has_permission(DEV, "update_defect_resolution")
    assert not role_has_permission(TESTER, "assign_defects")


def test_unknown_permission_is_a_programming_error():
    with pytest.raises(ValueError):
        permission_required("fly_to_the_moon")
