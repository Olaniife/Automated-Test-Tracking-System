"""Managing user accounts (Administrator only)."""

import pytest

from app.extensions import db
from app.models import User
from tests.helpers import database, page_text, sign_in_as, unique


def user_form(lookup_ids, **changes):
    username = unique("new.user")
    data = {
        "first_name": "Grace",
        "last_name": "Hopper",
        "username": username,
        "email": f"{username}@Example.com",
        "role_id": lookup_ids.role["Tester"],
        "password": "a-long-password",
        "confirm_password": "a-long-password",
    }
    data.update(changes)
    return data


def find_user(app, username):
    with database(app):
        user = db.session.execute(db.select(User).filter_by(username=username)).scalar_one_or_none()
        return None if user is None else (user.user_id, user.email, user.role.role_name, user.is_active)


def test_create_user(app, sign_in, lookup_ids):
    data = user_form(lookup_ids)
    response = sign_in("Administrator").post("/users/new", data=data, follow_redirects=True)
    assert response.status_code == 200
    assert f"The account for {data['username']} was created." in page_text(response)

    user_id, email, role, active = find_user(app, data["username"])
    assert email == data["email"].lower()
    assert role == "Tester" and active
    with database(app):
        user = db.session.get(User, user_id)
        assert user.password_hash != "a-long-password"
        assert user.check_password("a-long-password")


def test_new_user_can_sign_in(app, sign_in, lookup_ids):
    data = user_form(lookup_ids)
    sign_in("Administrator").post("/users/new", data=data)
    client = app.test_client()
    response = client.post("/login", data={"login": data["username"], "password": "a-long-password"})
    assert response.status_code == 302


@pytest.mark.parametrize(
    "changes, message",
    [
        ({"password": "", "confirm_password": ""}, "A password is required for a new account."),
        (
            {"password": "short", "confirm_password": "short"},
            "Field must be between 8 and 128 characters long.",
        ),
        ({"confirm_password": "something-else"}, "The passwords do not match."),
        ({"email": "not-an-email"}, "Invalid email address."),
        ({"username": "has spaces"}, "Use letters, numbers, dots, dashes, or underscores only."),
        ({"first_name": ""}, "This field is required."),
        ({"role_id": 999}, "Not a valid choice."),
    ],
)
def test_invalid_user_details_are_rejected(app, sign_in, lookup_ids, changes, message):
    data = user_form(lookup_ids, **changes)
    response = sign_in("Administrator").post("/users/new", data=data)
    assert response.status_code == 200
    assert message in page_text(response)
    assert find_user(app, data["username"]) is None


def test_username_and_email_must_be_unique(app, sign_in, people, lookup_ids):
    existing = people["Tester"]
    data = user_form(lookup_ids, username=existing.username, email=existing.email)
    response = sign_in("Administrator").post("/users/new", data=data)
    text = page_text(response)
    assert "This username is already in use." in text
    assert "This email is already in use." in text


def test_edit_user_keeps_password_when_left_blank(app, sign_in, people, lookup_ids):
    account = people["Developer"]
    data = user_form(
        lookup_ids,
        username=account.username,
        email=account.email,
        first_name="Renamed",
        role_id=lookup_ids.role["Developer"],
        password="",
        confirm_password="",
    )
    response = sign_in("Administrator").post(f"/users/{account.id}/edit", data=data)
    assert response.status_code == 302
    with database(app):
        user = db.session.get(User, account.id)
        assert user.first_name == "Renamed"
        assert user.check_password("sample-password")


def test_administrator_cannot_remove_own_administrator_role(app, sign_in, people, lookup_ids):
    admin = people["Administrator"]
    data = user_form(
        lookup_ids, username=admin.username, email=admin.email, role_id=lookup_ids.role["Tester"],
        password="", confirm_password="",
    )
    response = sign_in("Administrator").post(f"/users/{admin.id}/edit", data=data)
    assert "You cannot remove your own Administrator role." in page_text(response)
    assert find_user(app, admin.username)[2] == "Administrator"


def test_deactivate_and_reactivate_account(app, sign_in, people):
    admin = sign_in("Administrator")
    tester = people["Tester"]
    response = admin.post(f"/users/{tester.id}/deactivate", follow_redirects=True)
    assert "was deactivated" in page_text(response)
    assert find_user(app, tester.username)[3] is False
    refused = app.test_client().post(
        "/login", data={"login": tester.username, "password": "sample-password"}
    )
    assert refused.status_code == 200

    admin.post(f"/users/{tester.id}/activate")
    assert find_user(app, tester.username)[3] is True
    sign_in_as(app, tester)


def test_deactivated_user_is_signed_out_on_next_page(app, sign_in, people):
    tester_client = sign_in("Tester")
    assert tester_client.get("/dashboard").status_code == 200
    sign_in("Administrator").post(f"/users/{people['Tester'].id}/deactivate")
    assert tester_client.get("/dashboard").status_code == 302


def test_administrator_cannot_deactivate_self(app, sign_in, people):
    admin = people["Administrator"]
    response = sign_in("Administrator").post(f"/users/{admin.id}/deactivate", follow_redirects=True)
    assert "You cannot deactivate your own account." in page_text(response)
    assert find_user(app, admin.username)[3] is True


def test_user_list_search_and_filters(sign_in, people, lookup_ids):
    admin = sign_in("Administrator")
    developer = people["Developer"]
    found = page_text(admin.get("/users/", query_string={"q": developer.username}))
    assert developer.username in found
    assert people["Tester"].username not in found

    testers = page_text(admin.get("/users/", query_string={"role": lookup_ids.role["Tester"]}))
    assert people["Tester"].username in testers
    assert developer.username not in testers


def test_missing_user_shows_not_found_page(sign_in):
    response = sign_in("Administrator").get("/users/999999")
    assert response.status_code == 404
    assert "Page not found" in page_text(response)
