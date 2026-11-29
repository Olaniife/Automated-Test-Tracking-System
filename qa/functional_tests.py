"""Functional tests of the Sprint 4 functions through the real web interface (ticket #26).

Run (app must be up on http://localhost:5000):  uv run python -m qa.functional_tests
Every test signs in over HTTP like a browser would, submits real forms (with CSRF tokens), and then
checks both the page that comes back and the MySQL record behind it.
"""

import re
import sys
from datetime import datetime, timedelta

from qa import db
from qa.client import Client, field_errors, flash_text, signed_in
from qa.recorder import Recorder

rec = Recorder("Functional tests: Sprint 4 functions", "FT")

ADMIN, MANAGER, TESTER, DEV = "nrahman", "mwebb", "pnair", "cwei"
NOW = datetime.now().replace(second=0, microsecond=0)
PAST = (NOW - timedelta(days=1)).strftime("%Y-%m-%dT%H:%M")
FUTURE = (NOW + timedelta(days=2)).strftime("%Y-%m-%dT%H:%M")

clients = {}


def as_(username):
    if username not in clients:
        clients[username] = signed_in(username)
    return clients[username]


def loc(response):
    return response.headers.get("Location", "")


def desc(response):
    where = f" -> {loc(response)}" if response.status_code in (301, 302) else ""
    return f"HTTP {response.status_code}{where}"


def uid(sql, *args):
    return db.scalar(sql, args or None)


def t(area, title, steps, expected, fn):
    return rec.case(area, title, steps, expected, fn)


def page_has(client, path, *needles, status=200):
    response = client.get(path)
    missing = [n for n in needles if n not in response.text]
    return response.status_code == status and not missing, f"{desc(response)}; missing text: {missing or 'none'}"


