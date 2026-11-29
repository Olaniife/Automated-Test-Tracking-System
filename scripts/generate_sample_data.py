"""Generate database/sample_data.sql: realistic, fictional data for every table.

Run:  uv run python scripts/generate_sample_data.py
The output is deterministic (no random values), so the committed SQL file always
matches what this script produces. Rows are written in foreign-key order.

Every account uses the demo password "Sample#2026" (hash generated with Werkzeug scrypt,
the same hashing the application uses).
"""

from datetime import datetime, timedelta
from pathlib import Path

from werkzeug.security import generate_password_hash

OUT = Path(__file__).resolve().parents[1] / "database" / "sample_data.sql"
DEMO_PASSWORD = "Sample#2026"
BASE = datetime(2026, 10, 5, 9, 0)  # first test day


def q(value):
    """SQL literal."""
    if value is None:
        return "NULL"
    if isinstance(value, bool):
        return "TRUE" if value else "FALSE"
    if isinstance(value, datetime):
        return f"'{value:%Y-%m-%d %H:%M:%S}'"
    if isinstance(value, (int, float)):
        return str(value)
    return "'" + str(value).replace("\\", "\\\\").replace("'", "''") + "'"


def insert(table, columns, rows):
    lines = [f"INSERT INTO {table} ({', '.join(columns)}) VALUES"]
    for i, row in enumerate(rows):
        end = "," if i < len(rows) - 1 else ";"
        lines.append("    (" + ", ".join(q(v) for v in row) + ")" + end)
    return "\n".join(lines) + "\n"


# Lookup ids come from the INSERTs at the end of database/draft_schema.sql.
ROLE = {"Administrator": 1, "Test Manager": 2, "Tester": 3, "Developer": 4}
PRI = {"Low": 1, "Medium": 2, "High": 3, "Critical": 4}
PROJECT_ST = {"Planned": 1, "Active": 2, "On Hold": 3, "Completed": 4}
CASE_ST = {"Draft": 5, "Active": 6, "Inactive": 7}
RES = {"Passed": 8, "Failed": 9, "Blocked": 10, "Skipped": 11}
DEF = {"Open": 12, "Assigned": 13, "In Progress": 14, "Resolved": 15, "Closed": 16, "Reopened": 17}

# users: (first, last, username, role, active)
USERS = [
    ("Nadia", "Rahman", "nrahman", "Administrator", True),
    ("Marcus", "Webb", "mwebb", "Test Manager", True),
    ("Elena", "Petrova", "epetrova", "Test Manager", True),
    ("Priya", "Nair", "pnair", "Tester", True),
    ("Tomas", "Alvarez", "talvarez", "Tester", True),
    ("Grace", "Okafor", "gokafor", "Tester", True),
    ("Liam", "Fischer", "lfischer", "Tester", False),  # deactivated account
    ("Chen", "Wei", "cwei", "Developer", True),
    ("Sofia", "Marino", "smarino", "Developer", True),
    ("Daniel", "Brooks", "dbrooks", "Developer", True),
    ("Hannah", "Lindqvist", "hlindqvist", "Developer", False),  # deactivated developer
]
uid = {u[2]: i + 1 for i, u in enumerate(USERS)}

# (name, os, browser, version, configuration, active)
ENVS = [
    ("Windows 11 / Chrome 130", "Windows 11", "Chrome", "130.0", "Selenium Grid, 1920x1080", True),
    ("Windows 11 / Edge 130", "Windows 11", "Edge", "130.0", "Selenium Grid, 1920x1080", True),
    ("macOS 14 / Safari 18", "macOS 14", "Safari", "18.0", "Selenium Grid, Retina display", True),
    ("Ubuntu 24.04 / Firefox 131", "Ubuntu 24.04", "Firefox", "131.0", "Headless, Docker image ci-firefox", True),
    ("Android 15 / Chrome Mobile", "Android 15", "Chrome Mobile", "130.0", "Emulator Pixel 8", True),
    ("Windows 10 / Chrome 118 (retired)", "Windows 10", "Chrome", "118.0", "Legacy lab machine", False),
]

