"""Signing in and out, and making sure every page needs a signed-in user."""

import pytest
from flask import url_for

from app.extensions import db
from app.models import User
from tests.helpers import SAMPLE_PASSWORD, database, page_text, sign_in_as

PUBLIC_ENDPOINTS = {"static", "auth.login"}


def test_sign_in_page_loads(client):
    response = client.get("/login")
    assert response.status_code == 200
    assert "Sign in" in page_text(response)


def test_sign_in_with_username(client, people):
    account = people["Tester"]
    response = client.post("/login", data={"login": account.username, "password": SAMPLE_PASSWORD})
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/dashboard")
    dashboard = client.get("/dashboard")
    assert dashboard.status_code == 200
    assert "(Tester)" in page_text(dashboard)


def test_sign_in_with_email(client, people):
    account = people["Developer"]
    response = client.post("/login", data={"login": account.email, "password": SAMPLE_PASSWORD})
    assert response.status_code == 302
    assert client.get("/dashboard").status_code == 200


@pytest.mark.parametrize("use_real_username", [True, False])
def test_wrong_details_show_one_general_message(client, people, use_real_username):
    login = people["Tester"].username if use_real_username else "nobody-with-this-name"
    response = client.post("/login", data={"login": login, "password": "not-the-password"})
    assert response.status_code == 200
    assert "Invalid username/email or password." in page_text(response)
    assert client.get("/dashboard").status_code == 302


def test_empty_sign_in_form_is_rejected(client):
    response = client.post("/login", data={"login": "", "password": ""})
    assert response.status_code == 200
    assert "This field is required." in page_text(response)


def test_deactivated_account_cannot_sign_in(app, client, people):
    account = people["Tester"]
    with database(app):
        db.session.get(User, account.id).is_active = False
    response = client.post("/login", data={"login": account.username, "password": SAMPLE_PASSWORD})
    assert response.status_code == 200
    assert "deactivated" in page_text(response)
    assert client.get("/dashboard").status_code == 302


def test_signed_in_user_is_sent_away_from_sign_in_page(app, people):
    client = sign_in_as(app, people["Tester"])
    response = client.get("/login")
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/dashboard")


def test_sign_out(app, people):
    client = sign_in_as(app, people["Tester"])
    response = client.post("/logout", follow_redirects=True)
    assert "You have been signed out." in page_text(response)
    assert client.get("/dashboard").status_code == 302


def test_sign_out_only_accepts_post(app, people):
    client = sign_in_as(app, people["Tester"])
    assert client.get("/logout").status_code == 405


def test_returns_to_the_requested_page_after_sign_in(client, people):
    first = client.get("/projects/")
    assert first.status_code == 302
    assert "next=" in first.headers["Location"]
    response = client.post(
        "/login?next=/projects/",
        data={"login": people["Tester"].username, "password": SAMPLE_PASSWORD},
    )
    assert response.headers["Location"].endswith("/projects/")


@pytest.mark.parametrize("target", ["https://example.com/", "//example.com/", "javascript:alert(1)"])
def test_never_redirects_to_another_site(client, people, target):
    response = client.post(
        "/login",
        query_string={"next": target},
        data={"login": people["Tester"].username, "password": SAMPLE_PASSWORD},
    )
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/dashboard")


def test_every_page_requires_sign_in(app, client):
    checked = 0
    for rule in app.url_map.iter_rules():
        if rule.endpoint in PUBLIC_ENDPOINTS:
            continue
        with app.test_request_context():
            url = url_for(rule.endpoint, **{name: 1 for name in rule.arguments})
        method = "GET" if "GET" in rule.methods else "POST"
        response = client.open(url, method=method)
        assert response.status_code == 302, f"{method} {url} did not ask for sign-in"
        assert "/login" in response.headers["Location"], f"{method} {url}"
        checked += 1
    assert checked >= 38


def test_forms_are_protected_from_other_websites(app, client, people, monkeypatch):
    """With CSRF protection on (as in development and production), a form posted
    without the hidden security token is refused."""
    monkeypatch.setitem(app.config, "WTF_CSRF_ENABLED", True)
    response = client.post(
        "/login", data={"login": people["Tester"].username, "password": SAMPLE_PASSWORD}
    )
    assert response.status_code == 400
    assert "could not be accepted" in page_text(response)


def test_sign_in_form_includes_security_token(app, client, monkeypatch):
    monkeypatch.setitem(app.config, "WTF_CSRF_ENABLED", True)
    assert 'name="csrf_token"' in page_text(client.get("/login"))