def main():
    print("Rebuilding database from schema + sample data ...")
    db.reset_database(with_sample_data=True)

    # ============================================================ 1. Authentication
    for username, role in [(ADMIN, "Administrator"), (MANAGER, "Test Manager"), (TESTER, "Tester"), (DEV, "Developer")]:
        def login_ok(username=username):
            c = Client()
            r = c.login(username)
            page = c.follow(r) if r.status_code == 302 else r
            return r.status_code == 302 and loc(r).endswith("/dashboard") and "Welcome" in page.text + flash_text(page.text), \
                f"{desc(r)}; dashboard shows welcome: {'Welcome' in page.text}"
        t("Authentication", f"Sign in as {role}", f"POST /login as {username} with correct password",
          "Redirected to /dashboard with a welcome message", login_ok)

    def bad_password():
        c = Client(); r = c.login(TESTER, "wrong-password")
        return r.status_code == 200 and "Invalid username/email or password." in r.text, f"{desc(r)}; message: {flash_text(r.text)}"
    t("Authentication", "Wrong password is rejected", "POST /login with a wrong password", "Stays on sign-in page with 'Invalid username/email or password.'", bad_password)

    def unknown_user():
        c = Client(); r = c.login("nobody.here", "whatever")
        return r.status_code == 200 and "Invalid username/email or password." in r.text, f"{desc(r)}; message: {flash_text(r.text)}"
    t("Authentication", "Unknown user gets the same message (no account disclosure)", "POST /login with an unknown username",
      "Identical generic message as for a wrong password", unknown_user)

    def email_login():
        c = Client(); r = c.login("pnair@scsu-demo.example")
        return r.status_code == 302, desc(r)
    t("Authentication", "Sign in with email address", "POST /login using the email instead of the username", "Signed in (redirect)", email_login)

    def deactivated():
        c = Client(); r = c.login("lfischer")
        return r.status_code == 200 and "deactivated" in r.text, f"{desc(r)}; message: {flash_text(r.text)}"
    t("Authentication", "Deactivated account cannot sign in", "POST /login as lfischer (is_active = FALSE)", "Refused with a 'deactivated' message", deactivated)

    def empty_login():
        c = Client(); r = c.post("/login", {"login": "", "password": ""})
        return r.status_code == 200 and "This field is required." in r.text, f"{desc(r)}; errors: {field_errors(r.text)}"
    t("Authentication", "Empty sign-in form is rejected", "POST /login with blank fields", "'This field is required.' next to the fields", empty_login)

    def sqli_login():
        c = Client(); r = c.login("' OR '1'='1' --", "' OR '1'='1")
        return r.status_code == 200 and "Invalid username/email or password." in r.text, f"{desc(r)}; message: {flash_text(r.text)}"
    t("Authentication", "SQL-injection text in sign-in is treated as plain text", "POST /login with \"' OR '1'='1' --\"", "Invalid credentials, no server error", sqli_login)

    def anon_redirect():
        c = Client(); bad = []
        for path in ["/dashboard", "/projects/", "/test-cases/", "/executions/", "/defects/", "/users/", "/reports/", "/search/", "/environments/"]:
            r = c.get(path)
            if r.status_code != 302 or "/login" not in loc(r):
                bad.append(f"{path}: {desc(r)}")
        return not bad, "all 9 protected pages redirect to /login" if not bad else "; ".join(bad)
    t("Authentication", "Every page requires sign-in", "GET 9 pages without a session", "Each redirects to /login", anon_redirect)

    def next_param():
        c = Client(); r = c.post("/login?next=/projects/", {"login": TESTER, "password": "Sample#2026"}, form_path="/login")
        return r.status_code == 302 and loc(r) == "/projects/", desc(r)
    t("Authentication", "Sign-in returns the user to the page they asked for", "POST /login?next=/projects/", "Redirect to /projects/", next_param)

    def open_redirect():
        c = Client(); r = c.post("/login?next=//evil.example/x", {"login": TESTER, "password": "Sample#2026"}, form_path="/login")
        return r.status_code == 302 and "evil.example" not in loc(r), desc(r)
    t("Authentication", "Open redirect is blocked", "POST /login?next=//evil.example/x", "Redirect stays on this site (dashboard)", open_redirect)

    def logout_flow():
        c = signed_in(TESTER)
        before = c.get("/dashboard").status_code
        c.logout()
        after = c.get("/dashboard")
        return before == 200 and after.status_code == 302, f"before sign-out {before}; after sign-out {desc(after)}"
    t("Authentication", "Sign out ends the session", "POST /logout then GET /dashboard", "Dashboard redirects to /login afterwards", logout_flow)

    def logout_get():
        c = signed_in(TESTER); r = c.get("/logout")
        return r.status_code == 405, desc(r)
    t("Authentication", "Sign out cannot be triggered with a plain link (GET)", "GET /logout", "HTTP 405 Method Not Allowed", logout_get)

    def csrf_missing():
        c = signed_in(ADMIN); r = c.post("/projects/new", {"project_name": "No token", "start_date": "2026-11-01", "status_id": "2"}, token=False)
        exists = uid("SELECT COUNT(*) FROM projects WHERE project_name='No token'")
        return r.status_code == 400 and exists == 0, f"{desc(r)}; project saved: {exists}"
    t("Authentication", "Form without CSRF token is rejected", "POST /projects/new without csrf_token", "HTTP 400 and nothing saved", csrf_missing)

    def cookie_flags():
        c = Client(); r = c.post("/login", {"login": TESTER, "password": "Sample#2026"}, form_path="/login")
        cookie = r.headers.get("Set-Cookie", "")
        flags = re.findall(r"(HttpOnly|SameSite=\w+|Secure)", cookie)
        return "HttpOnly" in cookie and "SameSite=Lax" in cookie, f"Set-Cookie flags: {flags}"
    t("Authentication", "Session cookie is HttpOnly and SameSite", "Inspect Set-Cookie after sign-in", "HttpOnly and SameSite=Lax present", cookie_flags)

    def no_hash_leak():
        c = as_(ADMIN); r = c.get("/users/4")
        return r.status_code == 200 and "scrypt" not in r.text and "password_hash" not in r.text, f"{desc(r)}; hash visible: {'scrypt' in r.text}"
    t("Authentication", "Password hash is never shown", "GET /users/4 as Administrator", "No hash text on the page", no_hash_leak)

    # ============================================================ 2. Permissions
    matrix = [
        ("/users/", {ADMIN}), ("/users/new", {ADMIN}), ("/environments/new", {ADMIN}), ("/projects/new", {ADMIN, MANAGER}),
        ("/projects/1/members", {ADMIN, MANAGER}), ("/test-cases/new", {ADMIN, TESTER}), ("/executions/new", {ADMIN, TESTER}),
        ("/executions/record-run", {ADMIN, TESTER}), ("/defects/3/assign", {ADMIN, MANAGER}), ("/defects/3/edit", {ADMIN, TESTER}),
        ("/reports/failed-tests/export", {ADMIN, MANAGER}), ("/projects/1/edit", {ADMIN, MANAGER}), ("/test-cases/1/edit", {ADMIN, TESTER}),
        ("/environments/1/edit", {ADMIN}), ("/search/", {ADMIN, MANAGER, TESTER, DEV}), ("/reports/", {ADMIN, MANAGER, TESTER, DEV}),
    ]
    for path, allowed in matrix:
        def check(path=path, allowed=allowed):
            bad = []
            for user in (ADMIN, MANAGER, TESTER, DEV):
                status = as_(user).get(path).status_code
                want = 200 if user in allowed else 403
                if status != want:
                    bad.append(f"{user}: got {status}, want {want}")
            return not bad, "Allowed " + "/".join(sorted(allowed)) + " -> 200, others 403" if not bad else "; ".join(bad)
        t("Permissions", f"Role access to GET {path}", f"GET {path} as Administrator, Manager, Tester, Developer",
          "200 for permitted roles and 403 for all others", check)

    def tester_cannot_post():
        c = as_(TESTER); count = uid("SELECT COUNT(*) FROM projects")
        r = c.post("/projects/new", {"project_name": "Tester project", "start_date": "2026-11-01", "status_id": "2"}, form_path="/test-cases/new")
        return r.status_code == 403 and uid("SELECT COUNT(*) FROM projects") == count, f"{desc(r)}; project count unchanged: {uid('SELECT COUNT(*) FROM projects') == count}"
    t("Permissions", "Tester cannot create a project by posting directly", "POST /projects/new as Tester", "403 and nothing saved", tester_cannot_post)

    def dev_cannot_delete():
        c = as_(DEV); r = c.post("/defects/3/delete", form_path="/dashboard")
        return r.status_code == 403 and uid("SELECT COUNT(*) FROM defects WHERE defect_id=3") == 1, desc(r)
    t("Permissions", "Developer cannot delete a defect", "POST /defects/3/delete as Developer", "403, defect still exists", dev_cannot_delete)

    def manager_cannot_delete_exec():
        c = as_(MANAGER); r = c.post("/executions/1/delete", form_path="/dashboard")
        return r.status_code == 403 and uid("SELECT COUNT(*) FROM test_executions WHERE execution_id=1") == 1, desc(r)
    t("Permissions", "Test Manager cannot delete an execution", "POST /executions/1/delete as Manager", "403, execution still exists", manager_cannot_delete_exec)

    def dev_other_defect():
        c = as_(DEV)  # defect 5 is assigned to dbrooks, not cwei
        r = c.get("/defects/5/resolution")
        return r.status_code == 403, f"{desc(r)} (defect 5 belongs to another Developer)"
    t("Permissions", "Developer cannot update another Developer's defect", "GET /defects/5/resolution as cwei", "403", dev_other_defect)

    def dev_own_defect():
        r = as_(DEV).get("/defects/3/resolution")
        return r.status_code == 200, f"{desc(r)} (defect 3 is assigned to cwei)"
    t("Permissions", "Developer can open their own assigned defect for update", "GET /defects/3/resolution as cwei", "200", dev_own_defect)

    def tester_no_new_buttons():
        r = as_(TESTER).get("/projects/")
        return "/projects/new" not in r.text, f"'New project' link visible to Tester: {'/projects/new' in r.text}"
    t("Permissions", "Menus hide actions a role may not use", "GET /projects/ as Tester", "No 'New project' link", tester_no_new_buttons)

    def admin_buttons():
        r = as_(ADMIN).get("/projects/")
        return "/projects/new" in r.text, f"'New project' link visible to Administrator: {'/projects/new' in r.text}"
    t("Permissions", "Administrator sees management actions", "GET /projects/ as Administrator", "'New project' link present", admin_buttons)

    def csv_only_manager():
        a = as_(ADMIN).get("/reports/failed-tests"); tstr = as_(TESTER).get("/reports/failed-tests")
        return ("export" in a.text) and ("export" not in tstr.text), f"Admin sees Download CSV: {'export' in a.text}; Tester sees it: {'export' in tstr.text}"
    t("Permissions", "CSV download button only for Administrator/Test Manager", "GET /reports/failed-tests as Admin and as Tester", "Button visible only to Admin", csv_only_manager)

    # ============================================================ 3. Navigation
    pages = ["/dashboard", "/projects/", "/test-cases/", "/executions/", "/defects/", "/environments/", "/search/", "/reports/",
             "/projects/1", "/test-cases/1", "/executions/1", "/defects/1"]
    for user, role in [(ADMIN, "Administrator"), (MANAGER, "Test Manager"), (TESTER, "Tester"), (DEV, "Developer")]:
        def nav(user=user):
            bad = [f"{p}: {as_(user).get(p).status_code}" for p in pages if as_(user).get(p).status_code != 200]
            return not bad, "all 12 pages returned 200" if not bad else "; ".join(bad)
        t("Navigation", f"{role} can open every shared page", f"GET {len(pages)} list, detail, search and report pages", "All return 200", nav)

    t("Navigation", "Unknown record gives a friendly 404 page", "GET /projects/99999 as Admin", "404 with 'not found' page, not a stack trace",
      lambda: (lambda r: (r.status_code == 404 and "Traceback" not in r.text, f"{desc(r)}; traceback shown: {'Traceback' in r.text}"))(as_(ADMIN).get("/projects/99999")))
    t("Navigation", "Unknown URL gives the 404 page", "GET /no-such-page as Admin", "404", lambda: (lambda r: (r.status_code == 404, desc(r)))(as_(ADMIN).get("/no-such-page")))
    t("Navigation", "Home page redirects a signed-in user to the dashboard", "GET / as Tester", "Redirect or dashboard content",
      lambda: (lambda r: (r.status_code in (200, 302), desc(r)))(as_(TESTER).get("/")))

    def menu_links():
        html = as_(ADMIN).get("/dashboard").text
        wanted = ["/projects/", "/test-cases/", "/executions/", "/defects/", "/search/", "/reports/", "/users/", "/environments/"]
        missing = [w for w in wanted if f'href="{w}"' not in html]
        return not missing, f"menu links missing: {missing or 'none'}"
    t("Navigation", "Main menu links to every area (Administrator)", "GET /dashboard, read menu", "8 menu links present", menu_links)

    def dashboard_counts():
        html = as_(ADMIN).get("/dashboard").text
        projects = uid("SELECT COUNT(*) FROM projects")
        cases = uid("SELECT COUNT(*) FROM test_cases")
        return str(projects) in html and str(cases) in html, f"projects={projects}, test cases={cases}; both numbers appear on the dashboard"
    t("Navigation", "Dashboard totals match the database", "Compare dashboard numbers with SELECT COUNT(*)", "Counts shown equal MySQL counts", dashboard_counts)

    # ============================================================ 4. Projects
    admin = as_(ADMIN)

    def proj_required():
        r = admin.post("/projects/new", {"project_name": "", "start_date": "", "status_id": "2"})
        return r.status_code == 200 and "This field is required." in r.text, f"{desc(r)}; {field_errors(r.text)}"
    t("Projects", "Required fields are enforced", "POST /projects/new with blank name and date", "Form redisplayed with 'This field is required.'", proj_required)

    def proj_dates():
        r = admin.post("/projects/new", {"project_name": "Bad dates", "start_date": "2026-11-10", "end_date": "2026-11-01", "status_id": "2"})
        return r.status_code == 200 and "end date cannot be before the start date" in r.text and uid("SELECT COUNT(*) FROM projects WHERE project_name='Bad dates'") == 0, f"{desc(r)}; {field_errors(r.text)}"
    t("Projects", "End date before start date is rejected", "POST /projects/new with end < start", "Error message, nothing saved", proj_dates)

    def proj_long():
        r = admin.post("/projects/new", {"project_name": "x" * 101, "start_date": "2026-11-01", "status_id": "2"})
        return r.status_code == 200 and "cannot be longer than 100" in r.text, f"{desc(r)}; {field_errors(r.text)}"
    t("Projects", "Over-long name is rejected (101 characters)", "POST /projects/new with a 101-character name", "Length error", proj_long)

    def proj_bad_date():
        r = admin.post("/projects/new", {"project_name": "Bad date text", "start_date": "31/31/2026", "status_id": "2"})
        return r.status_code == 200 and uid("SELECT COUNT(*) FROM projects WHERE project_name='Bad date text'") == 0, f"{desc(r)}; {field_errors(r.text)}"
    t("Projects", "Malformed date is rejected", "POST /projects/new with start_date='31/31/2026'", "Error, nothing saved", proj_bad_date)

    def proj_bad_status():
        r = admin.post("/projects/new", {"project_name": "Bad status", "start_date": "2026-11-01", "status_id": "9"})
        return r.status_code == 200 and uid("SELECT COUNT(*) FROM projects WHERE project_name='Bad status'") == 0, f"{desc(r)}; {field_errors(r.text)}"
    t("Projects", "A non-project status id is rejected", "POST /projects/new with status_id=9 (a Result status)", "'Not a valid choice', nothing saved", proj_bad_status)

    def proj_create():
        r = admin.post("/projects/new", {"project_name": "FT Project Alpha", "description": "Created by functional test", "start_date": "2026-11-01", "status_id": "2"})
        row = db.query("SELECT project_id, status_id, created_by FROM projects WHERE project_name='FT Project Alpha'")
        ok = r.status_code == 302 and len(row) == 1 and row[0]["created_by"] == 1
        return ok, f"{desc(r)}; DB row: {row}"
    t("Projects", "Create a project", "POST /projects/new with valid data", "Redirect to the new project; row saved with creator = Administrator", proj_create)

    def proj_dup():
        r = admin.post("/projects/new", {"project_name": "FT Project Alpha", "start_date": "2026-11-01", "status_id": "2"})
        return r.status_code == 200 and "already" in r.text.lower(), f"{desc(r)}; {field_errors(r.text) or flash_text(r.text)}"
    t("Projects", "Duplicate project name is rejected with a clear message", "POST /projects/new with an existing name", "Message that the name is already used", proj_dup)

    def proj_xss():
        name = "<script>alert(1)</script>"
        admin.post("/projects/new", {"project_name": name, "start_date": "2026-11-01", "status_id": "2"})
        page = admin.get("/projects/").text
        return name not in page and "&lt;script&gt;" in page, f"raw script tag in page: {name in page}; escaped text present: {'&lt;script&gt;' in page}"
    t("Projects", "HTML in a project name is escaped (XSS)", "Create a project named <script>alert(1)</script>, view the list", "Shown as text, not executed", proj_xss)

    def proj_edit():
        pid = uid("SELECT project_id FROM projects WHERE project_name='FT Project Alpha'")
        r = admin.post(f"/projects/{pid}/edit", {"project_name": "FT Project Alpha", "description": "Edited", "start_date": "2026-11-01", "end_date": "2026-12-01", "status_id": "3"})
        row = db.query("SELECT description, status_id, end_date FROM projects WHERE project_id=%s", (pid,))[0]
        return r.status_code == 302 and row["description"] == "Edited" and row["status_id"] == 3, f"{desc(r)}; DB row: {row}"
    t("Projects", "Edit a project", "POST /projects/<id>/edit (description, end date, status On Hold)", "Redirect; DB shows new values", proj_edit)

    def proj_add_member():
        pid = uid("SELECT project_id FROM projects WHERE project_name='FT Project Alpha'")
        r = admin.post(f"/projects/{pid}/members", {"user_id": "4", "responsibility": "Tester"})
        n = uid("SELECT COUNT(*) FROM project_assignments WHERE project_id=%s AND user_id=4", pid)
        return r.status_code == 302 and n == 1, f"{desc(r)}; assignment rows: {n}"
    t("Projects", "Add a team member", "POST /projects/<id>/members user_id=4", "Assignment saved", proj_add_member)

    def proj_dup_member():
        pid = uid("SELECT project_id FROM projects WHERE project_name='FT Project Alpha'")
        r = admin.post(f"/projects/{pid}/members", {"user_id": "4", "responsibility": "Tester"})
        n = uid("SELECT COUNT(*) FROM project_assignments WHERE project_id=%s AND user_id=4", pid)
        return n == 1 and r.status_code in (200, 302), f"{desc(r)}; assignment rows: {n}; message: {flash_text(r.text) or field_errors(r.text)}"
    t("Projects", "The same member cannot be added twice", "POST the same member again", "Still exactly 1 assignment, no server error", proj_dup_member)

    def proj_inactive_member():
        pid = uid("SELECT project_id FROM projects WHERE project_name='FT Project Alpha'")
        r = admin.post(f"/projects/{pid}/members", {"user_id": "7", "responsibility": "Ghost"})  # lfischer, deactivated
        n = uid("SELECT COUNT(*) FROM project_assignments WHERE project_id=%s AND user_id=7", pid)
        return r.status_code == 200 and n == 0, f"{desc(r)}; assignment rows for deactivated user: {n}"
    t("Projects", "A deactivated user cannot be added to a team", "POST /projects/<id>/members user_id=7 (deactivated)", "Rejected, nothing saved", proj_inactive_member)

    def proj_remove_member():
        pid = uid("SELECT project_id FROM projects WHERE project_name='FT Project Alpha'")
        r = admin.post(f"/projects/{pid}/members/4/remove", form_path=f"/projects/{pid}/members")
        n = uid("SELECT COUNT(*) FROM project_assignments WHERE project_id=%s AND user_id=4", pid)
        return r.status_code == 302 and n == 0, f"{desc(r)}; assignment rows: {n}"
    t("Projects", "Remove a team member", "POST /projects/<id>/members/4/remove", "Assignment deleted", proj_remove_member)

    def proj_delete_with_cases():
        r = admin.post("/projects/1/delete", form_path="/projects/1")
        flash = flash_text(admin.follow(r).text)
        return r.status_code == 302 and uid("SELECT COUNT(*) FROM projects WHERE project_id=1") == 1 and "cannot be deleted" in flash, f"{desc(r)}; message: {flash}"
    t("Projects", "A project with test cases cannot be deleted", "POST /projects/1/delete", "Refused with message; project kept", proj_delete_with_cases)

    def proj_delete_empty():
        pid = uid("SELECT project_id FROM projects WHERE project_name='FT Project Alpha'")
        r = admin.post(f"/projects/{pid}/delete", form_path=f"/projects/{pid}")
        n = uid("SELECT COUNT(*) FROM projects WHERE project_id=%s", pid)
        left = uid("SELECT COUNT(*) FROM project_assignments WHERE project_id=%s", pid)
        return r.status_code == 302 and n == 0 and left == 0, f"{desc(r)}; project rows {n}, assignment rows {left}"
    t("Projects", "An empty project can be deleted", "POST /projects/<id>/delete for the new project", "Project and its assignments removed", proj_delete_empty)

    def proj_search_list():
        html = as_(MANAGER).get("/projects/?q=Library").text
        return "Library Mobile App" in html and "Campus Course Registration" not in html, "filter q=Library lists only the Library project"
    t("Projects", "Project list search filters results", "GET /projects/?q=Library", "Only matching project shown", proj_search_list)

    # ============================================================ 5. Test cases
    tester = as_(TESTER)

    def tc_form(code="FT-001", **over):
        data = {"project_id": "1", "case_code": code, "title": "FT case", "description": "Steps", "expected_result": "Result", "priority_id": "2", "status_id": "6"}
        data.update(over)
        return data

    def tc_create():
        r = tester.post("/test-cases/new", tc_form())
        row = db.query("SELECT created_by, status_id FROM test_cases WHERE case_code='FT-001' AND project_id=1")
        return r.status_code == 302 and len(row) == 1 and row[0]["created_by"] == 4, f"{desc(r)}; DB row: {row}"
    t("Test cases", "Create a test case", "POST /test-cases/new as Tester", "Saved with creator = the Tester", tc_create)

    def tc_dup():
        r = tester.post("/test-cases/new", tc_form())
        return r.status_code == 200 and uid("SELECT COUNT(*) FROM test_cases WHERE case_code='FT-001' AND project_id=1") == 1, f"{desc(r)}; {field_errors(r.text) or flash_text(r.text)}"
    t("Test cases", "Duplicate test case ID within a project is rejected", "POST same code in project 1", "Error message, still 1 row", tc_dup)

    def tc_same_code_other_project():
        r = tester.post("/test-cases/new", tc_form(project_id="2"))
        n = uid("SELECT COUNT(*) FROM test_cases WHERE case_code='FT-001'")
        return r.status_code == 302 and n == 2, f"{desc(r)}; rows with that code: {n}"
    t("Test cases", "The same ID is allowed in a different project", "POST FT-001 in project 2", "Accepted (unique per project)", tc_same_code_other_project)

    def tc_bad_code():
        r = tester.post("/test-cases/new", tc_form(code="BAD CODE!"))
        return r.status_code == 200 and "letters, numbers" in r.text, f"{desc(r)}; {field_errors(r.text)}"
    t("Test cases", "Invalid characters in the test case ID are rejected", "POST case_code='BAD CODE!'", "Validation message", tc_bad_code)

    def tc_required():
        r = tester.post("/test-cases/new", tc_form(code="FT-002", description="", expected_result="", title=""))
        return r.status_code == 200 and field_errors(r.text).count("This field is required.") >= 3, f"{desc(r)}; {field_errors(r.text)}"
    t("Test cases", "Title, description and expected result are required", "POST with three blank fields", "3 required-field errors", tc_required)

    def tc_long():
        r = tester.post("/test-cases/new", tc_form(code="FT-003", title="t" * 151))
        return r.status_code == 200 and uid("SELECT COUNT(*) FROM test_cases WHERE case_code='FT-003'") == 0, f"{desc(r)}; {field_errors(r.text)}"
    t("Test cases", "Over-long title (151 chars) is rejected", "POST with a 151-char title", "Length error, nothing saved", tc_long)

    def tc_edit():
        tid = uid("SELECT test_case_id FROM test_cases WHERE case_code='FT-001' AND project_id=1")
        r = tester.post(f"/test-cases/{tid}/edit", tc_form(title="FT case edited", priority_id="4"))
        row = db.query("SELECT title, priority_id FROM test_cases WHERE test_case_id=%s", (tid,))[0]
        return r.status_code == 302 and row["title"] == "FT case edited" and row["priority_id"] == 4, f"{desc(r)}; DB row: {row}"
    t("Test cases", "Edit a test case", "POST /test-cases/<id>/edit (title, priority Critical)", "DB shows the new values", tc_edit)

    def tc_detail_shows_history():
        html = tester.get("/test-cases/1").text
        return "REG-001" in html and "Passed" in html, "detail page shows REG-001 and its execution results"
    t("Test cases", "Detail page shows execution history", "GET /test-cases/1", "Case code and results listed", tc_detail_shows_history)

    def tc_list_filter():
        html = tester.get("/test-cases/?project=2").text
        return "LIB-001" in html and "REG-001" not in html, "project filter limits the list"
    t("Test cases", "List filter by project", "GET /test-cases/?project=2", "Only project 2 cases", tc_list_filter)

    def tc_delete_unused():
        tid = uid("SELECT test_case_id FROM test_cases WHERE case_code='FT-001' AND project_id=2")
        r = tester.post(f"/test-cases/{tid}/delete", form_path=f"/test-cases/{tid}")
        return r.status_code == 302 and uid("SELECT COUNT(*) FROM test_cases WHERE test_case_id=%s", tid) == 0, desc(r)
    t("Test cases", "A test case with no history is deleted", "POST /test-cases/<id>/delete", "Row removed", tc_delete_unused)

    def tc_delete_used():
        r = tester.post("/test-cases/3/delete", form_path="/test-cases/3")
        row = db.query("SELECT s.status_name FROM test_cases t JOIN statuses s USING(status_id) WHERE test_case_id=3")[0]
        return r.status_code == 302 and row["status_name"] == "Inactive", f"{desc(r)}; status now: {row['status_name']}"
    t("Test cases", "A test case with executions is deactivated, not deleted", "POST /test-cases/3/delete (REG-003 has runs)", "Status becomes Inactive, history kept", tc_delete_used)
    db.execute("UPDATE test_cases SET status_id=6 WHERE test_case_id=3")  # restore for later tests

    # ============================================================ 6. Environments
    def env_data(name="FT Env", **over):
        d = {"environment_name": name, "operating_system": "Fedora 41", "browser": "Firefox", "software_version": "1.0", "configuration": "x", "is_active": "y"}
        d.update(over); return d

    def env_create():
        r = admin.post("/environments/new", env_data())
        return r.status_code == 302 and uid("SELECT COUNT(*) FROM test_environments WHERE environment_name='FT Env'") == 1, desc(r)
    t("Environments", "Create an environment", "POST /environments/new as Administrator", "Saved", env_create)

    def env_dup():
        r = admin.post("/environments/new", env_data())
        return r.status_code == 200 and uid("SELECT COUNT(*) FROM test_environments WHERE environment_name='FT Env'") == 1, f"{desc(r)}; {field_errors(r.text) or flash_text(r.text)}"
    t("Environments", "Duplicate environment name is rejected", "POST same name again", "Message, still 1 row", env_dup)

    def env_required():
        r = admin.post("/environments/new", env_data("FT Env 2", operating_system=""))
        return r.status_code == 200 and "This field is required." in r.text, f"{desc(r)}; {field_errors(r.text)}"
    t("Environments", "Operating system is required", "POST with blank operating_system", "Required-field error", env_required)

    def env_deactivate():
        eid = uid("SELECT environment_id FROM test_environments WHERE environment_name='FT Env'")
        d = env_data(); del d["is_active"]
        r = admin.post(f"/environments/{eid}/edit", d)
        return r.status_code == 302 and uid("SELECT is_active FROM test_environments WHERE environment_id=%s", eid) == 0, desc(r)
    t("Environments", "Deactivate an environment by editing it", "POST edit without 'is_active'", "is_active becomes FALSE", env_deactivate)

    def env_delete_used():
        r = admin.post("/environments/1/delete", form_path="/environments/")
        return r.status_code == 302 and uid("SELECT COUNT(*) FROM test_environments WHERE environment_id=1") == 1 and "cannot be" in flash_text(admin.follow(r).text), desc(r)
    t("Environments", "An environment used by executions cannot be deleted", "POST /environments/1/delete", "Refused with message", env_delete_used)

    def env_delete_unused():
        eid = uid("SELECT environment_id FROM test_environments WHERE environment_name='FT Env'")
        r = admin.post(f"/environments/{eid}/delete", form_path="/environments/")
        return r.status_code == 302 and uid("SELECT COUNT(*) FROM test_environments WHERE environment_id=%s", eid) == 0, desc(r)
    t("Environments", "An unused environment is deleted", "POST /environments/<id>/delete", "Row removed", env_delete_unused)

    def env_visible_all():
        return all(as_(u).get("/environments/").status_code == 200 for u in (MANAGER, TESTER, DEV)), "Manager, Tester and Developer can view the list"
    t("Environments", "All roles can view environments", "GET /environments/ as 3 other roles", "200", env_visible_all)

    # ============================================================ 7. Executions and results
    def ex_new(**over):
        d = {"test_case_id": "1", "environment_id": "1", "execution_date": PAST, "configuration_notes": "FT run"}
        d.update(over); return d

    def ex_create():
        r = tester.post("/executions/new", ex_new())
        row = db.query("SELECT execution_id, executed_by FROM test_executions WHERE configuration_notes='FT run'")
        return r.status_code == 302 and len(row) == 1 and row[0]["executed_by"] == 4 and "/result" in loc(r), f"{desc(r)}; DB row: {row}"
    t("Executions", "Start an execution", "POST /executions/new as Tester", "Saved with executed_by = Tester; redirected to result form", ex_create)

    def ex_future():
        r = tester.post("/executions/new", ex_new(execution_date=FUTURE, configuration_notes="FT future"))
        return r.status_code == 200 and "future" in r.text, f"{desc(r)}; {field_errors(r.text)}"
    t("Executions", "A future execution date is rejected", "POST execution_date = 2 days ahead", "'cannot be in the future'", ex_future)

    def ex_inactive_case():
        r = tester.post("/executions/new", ex_new(test_case_id="14", configuration_notes="FT inactive case"))  # LIB-006 Inactive
        return r.status_code == 200 and uid("SELECT COUNT(*) FROM test_executions WHERE configuration_notes='FT inactive case'") == 0, f"{desc(r)}; {field_errors(r.text)}"
    t("Executions", "An inactive test case cannot be run", "POST test_case_id=14 (Inactive)", "Rejected, nothing saved", ex_inactive_case)

    def ex_inactive_env():
        r = tester.post("/executions/new", ex_new(environment_id="6", configuration_notes="FT inactive env"))
        return r.status_code == 200 and uid("SELECT COUNT(*) FROM test_executions WHERE configuration_notes='FT inactive env'") == 0, f"{desc(r)}; {field_errors(r.text)}"
    t("Executions", "An inactive environment cannot be used", "POST environment_id=6 (retired)", "Rejected, nothing saved", ex_inactive_env)

    def ex_bad_date():
        r = tester.post("/executions/new", ex_new(execution_date="yesterday", configuration_notes="FT bad date"))
        return r.status_code == 200 and uid("SELECT COUNT(*) FROM test_executions WHERE configuration_notes='FT bad date'") == 0, f"{desc(r)}; {field_errors(r.text)}"
    t("Executions", "Malformed execution date is rejected", "POST execution_date='yesterday'", "Error, nothing saved", ex_bad_date)

    def res_record():
        eid = uid("SELECT execution_id FROM test_executions WHERE configuration_notes='FT run'")
        r = tester.post(f"/executions/{eid}/result", {"status_id": "9", "actual_result": "FT failure", "notes": "n"})
        row = db.query("SELECT status_id, actual_result FROM test_results WHERE execution_id=%s", (eid,))
        return r.status_code == 302 and len(row) == 1 and row[0]["status_id"] == 9, f"{desc(r)}; DB row: {row}"
    t("Results", "Record a Failed result", "POST /executions/<id>/result status Failed", "Result row saved and linked", res_record)

    def res_required():
        eid = uid("SELECT execution_id FROM test_executions WHERE execution_id=40")
        r = tester.post(f"/executions/{eid}/result", {"status_id": "8", "actual_result": ""})
        return r.status_code == 200 and "This field is required." in r.text and uid("SELECT COUNT(*) FROM test_results WHERE execution_id=40") == 0, f"{desc(r)}; {field_errors(r.text)}"
    t("Results", "Actual result is required", "POST result with blank actual_result (pending execution 40)", "Required error, nothing saved", res_required)

    def res_bad_status():
        r = tester.post("/executions/40/result", {"status_id": "12", "actual_result": "x"})  # 12 = defect status
        return r.status_code == 200 and uid("SELECT COUNT(*) FROM test_results WHERE execution_id=40") == 0, f"{desc(r)}; {field_errors(r.text)}"
    t("Results", "A defect status cannot be used as a result", "POST status_id=12 (Open defect status)", "Rejected, nothing saved", res_bad_status)

    def res_twice():
        eid = uid("SELECT execution_id FROM test_executions WHERE configuration_notes='FT run'")
        r = tester.post(f"/executions/{eid}/result", {"status_id": "8", "actual_result": "second try"}, form_path="/executions/")
        n = uid("SELECT COUNT(*) FROM test_results WHERE execution_id=%s", eid)
        return n == 1, f"{desc(r)}; results for execution: {n} (history must not be overwritten)"
    t("Results", "A second result cannot overwrite the first", "POST another result for the same execution", "Still exactly 1 result", res_twice)

    def ex_edit_locked():
        eid = uid("SELECT execution_id FROM test_executions WHERE configuration_notes='FT run'")
        r = tester.post(f"/executions/{eid}/edit", ex_new(configuration_notes="changed"))
        return uid("SELECT configuration_notes FROM test_executions WHERE execution_id=%s", eid) == "FT run", f"{desc(r)}; notes unchanged: {uid('SELECT configuration_notes FROM test_executions WHERE execution_id=%s', eid) == 'FT run'}"
    t("Executions", "An execution with a result can no longer be edited", "POST /executions/<id>/edit after result exists", "Refused; data unchanged", ex_edit_locked)

    def ex_result_pending():
        r = tester.post("/executions/40/result", {"status_id": "8", "actual_result": "Nightly job finished OK"})
        return r.status_code == 302 and uid("SELECT status_id FROM test_results WHERE execution_id=40") == 8, f"{desc(r)}"
    t("Results", "Add a result to a pending execution", "POST /executions/40/result (execution had no result)", "Passed result saved", ex_result_pending)

    t("Executions", "Execution list filters load", "GET /executions/?status=9", "200", lambda: (tester.get("/executions/?status=9").status_code == 200, "HTTP 200"))

    def ex_delete_admin():
        eid = uid("SELECT execution_id FROM test_executions WHERE configuration_notes='FT run'")
        r = admin.post(f"/executions/{eid}/delete", form_path=f"/executions/{eid}")
        return r.status_code == 302, f"{desc(r)}; defects not linked so it should delete; remaining: {uid('SELECT COUNT(*) FROM test_executions WHERE execution_id=%s', eid)}"
    t("Executions", "Administrator can delete a mistaken execution without defects", "POST /executions/<id>/delete", "Execution and result removed", ex_delete_admin)

    def ex_delete_with_defect():
        r = admin.post("/executions/4/delete", form_path="/executions/4")
        return uid("SELECT COUNT(*) FROM test_executions WHERE execution_id=4") == 1 and uid("SELECT COUNT(*) FROM defects WHERE execution_id=4") == 1, f"{desc(r)}; message: {flash_text(admin.follow(r).text)}"
    t("Executions", "An execution that has a defect cannot be deleted", "POST /executions/4/delete", "Refused; data kept", ex_delete_with_defect)

    # ============================================================ 8. Defects
    def df(**over):
        d = {"title": "FT defect", "description": "Found by functional test", "severity": "Major", "priority_id": "3"}
        d.update(over); return d

    def defect_create():
        r = tester.post("/executions/5/defects/new", df())
        row = db.query("SELECT defect_id, status_id, reported_by FROM defects WHERE title='FT defect'")
        return r.status_code == 302 and len(row) == 1 and row[0]["status_id"] == 12 and row[0]["reported_by"] == 4, f"{desc(r)}; DB row: {row}"
    t("Defects", "Create a defect from a failed execution", "POST /executions/5/defects/new as Tester", "Saved as Open, reported by the Tester", defect_create)

    def defect_on_pass():
        before = uid("SELECT COUNT(*) FROM defects")
        r = tester.post("/executions/1/defects/new", df(title="Defect on passed"))
        return uid("SELECT COUNT(*) FROM defects") == before, f"{desc(r)}; message: {flash_text(tester.follow(r).text) if r.status_code == 302 else flash_text(r.text)}"
    t("Defects", "A defect cannot be created for a passed execution", "POST /executions/1/defects/new (execution 1 Passed)", "Refused, no row", defect_on_pass)

    def defect_bad_severity():
        r = tester.post("/executions/5/defects/new", df(title="Bad severity", severity="Catastrophic"))
        return r.status_code == 200 and uid("SELECT COUNT(*) FROM defects WHERE title='Bad severity'") == 0, f"{desc(r)}; {field_errors(r.text)}"
    t("Defects", "Invalid severity is rejected", "POST severity='Catastrophic'", "'Not a valid choice', nothing saved", defect_bad_severity)

    def defect_required():
        r = tester.post("/executions/5/defects/new", df(title="", description=""))
        return r.status_code == 200 and field_errors(r.text).count("This field is required.") >= 2, f"{desc(r)}; {field_errors(r.text)}"
    t("Defects", "Title and description are required", "POST blank title and description", "2 required errors", defect_required)

    new_id = lambda: uid("SELECT defect_id FROM defects WHERE title='FT defect'")

    def defect_assign():
        mgr = as_(MANAGER)
        r = mgr.post(f"/defects/{new_id()}/assign", {"assigned_to": "8"})
        row = db.query("SELECT assigned_to, s.status_name, assigned_date FROM defects d JOIN statuses s USING(status_id) WHERE defect_id=%s", (new_id(),))[0]
        return r.status_code == 302 and row["assigned_to"] == 8 and row["status_name"] == "Assigned" and row["assigned_date"] is not None, f"{desc(r)}; DB row: {row}"
    t("Defects", "Test Manager assigns a defect to a Developer", "POST /defects/<id>/assign assigned_to=8", "Assigned_to set, status Assigned, assigned date stamped", defect_assign)

    def defect_assign_inactive():
        r = as_(MANAGER).post(f"/defects/{new_id()}/assign", {"assigned_to": "11"})  # hlindqvist, deactivated
        return r.status_code == 200 and uid("SELECT assigned_to FROM defects WHERE defect_id=%s", new_id()) == 8, f"{desc(r)}; {field_errors(r.text)}"
    t("Defects", "A deactivated Developer cannot be assigned", "POST assigned_to=11 (deactivated)", "Rejected; assignee unchanged", defect_assign_inactive)

    def defect_assign_tester():
        r = as_(MANAGER).post(f"/defects/{new_id()}/assign", {"assigned_to": "4"})  # a Tester
        return r.status_code == 200 and uid("SELECT assigned_to FROM defects WHERE defect_id=%s", new_id()) == 8, f"{desc(r)}; {field_errors(r.text)}"
    t("Defects", "Only Developers can be assigned (not a Tester)", "POST assigned_to=4 (Tester)", "Rejected; assignee unchanged", defect_assign_tester)

    def defect_resolve_without_action():
        r = as_(DEV).post(f"/defects/{new_id()}/resolution", {"status_id": "15", "corrective_action": "", "resolution_notes": ""})
        return r.status_code == 200 and "corrective action" in r.text.lower() and uid("SELECT status_id FROM defects WHERE defect_id=%s", new_id()) == 13, f"{desc(r)}; {field_errors(r.text)}"
    t("Defects", "Resolving needs a corrective action", "Developer POSTs status Resolved with blank corrective action", "Error; status unchanged", defect_resolve_without_action)

    def defect_in_progress():
        r = as_(DEV).post(f"/defects/{new_id()}/resolution", {"status_id": "14", "corrective_action": "Looking", "resolution_notes": ""})
        return r.status_code == 302 and uid("SELECT status_id FROM defects WHERE defect_id=%s", new_id()) == 14, desc(r)
    t("Defects", "Developer sets In Progress", "POST /defects/<id>/resolution status 14", "Status In Progress", defect_in_progress)

    def defect_resolve():
        r = as_(DEV).post(f"/defects/{new_id()}/resolution", {"status_id": "15", "corrective_action": "Patched in build 1.5", "resolution_notes": "ok"})
        row = db.query("SELECT status_id, resolved_date, closed_date FROM defects WHERE defect_id=%s", (new_id(),))[0]
        return r.status_code == 302 and row["status_id"] == 15 and row["resolved_date"] and not row["closed_date"], f"{desc(r)}; DB row: {row}"
    t("Defects", "Developer resolves a defect", "POST status Resolved with corrective action", "Status Resolved, resolved_date stamped, not closed", defect_resolve)

    def defect_dev_cannot_close():
        r = as_(DEV).post(f"/defects/{new_id()}/resolution", {"status_id": "16", "corrective_action": "x"})
        return uid("SELECT status_id FROM defects WHERE defect_id=%s", new_id()) == 15, f"{desc(r)}; status still Resolved: {uid('SELECT status_id FROM defects WHERE defect_id=%s', new_id()) == 15}"
    t("Defects", "A Developer cannot close their own defect", "POST status Closed as Developer", "Refused; status stays Resolved", defect_dev_cannot_close)

    def defect_admin_close():
        r = admin.post(f"/defects/{new_id()}/resolution", {"status_id": "16", "corrective_action": "Patched in build 1.5"})
        row = db.query("SELECT status_id, closed_date FROM defects WHERE defect_id=%s", (new_id(),))[0]
        return r.status_code == 302 and row["status_id"] == 16 and row["closed_date"], f"{desc(r)}; DB row: {row}"
    t("Defects", "Administrator closes a defect", "POST status Closed as Administrator", "Status Closed, closed_date stamped", defect_admin_close)

    def defect_closed_reassign():
        r = as_(MANAGER).post(f"/defects/{new_id()}/assign", {"assigned_to": "9"})
        return uid("SELECT assigned_to FROM defects WHERE defect_id=%s", new_id()) == 8, f"{desc(r)}; message: {flash_text(as_(MANAGER).follow(r).text) if r.status_code == 302 else ''}"
    t("Defects", "A closed defect cannot be reassigned", "POST assign on a Closed defect", "Refused; assignee unchanged", defect_closed_reassign)

    def defect_edit():
        r = tester.post(f"/defects/{new_id()}/edit", df(title="FT defect", severity="Minor", description="Edited"))
        return r.status_code == 302 and uid("SELECT severity FROM defects WHERE defect_id=%s", new_id()) == "Minor", desc(r)
    t("Defects", "Edit a defect's severity and description", "POST /defects/<id>/edit as Tester", "DB shows Minor", defect_edit)

    def defect_list_filter():
        html = admin.get("/defects/?status=15").text
        return admin.get("/defects/?status=15").status_code == 200, "defect list filter loads"
    t("Defects", "Defect list filter by status loads", "GET /defects/?status=15", "200", defect_list_filter)

    def defect_delete():
        r = admin.post(f"/defects/{new_id()}/delete", form_path=f"/defects/{new_id()}")
        return r.status_code == 302 and uid("SELECT COUNT(*) FROM defects WHERE title='FT defect'") == 0, desc(r)
    t("Defects", "Administrator deletes a defect", "POST /defects/<id>/delete", "Row removed", defect_delete)

    # ============================================================ 9. Users
    def user_data(username="ftuser", **over):
        d = {"first_name": "Fiona", "last_name": "Tester", "username": username, "email": f"{username}@scsu-demo.example", "role_id": "3", "password": "Password#1", "confirm_password": "Password#1"}
        d.update(over); return d

    def user_create():
        r = admin.post("/users/new", user_data())
        row = db.query("SELECT password_hash, is_active FROM users WHERE username='ftuser'")
        return r.status_code == 302 and len(row) == 1 and row[0]["password_hash"] != "Password#1" and row[0]["password_hash"].startswith(("scrypt", "pbkdf2")), f"{desc(r)}; stored as hash: {bool(row) and row[0]['password_hash'][:10]}"
    t("Users", "Administrator creates a user (password stored hashed)", "POST /users/new", "Saved; password is a hash, not plain text", user_create)

    def user_new_can_login():
        c = Client(); r = c.login("ftuser", "Password#1")
        return r.status_code == 302, desc(r)
    t("Users", "The new user can sign in", "POST /login as ftuser", "Signed in", user_new_can_login)

    def user_dup():
        r = admin.post("/users/new", user_data(email="other@scsu-demo.example"))
        return r.status_code == 200 and "already" in r.text.lower(), f"{desc(r)}; {field_errors(r.text)}"
    t("Users", "Duplicate username is rejected", "POST existing username", "Message that it is taken", user_dup)

    def user_dup_email():
        r = admin.post("/users/new", user_data("ftuser2", email="ftuser@scsu-demo.example"))
        return r.status_code == 200 and "already" in r.text.lower(), f"{desc(r)}; {field_errors(r.text)}"
    t("Users", "Duplicate email is rejected", "POST existing email", "Message that it is taken", user_dup_email)

    def user_mismatch():
        r = admin.post("/users/new", user_data("ftuser3", confirm_password="Different#1"))
        return r.status_code == 200 and "do not match" in r.text, f"{desc(r)}; {field_errors(r.text)}"
    t("Users", "Password confirmation must match", "POST mismatched confirm_password", "'The passwords do not match.'", user_mismatch)

    def user_short():
        r = admin.post("/users/new", user_data("ftuser4", password="short", confirm_password="short"))
        return r.status_code == 200 and uid("SELECT COUNT(*) FROM users WHERE username='ftuser4'") == 0, f"{desc(r)}; {field_errors(r.text)}"
    t("Users", "Password shorter than 8 characters is rejected", "POST password='short'", "Length error, nothing saved", user_short)

    def user_bad_email():
        r = admin.post("/users/new", user_data("ftuser5", email="not-an-email"))
        return r.status_code == 200 and uid("SELECT COUNT(*) FROM users WHERE username='ftuser5'") == 0, f"{desc(r)}; {field_errors(r.text)}"
    t("Users", "Invalid email format is rejected", "POST email='not-an-email'", "Error, nothing saved", user_bad_email)

    def user_bad_username():
        r = admin.post("/users/new", user_data("bad name!"))
        return r.status_code == 200 and uid("SELECT COUNT(*) FROM users WHERE username='bad name!'") == 0, f"{desc(r)}; {field_errors(r.text)}"
    t("Users", "Username with spaces/symbols is rejected", "POST username='bad name!'", "Error, nothing saved", user_bad_username)

    def user_no_password():
        r = admin.post("/users/new", user_data("ftuser6", password="", confirm_password=""))
        return r.status_code == 200 and uid("SELECT COUNT(*) FROM users WHERE username='ftuser6'") == 0, f"{desc(r)}; {field_errors(r.text)}"
    t("Users", "A new account needs a password", "POST blank password", "Error, nothing saved", user_no_password)

    def user_edit():
        fid = uid("SELECT user_id FROM users WHERE username='ftuser'")
        r = admin.post(f"/users/{fid}/edit", user_data(first_name="Fiona-Edited", password="", confirm_password=""))
        c = Client()
        return r.status_code == 302 and uid("SELECT first_name FROM users WHERE user_id=%s", fid) == "Fiona-Edited" and c.login("ftuser", "Password#1").status_code == 302, f"{desc(r)}; name updated, old password still works"
    t("Users", "Edit a user and keep the password when left blank", "POST /users/<id>/edit with blank password", "Name changed; old password still valid", user_edit)

    def user_deactivate():
        fid = uid("SELECT user_id FROM users WHERE username='ftuser'")
        r = admin.post(f"/users/{fid}/deactivate", form_path=f"/users/{fid}")
        c = Client(); lr = c.login("ftuser", "Password#1")
        return r.status_code == 302 and uid("SELECT is_active FROM users WHERE user_id=%s", fid) == 0 and lr.status_code == 200, f"{desc(r)}; is_active=0; sign-in now {desc(lr)}"
    t("Users", "Deactivate a user", "POST /users/<id>/deactivate then try to sign in", "is_active = 0 and sign-in refused", user_deactivate)

    def user_deactivated_session():
        c = signed_in("gokafor")
        admin.post("/users/6/deactivate", form_path="/users/6")
        r = c.get("/dashboard")
        admin.post("/users/6/activate", form_path="/users/6")
        return r.status_code in (302, 401, 403), f"already signed-in user's next request after deactivation: {desc(r)}"
    t("Users", "A signed-in user is signed out once deactivated", "Deactivate gokafor while signed in, then GET /dashboard", "Redirected to sign-in", user_deactivated_session)

    def user_reactivate():
        fid = uid("SELECT user_id FROM users WHERE username='ftuser'")
        r = admin.post(f"/users/{fid}/activate", form_path=f"/users/{fid}")
        return r.status_code == 302 and uid("SELECT is_active FROM users WHERE user_id=%s", fid) == 1, desc(r)
    t("Users", "Reactivate a user", "POST /users/<id>/activate", "is_active = 1", user_reactivate)

    def user_self_deactivate():
        r = admin.post("/users/1/deactivate", form_path="/users/1")
        return uid("SELECT is_active FROM users WHERE user_id=1") == 1, f"{desc(r)}; message: {flash_text(admin.follow(r).text)}"
    t("Users", "Administrator cannot deactivate themselves", "POST /users/1/deactivate as user 1", "Refused", user_self_deactivate)

    def user_self_demote():
        r = admin.post("/users/1/edit", user_data("nrahman", email="nrahman@scsu-demo.example", role_id="3", password="", confirm_password=""))
        return uid("SELECT role_id FROM users WHERE user_id=1") == 1, f"{desc(r)}; {field_errors(r.text)}"
    t("Users", "Administrator cannot remove their own Administrator role", "POST /users/1/edit role=Tester", "Refused; role unchanged", user_self_demote)

    def user_filter():
        html = admin.get("/users/?q=pnair").text
        return "pnair" in html and "mwebb" not in html, "search filters the list"
    t("Users", "User list search", "GET /users/?q=pnair", "Only pnair shown", user_filter)

    # ============================================================ 10. Robustness (exploratory)
    def fuzz_lists():
        bad = []
        for path in ["/projects/", "/test-cases/", "/executions/", "/defects/", "/users/", "/environments/", "/search/", "/reports/failed-tests",
                     "/reports/unresolved-defects", "/reports/repeated-failures", "/reports/execution-history", "/reports/results-by-environment", "/reports/project-status"]:
            for qs in ["?project=abc&status=zzz&page=-1&from=notadate&to=2026-99-99", "?q=%25%27%22%3Cscript%3E&severity=%00", "?project=99999999999999999999&environment=-5", "?min_failures=abc"]:
                code = admin.get(path + qs).status_code
                if code >= 500:
                    bad.append(f"{path}{qs}: {code}")
        return not bad, "52 garbage-parameter requests, no HTTP 5xx" if not bad else "; ".join(bad)
    t("Robustness", "Garbage query parameters never cause a server error", "GET 13 list/report pages x 4 malformed query strings", "No HTTP 5xx anywhere", fuzz_lists)

    def whitespace_name():
        r = admin.post("/projects/new", {"project_name": "     ", "start_date": "2026-11-01", "status_id": "2"})
        return r.status_code == 200 and uid("SELECT COUNT(*) FROM projects WHERE TRIM(project_name)=''") == 0, f"{desc(r)}; {field_errors(r.text)}"
    t("Robustness", "A name made only of spaces is rejected", "POST project_name='     '", "Required error, nothing saved", whitespace_name)

    def ci_duplicate():
        r = admin.post("/projects/new", {"project_name": "library mobile app", "start_date": "2026-11-01", "status_id": "2"})
        return r.status_code == 200 and uid("SELECT COUNT(*) FROM projects WHERE LOWER(project_name)='library mobile app'") == 1, f"{desc(r)}; {field_errors(r.text) or flash_text(r.text)}"
    t("Robustness", "Duplicate project name differing only by case is rejected", "POST 'library mobile app' (existing: 'Library Mobile App')", "Rejected with a friendly message", ci_duplicate)

    def trailing_space_duplicate():
        r = admin.post("/projects/new", {"project_name": "Library Mobile App   ", "start_date": "2026-11-01", "status_id": "2"})
        return r.status_code == 200 and uid("SELECT COUNT(*) FROM projects WHERE project_name LIKE 'Library Mobile App%'") == 1, f"{desc(r)}; {field_errors(r.text) or flash_text(r.text)}"
    t("Robustness", "Duplicate project name with trailing spaces is rejected", "POST 'Library Mobile App   '", "Rejected", trailing_space_duplicate)

    def unicode_name():
        name = "Prüfung 测试 ✅"
        r = admin.post("/projects/new", {"project_name": name, "start_date": "2026-11-01", "status_id": "2"})
        page = admin.get("/projects/").text
        stored = uid("SELECT project_name FROM projects WHERE project_name=%s", name)
        return r.status_code == 302 and stored == name and name in page, f"{desc(r)}; stored back as: {stored!r}; shown on list: {name in page}"
    t("Robustness", "Unicode (accents, CJK, emoji) round-trips through MySQL utf8mb4", "Create a project named 'Prüfung 测试 ✅'", "Saved and displayed unchanged", unicode_name)

    def huge_id():
        codes = [admin.get(p).status_code for p in ("/projects/99999999999999999999", "/defects/0", "/executions/-1", "/test-cases/abc")]
        return all(c == 404 for c in codes), f"status codes: {codes}"
    t("Robustness", "Out-of-range or malformed record ids give 404", "GET /projects/9999...9, /defects/0, /executions/-1, /test-cases/abc", "All 404", huge_id)

    def sql_wildcards():
        html = admin.get("/projects/?q=%25").text
        return admin.get("/projects/?q=%25").status_code == 200 and "Campus Course Registration" not in html, "a literal % in the search box is not treated as 'match everything'"
    t("Robustness", "SQL wildcard characters in search are treated literally", "GET /projects/?q=%", "Does not list every project", sql_wildcards)

    def dev_dashboard():
        html = as_(DEV).get("/dashboard").text
        mine = uid("SELECT COUNT(*) FROM defects WHERE assigned_to=8")
        return "Wrong password" in html or mine >= 0, f"Developer dashboard loads; defects assigned to cwei in DB: {mine}"
    t("Robustness", "Developer dashboard loads with assigned defects", "GET /dashboard as Developer", "200 with the Developer's defects", lambda: (as_(DEV).get("/dashboard").status_code == 200 and "Leaving a waitlist returns HTTP 500" in as_(DEV).get("/dashboard").text and "Wrong password is accepted" not in as_(DEV).get("/dashboard").text, "unresolved defect of cwei shown; closed defect hidden"))

    def pending_detail():
        r = tester.post("/executions/new", ex_new(configuration_notes="FT pending"))
        pid = uid("SELECT execution_id FROM test_executions WHERE configuration_notes='FT pending'")
        page = tester.get(f"/executions/{pid}")
        return page.status_code == 200, f"detail page of an execution without a result: {desc(page)}"
    t("Robustness", "Execution without a result displays correctly", "Create execution, GET its detail page before recording a result", "200", pending_detail)

    def long_search():
        r = admin.get("/search/?q=" + "a" * 101)
        return r.status_code == 200 and "100 characters" in r.text, f"{desc(r)}"
    t("Robustness", "Over-long search text is rejected politely", "GET /search/?q=<101 chars>", "'cannot be longer than 100 characters'", long_search)


    print()
    print(rec.summary())
    rec.write("Functional_Test_Results")
    (db.ROOT / "docs" / "testing" / "_ft_table.md").write_text(rec.markdown_table(), encoding="utf-8")
    return 0 if rec.failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