# name, description, start, end, status, created_by
PROJECTS = [
    ("Campus Course Registration Portal",
     "Student web portal for browsing courses, registering, and managing waitlists.",
     "2026-08-17", None, "Active", "mwebb"),
    ("Library Mobile App",
     "Mobile-first catalogue search, holds, and renewals for the university library.",
     "2026-09-01", None, "Active", "epetrova"),
    ("Online Bookstore Checkout",
     "Cart, payment, and order-confirmation flow of the campus bookstore.",
     "2026-06-01", "2026-09-30", "Completed", "mwebb"),
    ("Alumni Donation Tracker",
     "Planned donation pledge and receipt system for the alumni office.",
     "2027-01-11", None, "Planned", "epetrova"),
]

# (project_id, username, responsibility)
ASSIGNMENTS = [
    (1, "mwebb", "Test lead"), (1, "pnair", "Functional testing"), (1, "talvarez", "Regression testing"),
    (1, "cwei", "Backend fixes"), (1, "smarino", "Frontend fixes"),
    (2, "epetrova", "Test lead"), (2, "gokafor", "Mobile testing"), (2, "talvarez", "API testing"),
    (2, "dbrooks", "Developer"),
    (3, "mwebb", "Test lead"), (3, "pnair", "Payment testing"), (3, "cwei", "Developer"),
    (4, "epetrova", "Planner"),
]

# project, code, title, description, expected, priority, status, creator
CASES = [
    (1, "REG-001", "Student signs in with valid credentials", "Open the sign-in page, enter a valid student ID and password, press Sign in.", "The student dashboard is displayed.", "High", "Active", "pnair"),
    (1, "REG-002", "Sign-in rejects a wrong password", "Enter a valid student ID with an incorrect password.", "An 'Invalid credentials' message is shown and no session is created.", "Critical", "Active", "pnair"),
    (1, "REG-003", "Register for an open course section", "Search for CSCI 695 section 01 and press Register.", "The course appears in the student's schedule and the seat count drops by one.", "High", "Active", "pnair"),
    (1, "REG-004", "Registration blocked when section is full", "Attempt to register for a section with 0 open seats.", "Registration is refused and the student is offered the waitlist.", "High", "Active", "talvarez"),
    (1, "REG-005", "Join and leave a waitlist", "Join the waitlist for a full section, then leave it.", "Waitlist position is shown, then removed after leaving.", "Medium", "Active", "talvarez"),
    (1, "REG-006", "Schedule conflict detection", "Register for two sections that meet at the same time.", "The second registration is refused with a conflict message.", "High", "Active", "pnair"),
    (1, "REG-007", "Export schedule as PDF", "Open My Schedule and press Export PDF.", "A PDF listing all registered courses downloads.", "Low", "Draft", "talvarez"),
    (1, "REG-008", "Session timeout after inactivity", "Stay idle for 30 minutes then press any link.", "The user is redirected to the sign-in page.", "Medium", "Active", "pnair"),
    (2, "LIB-001", "Search catalogue by title", "Type 'Database Systems' in the search box.", "At least one matching book is listed with availability.", "High", "Active", "gokafor"),
    (2, "LIB-002", "Place a hold on a checked-out book", "Open a checked-out title and press Place hold.", "Hold is confirmed and queue position shown.", "Medium", "Active", "gokafor"),
    (2, "LIB-003", "Renew a borrowed item", "Open Loans and press Renew on an item with no holds.", "Due date moves forward by 14 days.", "Medium", "Active", "talvarez"),
    (2, "LIB-004", "Renewal refused when item has holds", "Press Renew on an item that has another patron's hold.", "Renewal is refused with an explanatory message.", "Medium", "Active", "gokafor"),
    (2, "LIB-005", "Barcode scan adds item to loans", "Scan a valid item barcode with the camera.", "The item is added to current loans.", "High", "Active", "talvarez"),
    (2, "LIB-006", "Offline mode shows saved loans", "Disable the network and open Loans.", "Previously loaded loans display with an offline banner.", "Low", "Inactive", "gokafor"),
    (3, "BKS-001", "Add item to cart", "Press Add to cart on a textbook.", "Cart count increases by one.", "High", "Active", "pnair"),
    (3, "BKS-002", "Pay with a valid credit card", "Check out using a valid test card number.", "Order is confirmed and a receipt emailed.", "Critical", "Active", "pnair"),
    (3, "BKS-003", "Declined card shows error", "Check out using a card that the test gateway declines.", "A 'Payment declined' message is shown; the cart is kept.", "High", "Active", "pnair"),
    (3, "BKS-004", "Apply a valid discount code", "Enter code STUDENT10 at checkout.", "A 10% discount is applied to the subtotal.", "Medium", "Active", "pnair"),
    (3, "BKS-005", "Order total rounds to cents", "Add three items priced 9.99 with a 7.25% tax.", "Total is 32.14 with no fractional cents.", "Medium", "Active", "pnair"),
]
CASE_ID = {c[1]: i + 1 for i, c in enumerate(CASES)}

