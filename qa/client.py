"""A small HTTP client that behaves like a browser: cookies, CSRF tokens, no auto-redirect."""

import re

import requests

BASE_URL = "http://localhost:5000"
PASSWORD = "Sample#2026"
TOKEN = re.compile(r'name="csrf_token"[^>]*value="([^"]+)"|value="([^"]+)"[^>]*name="csrf_token"')


class Client:
    def __init__(self, base=BASE_URL):
        self.base = base
        self.http = requests.Session()
        self.username = None

    def get(self, path, **kw):
        return self.http.get(self.base + path, allow_redirects=False, **kw)

    def token(self, path="/login"):
        text = self.get(path).text
        match = TOKEN.search(text)
        if not match:
            return None
        return match.group(1) or match.group(2)

    def post(self, path, data=None, form_path=None, token=True):
        """POST a form. By default fetches a CSRF token from the page that holds the form."""
        data = dict(data or {})
        if token:
            data["csrf_token"] = self.token(form_path or path)
        return self.http.post(self.base + path, data=data, allow_redirects=False)

    def login(self, username, password=PASSWORD):
        response = self.post("/login", {"login": username, "password": password})
        if response.status_code == 302:
            self.username = username
        return response

    def logout(self):
        response = self.post("/logout", form_path="/dashboard")
        self.http.cookies.clear()
        return response

    def follow(self, response):
        """GET the Location of a redirect (to read the flash message shown after an action)."""
        return self.get(response.headers["Location"])


def signed_in(username):
    client = Client()
    response = client.login(username)
    assert response.status_code == 302, f"could not sign in as {username}: {response.status_code}"
    return client


def flash_text(html):
    """Plain text of the flash/alert messages in a page."""
    found = re.findall(r'class="alert[^"]*"[^>]*>(.*?)</div>', html, flags=re.S)
    return " | ".join(re.sub(r"<[^>]+>|\s+", " ", f).strip() for f in found)


def field_errors(html):
    """Plain text of the validation errors shown next to form fields."""
    found = re.findall(r'class="[^"]*invalid-feedback[^"]*"[^>]*>(.*?)</div>', html, flags=re.S)
    return " | ".join(re.sub(r"<[^>]+>|\s+", " ", f).strip() for f in found)