# executions: (case, env_id, tester, day_offset, hour, result, actual_result, notes)
RUNS = [
    ("REG-001", 1, "pnair", 0, 9, "Passed", "Dashboard displayed in 1.2 s.", None),  # 1
    ("REG-001", 3, "pnair", 0, 11, "Passed", "Dashboard displayed.", None),  # 2
    ("REG-001", 4, "talvarez", 1, 9, "Passed", "Dashboard displayed.", None),  # 3
    ("REG-002", 1, "pnair", 0, 10, "Failed", "The account was signed in with a wrong password.", "Reproduced twice."),  # 4
    ("REG-002", 2, "pnair", 1, 10, "Failed", "Wrong password accepted again.", None),  # 5
    ("REG-002", 1, "talvarez", 8, 14, "Passed", "Invalid credentials message shown.", "Retest after fix."),  # 6
    ("REG-003", 1, "pnair", 0, 13, "Passed", "Course added; seats 24 -> 23.", None),  # 7
    ("REG-003", 2, "talvarez", 2, 9, "Failed", "Seat count did not change after registration.", None),  # 8
    ("REG-003", 2, "talvarez", 9, 9, "Passed", "Seat count updated.", "Retest after fix."),  # 9
    ("REG-004", 1, "talvarez", 1, 13, "Passed", "Waitlist offer shown.", None),  # 10
    ("REG-004", 5, "talvarez", 3, 13, "Passed", "Waitlist offer shown on mobile.", None),  # 11
    ("REG-005", 1, "talvarez", 2, 11, "Failed", "Leaving the waitlist returned a 500 error page.", None),  # 12
    ("REG-005", 4, "talvarez", 3, 11, "Failed", "Same 500 error on Firefox.", "Fails in every browser."),  # 13
    ("REG-005", 1, "pnair", 10, 11, "Failed", "Still 500 after build 1.4.2.", "Fix not effective."),  # 14
    ("REG-006", 1, "pnair", 2, 14, "Passed", "Conflict message shown.", None),  # 15
    ("REG-006", 3, "pnair", 3, 14, "Blocked", "Cannot reach schedule page; test server unavailable.", "Environment outage."),  # 16
    ("REG-007", 1, "talvarez", 4, 10, "Skipped", "Feature not yet implemented.", "Test case still in Draft."),  # 17
    ("REG-008", 4, "pnair", 4, 15, "Passed", "Redirected after 30 minutes.", None),  # 18
    ("REG-008", 1, "pnair", 11, 15, "Passed", "Redirected after 30 minutes.", None),  # 19
    ("LIB-001", 5, "gokafor", 5, 9, "Passed", "Results shown in 0.8 s.", None),  # 20
    ("LIB-001", 3, "gokafor", 5, 10, "Passed", "Results shown.", None),  # 21
    ("LIB-002", 5, "gokafor", 5, 11, "Passed", "Hold placed; position 2.", None),  # 22
    ("LIB-003", 5, "talvarez", 6, 9, "Failed", "Due date unchanged after renewal.", None),  # 23
    ("LIB-003", 3, "talvarez", 12, 9, "Passed", "Due date moved 14 days.", "Retest after fix."),  # 24
    ("LIB-004", 5, "gokafor", 6, 11, "Passed", "Refusal message shown.", None),  # 25
    ("LIB-005", 5, "talvarez", 6, 13, "Failed", "Camera permission prompt never appears.", None),  # 26
    ("LIB-005", 5, "talvarez", 13, 13, "Failed", "Camera still not opened.", "Fix not effective."),  # 27
    ("LIB-005", 3, "gokafor", 13, 14, "Blocked", "No physical iOS device available.", None),  # 28
    ("LIB-006", 5, "gokafor", 7, 10, "Skipped", "Test case inactive.", None),  # 29
    ("BKS-001", 1, "pnair", -60, 10, "Passed", "Cart count updated.", None),  # 30
    ("BKS-001", 2, "pnair", -60, 11, "Passed", "Cart count updated.", None),  # 31
    ("BKS-002", 1, "pnair", -59, 10, "Passed", "Order confirmed, receipt received.", None),  # 32 (not failing)
    ("BKS-002", 3, "pnair", -59, 11, "Failed", "Receipt email not sent.", None),  # 33
    ("BKS-002", 3, "pnair", -45, 11, "Passed", "Receipt email received.", "Retest after fix."),  # 34
    ("BKS-003", 1, "pnair", -58, 10, "Passed", "Declined message shown.", None),  # 35
    ("BKS-004", 1, "pnair", -58, 13, "Failed", "Discount applied twice (20%).", None),  # 36
    ("BKS-004", 4, "pnair", -44, 13, "Passed", "Single 10% discount.", "Retest after fix."),  # 37
    ("BKS-005", 1, "pnair", -57, 9, "Failed", "Total was 32.13 instead of 32.14.", None),  # 38
    ("BKS-005", 1, "pnair", -43, 9, "Failed", "Total still 32.13.", "Fix rejected."),  # 39
    ("REG-001", 2, "pnair", 14, 9, None, None, None),  # 40: started, result not yet recorded
]

# defects: (run#, title, description, severity, priority, status, reporter, assignee,
#           corrective action, resolution notes, days to assigned/resolved/closed)
DEFECTS = [
    (4, "Wrong password is accepted at sign-in", "Signing in with a valid ID and an incorrect password opens the dashboard.", "Critical", "Critical", "Closed", "pnair", "cwei", "Password comparison now uses the stored hash.", "Verified in run 6.", 0, 5, 7),
    (8, "Seat count not decremented after registration", "Registering for a section leaves the open-seat count unchanged.", "Major", "High", "Closed", "talvarez", "smarino", "Seat update moved inside the registration transaction.", "Verified in run 9.", 1, 6, 7),
    (12, "Leaving a waitlist returns HTTP 500", "Pressing Leave waitlist throws an unhandled exception in every browser.", "Major", "High", "Reopened", "talvarez", "cwei", "Null check added for position.", "Fix in build 1.4.2 did not resolve the error.", 1, None, None),
    (23, "Renewal does not move due date", "Renew returns success but the due date stays the same.", "Major", "Medium", "Closed", "talvarez", "dbrooks", "Due-date calculation corrected.", "Verified in run 24.", 1, 5, 6),
    (26, "Camera never opens for barcode scan", "The camera permission prompt does not appear on Android.", "Minor", "Medium", "In Progress", "talvarez", "dbrooks", "Investigating permission manifest.", None, 1, None, None),
    (33, "Receipt email not sent after card payment", "No receipt email is generated for successful orders.", "Major", "High", "Closed", "pnair", "cwei", "Mail job enabled for new orders.", "Verified in run 34.", 1, 10, 12),
    (36, "Discount code applied twice", "STUDENT10 yields a 20% discount.", "Critical", "Critical", "Closed", "pnair", "cwei", "Discount applied once per order.", "Verified in run 37.", 0, 12, 13),
    (38, "Order total off by one cent", "Rounding is applied per line item instead of on the total.", "Minor", "Low", "Resolved", "pnair", "cwei", "Rounding moved to the order total.", "Awaiting retest.", 1, 14, None),
    (39, "Rounding fix did not resolve cent error", "Retest still shows 32.13.", "Minor", "Low", "Open", "pnair", None, None, None, None, None, None),
    (13, "Leave-waitlist button misaligned on Firefox", "The Leave button overlaps the position text at widths below 600 px.", "Trivial", "Low", "Assigned", "talvarez", "smarino", None, None, 0, None, None),
]


def build():
    pw = generate_password_hash(DEMO_PASSWORD)
    out = [
        "-- Sample data for the Automated Test Tracking System (realistic, fictional).",
        "-- Generated by scripts/generate_sample_data.py - do not edit by hand.",
        "-- Load AFTER database/draft_schema.sql into an empty automated_test_tracking database.",
        "-- Every account's demo password is: Sample#2026",
        "USE automated_test_tracking;",
        "START TRANSACTION;",
        "",
        "-- roles, priorities and statuses are already loaded by draft_schema.sql",
        "",
    ]
    t0 = BASE - timedelta(days=60)
    out.append("-- users")
    out.append(insert(
        "users",
        ["user_id", "role_id", "first_name", "last_name", "username", "email", "password_hash",
         "is_active", "created_at"],
        [(i + 1, ROLE[u[3]], u[0], u[1], u[2], f"{u[2]}@scsu-demo.example", pw, u[4], t0)
         for i, u in enumerate(USERS)]))
    out.append("-- test_environments")
    out.append(insert(
        "test_environments",
        ["environment_id", "environment_name", "operating_system", "browser", "software_version",
         "configuration", "is_active"],
        [(i + 1, *e) for i, e in enumerate(ENVS)]))
    out.append("-- projects")
    out.append(insert(
        "projects",
        ["project_id", "project_name", "description", "start_date", "end_date", "status_id",
         "created_by", "created_at"],
        [(i + 1, p[0], p[1], p[2], p[3], PROJECT_ST[p[4]], uid[p[5]], t0) for i, p in enumerate(PROJECTS)]))
    out.append("-- project_assignments")
    out.append(insert(
        "project_assignments", ["project_id", "user_id", "responsibility", "assigned_at"],
        [(a[0], uid[a[1]], a[2], t0) for a in ASSIGNMENTS]))
    out.append("-- test_cases")
    out.append(insert(
        "test_cases",
        ["test_case_id", "project_id", "case_code", "title", "description", "expected_result",
         "priority_id", "status_id", "created_by", "created_at"],
        [(i + 1, c[0], c[1], c[2], c[3], c[4], PRI[c[5]], CASE_ST[c[6]], uid[c[7]], t0 + timedelta(days=1))
         for i, c in enumerate(CASES)]))
    runs, results, run_time = [], [], {}
    for n, r in enumerate(RUNS, start=1):
        case, env, tester, day, hour, res, actual, notes = r
        when = BASE.replace(hour=hour) + timedelta(days=day)
        run_time[n] = when
        runs.append((n, CASE_ID[case], env, uid[tester], when, f"Build 1.4.{max(day, 0) // 7}", when))
        if res:
            results.append((len(results) + 1, n, RES[res], actual, notes, when + timedelta(minutes=20)))
    out.append("-- test_executions")
    out.append(insert(
        "test_executions",
        ["execution_id", "test_case_id", "environment_id", "executed_by", "execution_date",
         "configuration_notes", "created_at"], runs))
    out.append("-- test_results (one per execution; execution 40 is still pending, so it has none)")
    out.append(insert(
        "test_results",
        ["result_id", "execution_id", "status_id", "actual_result", "notes", "recorded_at"], results))
    rows = []
    for i, d in enumerate(DEFECTS, start=1):
        run, title, desc, sev, pri, st, rep, asg, act, notes, da, dr, dc = d
        base = run_time[run] + timedelta(minutes=30)
        rows.append((
            i, run, title, desc, sev, PRI[pri], DEF[st], uid[rep], uid[asg] if asg else None, act, notes,
            base,
            base + timedelta(days=da) if da is not None and asg else None,
            base + timedelta(days=dr) if dr is not None else None,
            base + timedelta(days=dc) if dc is not None else None))
    out.append("-- defects")
    out.append(insert(
        "defects",
        ["defect_id", "execution_id", "title", "description", "severity", "priority_id", "status_id",
         "reported_by", "assigned_to", "corrective_action", "resolution_notes", "reported_date",
         "assigned_date", "resolved_date", "closed_date"], rows))
    out.append("COMMIT;")
    return "\n".join(out)


if __name__ == "__main__":
    OUT.write_text(build() + "\n", encoding="utf-8", newline="\n")
    print(f"Wrote {OUT}")
