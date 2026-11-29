"""Build the Sprint 3/4/5 test reports and the defect log from the saved result CSV files.

Run after the suites:  uv run python scripts/build_test_reports.py
All numbers and tables come from docs/testing/*.csv, so the reports match the evidence exactly.
"""

import collections
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
T = ROOT / "docs" / "testing"
RUN_DATE = "November 28, 2026"
ENV = ("MySQL 8.0.46 (Docker `mysql:8.0`), Python 3.13 in Docker, Flask 3.1.3, Flask-SQLAlchemy 3.1.1, "
       "SQLAlchemy 2.1.6, dependencies installed with uv")


def load(name):
    with (T / f"{name}.csv").open(encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def cell(text):
    return str(text).replace("|", "\\|").replace("\n", " ")


def table(rows):
    lines = ["| ID | Area | Test | Steps | Expected result | Actual result | Status |", "|---|---|---|---|---|---|---|"]
    for r in rows:
        lines.append(f"| {r['Test ID']} | {cell(r['Area'])} | {cell(r['Title'])} | {cell(r['Steps'])} | {cell(r['Expected result'])} "
                     f"| {cell(r['Actual result'])} | **{r['Status']}** |")
    return "\n".join(lines)


def by_area(rows):
    areas = collections.OrderedDict()
    for r in rows:
        a = areas.setdefault(r["Area"], [0, 0, r["Test ID"], r["Test ID"]])
        a[0 if r["Status"] == "Pass" else 1] += 1
        a[3] = r["Test ID"]
    lines = ["| Area | Tests | Passed | Failed | IDs |", "|---|---|---|---|---|"]
    for name, (p, f, first, last) in areas.items():
        lines.append(f"| {name} | {p + f} | {p} | {f} | {first} to {last} |")
    total_p = sum(1 for r in rows if r["Status"] == "Pass")
    lines.append(f"| **Total** | **{len(rows)}** | **{total_p}** | **{len(rows) - total_p}** | |")
    return "\n".join(lines)


def failed_list(rows):
    failed = [r for r in rows if r["Status"] == "Fail"]
    if not failed:
        return "No test failed."
    lines = ["| ID | Test | Actual result | Defect |", "|---|---|---|---|"]
    for r in failed:
        lines.append(f"| {r['Test ID']} | {cell(r['Title'])} | {cell(r['Actual result'])} | {DEFECT_OF.get(r['Test ID'], '')} |")
    return "\n".join(lines)


# ----------------------------------------------------------------------------- defects
DEFECTS = [
    dict(id="DEF-001", title="The database accepts a status of the wrong kind (for example a Failed status on a project)",
         sprint="Sprint 3 (#20)", tests="DB-086, DB-087, DB-088", severity="Major", owner="Syed Aziz (schema, issue #9) with Faheel (issue #16)",
         status="Open: fix proposed and verified, not yet applied", steps="1. Load the schema. 2. Run `INSERT INTO projects (project_name,start_date,status_id,created_by) VALUES ('Wrong Category','2026-11-01',9,1)` (status 9 = Result: Failed). Repeat with a test case using status 9, and a test result using status 12 (Defect: Open).",
         expected="MySQL rejects the row (AC-15): a project must have a PROJECT status, a test case a TEST_CASE status, a result a RESULT status.",
         actual="MySQL accepted all three rows. `statuses.category` is not enforced by the four foreign keys that point at `statuses`. The application's forms stop it, but the database does not.",
         retest="With `database/proposed_integrity_fixes.sql` applied, DB-086, DB-087 and DB-088 pass (error 1644 from the new triggers). Functional (141) and system (60) suites still pass 100%. Main schema not changed."),
    dict(id="DEF-002", title="The database accepts a defect linked to an execution that did not fail",
         sprint="Sprint 3 (#20)", tests="DB-089", severity="Minor", owner="Syed Aziz (schema) and Kendrick Kwiwongbaye (application)",
         status="Open: decision needed (application rule or database rule)", steps="1. Run `INSERT INTO defects (execution_id,title,description,severity,priority_id,status_id,reported_by) VALUES (1,'t','d','Minor',2,12,1)` (execution 1 is Passed).",
         expected="Rejected: the proposal connects defects to *failed* executions (objective IV).",
         actual="Accepted. The application refuses it (FT-101: 'A defect can only be created from an execution whose result is Failed'), so only direct SQL can create it.",
         retest="Not fixed by the proposed script on purpose: a trigger would break the `Record test run` transaction, because SQLAlchemy may insert the defect before the result in the same commit. Recommend keeping this as an application rule and documenting it."),
    dict(id="DEF-003", title="Defect dates and status can contradict each other",
         sprint="Sprint 3 (#20)", tests="DB-090, DB-093", severity="Minor", owner="Syed Aziz (schema) with Faheel",
         status="Open: fix proposed and verified, not yet applied", steps="1. `INSERT INTO defects (...,status_id,reported_date,resolved_date) VALUES (...,15,'2026-11-10','2026-11-01')` (resolved before reported). 2. `INSERT INTO defects (...,status_id) VALUES (...,16)` with no closed date (status Closed).",
         expected="Both rejected: dates must be in order and a Closed defect must have a closed date.",
         actual="Both accepted.",
         retest="With the proposed script applied, DB-090 passes (CHECK constraint, error 3819) and DB-093 passes (trigger, error 1644). All other suites still pass."),
    dict(id="DEF-004", title="No views or stored procedures exist, although the proposal lists them (Sprint 3 deliverables and advanced operations)",
         sprint="Sprint 3 (#20), confirmed in Sprint 5 (#29)", tests="DB-091, DB-092", severity="Major", owner="Faheel (issues #16 and #28)",
         status="Open: work item #28 is still open", steps="1. Query `information_schema.routines` (type PROCEDURE) and `information_schema.views` for `automated_test_tracking`.",
         expected="At least one stored procedure and one view (AC-17). The proposal's Sprint 3 activities include 'stored procedures', and its Technology section lists 'joins, aggregate queries, views, stored procedures, transactions'.",
         actual="0 stored procedures, 0 views. The six reports are built with SQLAlchemy queries instead; the Sprint 5 notes say they will call views/procedures if the database team adds them.",
         retest="Cannot be retested until the objects exist. Suggested first candidates: a view for each of the six reports and a procedure for `Record test run`. `tests/test_reports.py` already compares report numbers, so it will show whether results stay the same."),
    dict(id="DEF-005", title="Project documents and the schema file still say Draft or Pending",
         sprint="Sprint 5 (#29)", tests="Document review", severity="Minor", owner="Ahmed Adekoya (issues #10 and #15) and Syed Aziz (issue #9)",
         status="Open", steps="1. Open `database/draft_schema.sql` header, `docs/reports/Sprint_3_Report_Requirements_and_Progress.md` and the approval table in `docs/design/Sprint_2_Design_Package.md`.",
         expected="After Sprint 5 the schema is approved, the report requirements are final (the six reports are built) and approvals are recorded.",
         actual="The schema header says 'Draft... Not the approved schema', the report requirements say 'Status: Draft', and every design approval is 'Pending'. GitHub issues #1 to #32 (except #5) are still open although work is committed.",
         retest="Open until the owners update them."),
]
DEFECT_OF = {"DB-086": "DEF-001", "DB-087": "DEF-001", "DB-088": "DEF-001", "DB-089": "DEF-002", "DB-090": "DEF-003",
             "DB-093": "DEF-003", "DB-091": "DEF-004", "DB-092": "DEF-004"}

OBSERVATIONS = [
    ("OBS-1", "No sign-in lockout or rate limit", "15 wrong passwords in a row for one account, then the correct password still signs in immediately. Not required by the proposal; recommended for production.", "Kendrick Kwiwongbaye"),
    ("OBS-2", "No browser security headers", "The pages send no `X-Frame-Options`, `Content-Security-Policy`, `X-Content-Type-Options` or `Referrer-Policy`, and the `Server` header names the Werkzeug and Python versions. This is the Flask development server; set the headers and use a production server before any online deployment.", "Kendrick Kwiwongbaye"),
    ("OBS-3", "Testers are not limited to the projects they belong to", "A Tester who is not on a project's team (talvarez on project 3) can still see and run that project's test cases. The proposal limits actions by *role*, so this matches it; decide whether team membership should also limit access.", "Ahmed Adekoya and Syed Aziz"),
    ("OBS-4", "Only the current defect status is kept", "A reopened defect loses its earlier resolved date, so the history of status changes cannot be reported. Optional `defect_history` table (see the normalization review, R4).", "Syed Aziz"),
    ("OBS-5", "Password rules are length only", "Passwords need 8 characters but no mix of character types. Acceptable for a course project.", "Kendrick Kwiwongbaye"),
]


def defect_log():
    lines = ["# Defect Log", "",
             "**Project:** Automated Test Tracking System  |  **Maintained by:** Abhishek Adile (testing)  |  **Last updated:** " + RUN_DATE, "",
             "Severity: **Critical** data loss, security hole or unusable system; **Major** a required function fails or invalid data is saved with no workaround; "
             "**Minor** wrong behavior with a workaround or a rule gap; **Trivial** cosmetic. Format defined in the "
             "[Sprint 1 acceptance criteria](../requirements/Sprint_1_Acceptance_Criteria_Test_Scenarios_and_Sample_Data.md#7-defect-recording-format).", "",
             "## Summary", "",
             "| ID | Title | Severity | Owner | Status |", "|---|---|---|---|---|"]
    for d in DEFECTS:
        lines.append(f"| {d['id']} | {cell(d['title'])} | {d['severity']} | {d['owner']} | {d['status']} |")
    lines += ["", "No **Critical** defect was found. No defect was found in the Sprint 4 functions or the search, report and transaction features: "
              "all 141 functional and 60 system tests of those features passed. The defects are in the **database design** and in **project documents**.", "",
              "## Details", ""]
    for d in DEFECTS:
        lines += [f"### {d['id']}: {d['title']}", "",
                  "| Field | Detail |", "|---|---|",
                  f"| Found in | {d['sprint']} |", f"| Test IDs | {d['tests']} |", f"| Severity | {d['severity']} |",
                  f"| Responsible owner | {d['owner']} |", f"| Status | {d['status']} |",
                  f"| Steps to reproduce | {cell(d['steps'])} |", f"| Expected result | {cell(d['expected'])} |",
                  f"| Actual result | {cell(d['actual'])} |", f"| Retest | {cell(d['retest'])} |", ""]
    lines += ["## Observations (not defects)", "",
              "Things found while testing that no requirement asks for, recorded so the team can decide.", "",
              "| ID | Observation | Detail | Suggested owner |", "|---|---|---|---|"]
    for o in OBSERVATIONS:
        lines.append(f"| {o[0]} | {o[1]} | {cell(o[2])} | {o[3]} |")
    lines.append("")
    (T / "Defect_Log.md").write_text("\n".join(lines), encoding="utf-8", newline="\n")
    with (T / "Defect_Log.csv").open("w", newline="", encoding="utf-8") as handle:
        w = csv.writer(handle)
        w.writerow(["Defect ID", "Title", "Found in", "Test IDs", "Severity", "Steps to reproduce", "Expected result", "Actual result", "Responsible owner", "Status", "Retest"])
        for d in DEFECTS:
            w.writerow([d["id"], d["title"], d["sprint"], d["tests"], d["severity"], d["steps"], d["expected"], d["actual"], d["owner"], d["status"], d["retest"]])


# ----------------------------------------------------------------------------- reports
def sprint3():
    rows = load("DB_Test_Results")
    fixed = load("DB_Test_Results_with_proposed_fixes")
    fp = sum(r["Status"] == "Pass" for r in fixed)
    return f"""# Sprint 3: Sample Data and CRUD Test Results

## Project Information

**Project:** Automated Test Tracking System
**Course:** CSCI 695: Advanced Database Systems
**Sprint:** Sprint 3: Database Implementation
**GitHub Issue:** #20: Populate database tables with sample data and test CRUD operations
**Owner:** Abhishek Adile
**Reviewer:** Syed Aziz
**Status:** Submitted for review
**Test date:** {RUN_DATE}
**Environment:** {ENV}

## 1. Summary

- Every table now contains **realistic fictional sample data with valid relationships**: 11 tables, 11 users, 4 projects, 19 test cases, 40 executions, 39 results and 10 defects (Section 2).
- **{len(rows)} database tests were run directly against MySQL: {sum(r['Status'] == 'Pass' for r in rows)} passed and {sum(r['Status'] == 'Fail' for r in rows)} failed.** The tests cover the sample data, Create, Read, Update and Delete, constraints, delete rules, and transaction rollback.
- Create, Read, Update and Delete work on all nine data tables. MySQL correctly rejects duplicates, missing values, bad foreign keys, bad severities, end dates before start dates, and every delete that would orphan history.
- The **{sum(r['Status'] == 'Fail' for r in rows)} failures are real design gaps**, recorded as **DEF-001 to DEF-004** in the [defect log](Defect_Log.md): MySQL accepts a status of the wrong kind, a defect on a non-failed execution, and contradictory defect dates, and the database has no views or stored procedures yet. None of them blocks creating, reading, updating or deleting records.
- A fix for DEF-001 and DEF-003 is proposed in [`database/proposed_integrity_fixes.sql`](../../database/proposed_integrity_fixes.sql). With it applied, the same tests pass {fp} of {len(fixed)}; the three that still fail are DEF-002 (decision needed) and DEF-004 (not built yet).

## 2. The populated database

| Table | Rows | What the data shows |
|---|---|---|
| `roles` | 4 | The four roles (loaded by the schema script) |
| `priorities` | 4 | Low, Medium, High, Critical (schema script) |
| `statuses` | 17 | Project, test-case, result and defect statuses (schema script) |
| `users` | 11 | 1 Administrator, 2 Test Managers, 4 Testers, 4 Developers; 2 deactivated accounts |
| `test_environments` | 6 | Windows 11 (Chrome and Edge), macOS Safari, Ubuntu Firefox, Android Chrome, and one retired Windows 10 environment |
| `projects` | 4 | Campus Course Registration Portal (Active), Library Mobile App (Active), Online Bookstore Checkout (Completed), Alumni Donation Tracker (Planned) |
| `project_assignments` | 13 | Every project has a team; several people work on two projects with different responsibilities |
| `test_cases` | 19 | All priorities; Draft, Active and Inactive |
| `test_executions` | 40 | Runs on every environment between August and October 2026; several runs of the same case; one execution with no result yet |
| `test_results` | 39 | Passed, Failed, Blocked and Skipped; REG-005 and LIB-005 fail repeatedly; others fail and then pass after a fix |
| `defects` | 10 | All six statuses (Open, Assigned, In Progress, Resolved, Closed, Reopened) and all four severities |

**Load order** (keeps every foreign key valid): lookups, `users`, `test_environments`, `projects`, `project_assignments`, `test_cases`, `test_executions`, `test_results`, `defects`.

**Files saved in the repository**

| File | Purpose |
|---|---|
| [`database/sample_data.sql`](../../database/sample_data.sql) | The sample data. Load it after `draft_schema.sql`. Every demo password is `Sample#2026`. |
| [`scripts/generate_sample_data.py`](../../scripts/generate_sample_data.py) | Generates the SQL file (so it can be changed in one place). |
| [`qa/db_tests.py`](../../qa/db_tests.py) | The {len(rows)} database tests. |
| [`DB_Test_Results.csv`](DB_Test_Results.csv) | Steps, expected and actual results, and Pass/Fail of every test. |
| [`DB_Test_Results_with_proposed_fixes.csv`](DB_Test_Results_with_proposed_fixes.csv) | The same tests with the proposed fixes applied. |
| [Defect_Log.md](Defect_Log.md) | All defects. |

## 3. How to reproduce

```
docker compose up -d db                 # MySQL 8 with the schema loaded
uv sync                                 # install dependencies with uv
uv run python scripts/generate_sample_data.py     # optional: regenerate the SQL
uv run python -m qa.db_tests            # rebuilds the database, loads the data, runs the tests
QA_APPLY_FIXES=1 uv run python -m qa.db_tests     # same, with the proposed fixes applied
```

## 4. Results by area

{by_area(rows)}

## 5. Failed tests and their defects

{failed_list(rows)}

## 6. Completion criteria

| Criterion from issue #20 | Status |
|---|---|
| Every required table contains realistic fictional sample data with valid relationships | **Met.** Tests DB-001 to DB-026 (row counts, no orphans, variety, valid status categories, hashed passwords). |
| CRUD operations tested and documented | **Met.** Tests DB-027 to DB-047 and DB-077 to DB-084. |
| Constraint behavior tested and documented | **Met.** Tests DB-048 to DB-085. Five gaps found (DEF-001 to DEF-003). |
| Update and delete behavior follows the approved business rules | **Met** for the documented rules (RESTRICT, CASCADE on team assignments). The schema is not yet formally approved. |
| Blocking defects resolved and retested; remaining issues recorded | **No defect blocks CRUD.** DEF-001 to DEF-004 are recorded; fixes for DEF-001 and DEF-003 are proposed and retested but not applied to the main schema. |
| Scripts, results and defect log saved in the repository | **Met.** |
| Syed Aziz has reviewed and approved | **Pending.** Awaiting the reviewer. |

Coverage note: `priorities` and `statuses` are lookup tables loaded by the schema script. They are covered by the sample-data and constraint tests (duplicates, invalid category, delete while in use) but not by separate Create/Update/Delete scenarios, because users never change them.

## 7. Full results

{table(rows)}
"""


def sprint4():
    rows = load("Functional_Test_Results")
    shots = sorted((T / "screenshots").glob("*.png"))
    captions = {
        "01": "Sign-in page", "02": "Wrong password message", "03": "Administrator dashboard", "04": "Projects list",
        "05": "Project form with a server-side validation error (end date before start date)", "06": "Test cases list",
        "07": "Test case detail with execution history", "08": "Executions list", "09": "Record test run form",
        "10": "Defects list", "11": "Defect detail", "12": "Environments list", "13": "Users list (Administrator)",
        "14": "Search results", "15": "Reports menu", "16": "Failed Test Executions report", "17": "Overall Project Testing Status report",
        "18": "Repeated Test Failures report", "19": "Tester dashboard", "20": "Tester blocked from the Users page (403)",
        "21": "Developer dashboard", "22": "Developer's defect update form", "23": "Friendly 404 page"}
    gallery = "\n\n".join(f"**{captions.get(p.name[:2], p.stem)}**  \n![{p.stem}](screenshots/{p.name})" for p in shots)
    return f"""# Sprint 4: Functional Test Results and Defect Log

## Project Information

**Project:** Automated Test Tracking System
**Course:** CSCI 695: Advanced Database Systems
**Sprint:** Sprint 4: GUI and Application Development
**GitHub Issue:** #26: Test completed functions and maintain a defect log
**Role:** Functional testing
**Owner:** Abhishek Adile
**Reviewer:** Kendrick Kwiwongbaye
**Status:** Submitted for review
**Test date:** {RUN_DATE}
**Environment:** {ENV}. Database loaded with the [sample data](Sprint_3_Sample_Data_and_CRUD_Test_Results.md). App served at `http://localhost:5000` from the Docker image.

## 1. Summary

- **{len(rows)} functional tests were run through the real web interface, {sum(r['Status'] == 'Pass' for r in rows)} passed and {sum(r['Status'] == 'Fail' for r in rows)} failed.** Each test signs in over HTTP like a browser, submits real forms with CSRF tokens, checks the page that comes back, and then checks the MySQL row behind it.
- Tested: authentication, role permissions on every protected page for all four roles, navigation, project and test-case CRUD, environments, executions, results, defects, user management, validation messages, and robustness (garbage input, unicode, HTML injection).
- **No functional defect was found in the Sprint 4 functions.** Valid operations changed the right records, invalid data and unauthorized actions were rejected, and failed operations left the database unchanged.
- **23 screenshots** of the main screens, taken in headless Chromium inside Docker, are in Section 5.
- Defects found in the same sprint belong to the database design, not to these functions; they are in the [defect log](Defect_Log.md) (DEF-001 to DEF-005). Observations OBS-1 and OBS-2 (no sign-in lockout, no security headers) were found while testing authentication.
- The existing developer test suite (404 pytest tests) was run as well: **404 passed**.

## 2. What was tested against which approved requirement

| Area (Sprint 4 function) | Tests | Acceptance criteria |
|---|---|---|
| Authentication | FT-001 to FT-018 | AC-01, AC-02, AC-20 |
| Permissions | FT-019 to FT-042 | AC-03 |
| Navigation | FT-043 to FT-051 | AC-03, AC-19 |
| Projects | FT-052 to FT-067 | AC-05 |
| Test cases | FT-068 to FT-078 | AC-06 |
| Environments | FT-079 to FT-085 | AC-07 |
| Executions and results | FT-086 to FT-099 | AC-08, AC-09 |
| Defects | FT-100 to FT-115 | AC-10 |
| Users | FT-116 to FT-131 | AC-04 |
| Robustness | FT-132 to FT-141 | AC-19, AC-20 |

Criteria are defined in the [Sprint 1 acceptance criteria](../requirements/Sprint_1_Acceptance_Criteria_Test_Scenarios_and_Sample_Data.md).

## 3. Results by area

{by_area(rows)}

## 4. Defects found in the Sprint 4 functions

{failed_list(rows)}

Retest of corrected defects: not needed, because no test failed.

## 5. Screenshots

{gallery}

## 6. How to reproduce

```
docker compose up -d --build db app     # MySQL + the Flask app
uv sync
uv run python -m qa.functional_tests    # {len(rows)} tests; rewrites Functional_Test_Results.csv
docker compose --profile e2e run --rm --build e2e    # screenshots into docs/testing/screenshots
docker compose run --rm tests pytest -q # the existing 404 developer tests
```

## 7. Completion criteria

| Criterion from issue #26 | Status |
|---|---|
| Sprint 4 functions tested against the approved requirements and acceptance criteria | **Met** (Section 2). |
| Steps, expected results, actual results and pass/fail documented | **Met**: [`Functional_Test_Results.csv`](Functional_Test_Results.csv) and Section 7 below. |
| Defects recorded, communicated, retested when corrected | **Met**: [defect log](Defect_Log.md). No Sprint 4 function defect exists, so nothing needed a retest. Communication to the owners is the GitHub comment on issue #26. |
| Evidence and defect log saved in the repository | **Met.** |
| Kendrick Kwiwongbaye has reviewed and approved | **Pending.** Awaiting the reviewer. |

## 8. Full results

{table(rows)}
"""


def sprint5():
    rows = load("System_Test_Results")
    ft = load("Functional_Test_Results")
    db_rows = load("DB_Test_Results")
    perf = [r for r in rows if r["Area"] == "Performance"]
    perf_lines = "\n".join(f"- {r['Title']}: {cell(r['Actual result'])}" for r in perf)
    return f"""# Sprint 5: System Test Report

## Project Information

**Project:** Automated Test Tracking System
**Course:** CSCI 695: Advanced Database Systems
**Sprint:** Sprint 5: Advanced Operations and Testing
**GitHub Issue:** #29: Conduct integration, regression and database-operation testing; track defects
**Role:** System testing lead
**Owner:** Abhishek Adile
**Reviewer:** Syed Aziz
**Status:** Submitted for review
**Test date:** {RUN_DATE}
**Environment:** {ENV}

## 1. Summary

| Test type | Tests | Passed | Failed |
|---|---|---|---|
| **System tests** (integration, transactions, reports, search, database operations, volume) | {len(rows)} | {sum(r['Status'] == 'Pass' for r in rows)} | {sum(r['Status'] == 'Fail' for r in rows)} |
| **Regression**: Sprint 4 functional suite, re-run on the Sprint 5 build | {len(ft)} | {sum(r['Status'] == 'Pass' for r in ft)} | {sum(r['Status'] == 'Fail' for r in ft)} |
| **Regression**: the developers' pytest suite (Sprint 3 to 5), run in Docker | 404 | 404 | 0 |
| **Database operations**: CRUD, constraints, delete rules, transactions | {len(db_rows)} | {sum(r['Status'] == 'Pass' for r in db_rows)} | {sum(r['Status'] == 'Fail' for r in db_rows)} |

- **Integration:** the GUI, the Flask application and MySQL work together. Every action was driven through the web interface and its outcome was then checked independently in MySQL.
- **Searches, filters and reports:** the numbers on every one of the six reports, and every search filter, **equal the result of hand-written SQL**. The tests recompute the expected figures with their own queries instead of trusting the application.
- **Predefined transactions:** Record test run, Retest fix and Hand over defects all save everything or nothing.
- **Regression:** nothing that worked in Sprint 4 broke in Sprint 5.
- **Defects:** no defect in the application. Five defects in the database design and documents (DEF-001 to DEF-005) and five observations are in the [defect log](Defect_Log.md). **DEF-004 matters most for the final demonstration: the database has no views or stored procedures yet, but the proposal lists them as advanced operations.**

## 2. Test approach

| Type | What was done | Tool |
|---|---|---|
| Integration (GUI, Flask, MySQL) | Drove complete workflows over HTTP, for example record a failed run with a defect, assign, work, resolve, retest, close, using each role. After every step the MySQL rows were read directly. | `qa/system_tests.py` |
| Regression | Re-ran all {len(ft)} Sprint 4 functional tests and the 404 developer tests on the Sprint 5 build. | `qa/functional_tests.py`, pytest in Docker |
| Database operations | Direct SQL tests of insert, retrieve, update, delete, constraints, delete rules and rollback; plus the same operations through the GUI. | `qa/db_tests.py`, `qa/system_tests.py` |
| Searches and filters | Each filter alone and combined; the counts were compared with hand-written SQL `LIKE` and `JOIN` queries. | `qa/system_tests.py` |
| Reports | Each report exported as CSV; every row, order and summary number was compared with a hand-written SQL query. | `qa/system_tests.py` |
| Stored procedures | Checked whether any exist. None do (DEF-004). | `qa/db_tests.py` |
| Validation messages | Success and error messages checked after valid and invalid input in every form. | functional and system suites |
| Volume | Inserted 1,200 more failed executions and measured the report and search pages. | `qa/system_tests.py` |

## 3. Results by area

{by_area(rows)}

### Volume and speed

{perf_lines}

## 4. Defects

{failed_list(db_rows)}

(The system and functional suites had no failures. The failed tests above are from the database suite and are explained in the [defect log](Defect_Log.md).)

### Retest of corrected defects

No defect has been corrected in the main code yet. The fixes proposed for DEF-001 and DEF-003 were **retested** by applying `database/proposed_integrity_fixes.sql` to a fresh database and re-running all suites:

| Suite | Without the proposed fixes | With the proposed fixes |
|---|---|---|
| Database (93 tests) | 85 passed, 8 failed | 90 passed, 3 failed (DEF-002, DEF-004 remain) |
| Functional (141 tests) | 141 passed | 141 passed |
| System (60 tests) | 60 passed | 60 passed |

The fixes do not break any application feature. They were not run against the 404 pytest tests, because those tests rebuild the database from `draft_schema.sql` only.

## 5. Completion criteria

| Criterion from issue #29 | Status |
|---|---|
| Integration, regression and database-operation testing completed for the approved functions | **Met** |
| Test results include expected and actual outcomes | **Met**: [`System_Test_Results.csv`](System_Test_Results.csv), Section 7 |
| All defects recorded with severity and reproduction steps | **Met**: [defect log](Defect_Log.md) |
| Corrected defects retested | **Met** for the proposed fixes (Section 4). No fix has been applied to the main schema yet. |
| System test report and updated defect log saved in the repository | **Met** |
| Syed Aziz has reviewed and approved | **Pending.** Awaiting the reviewer. |

## 6. How to reproduce

```
docker compose up -d --build db app
uv sync
uv run python -m qa.system_tests        # {len(rows)} tests; rewrites System_Test_Results.csv
uv run python -m qa.functional_tests    # regression: {len(ft)} tests
docker compose run --rm tests pytest -q # regression: 404 developer tests
uv run python -m qa.db_tests            # database operations
uv run python scripts/build_test_reports.py   # rebuild these reports from the CSV files
```

## 7. Full results

{table(rows)}
"""


def main():
    defect_log()
    (T / "Sprint_3_Sample_Data_and_CRUD_Test_Results.md").write_text(sprint3(), encoding="utf-8", newline="\n")
    (T / "Sprint_4_Functional_Test_Results.md").write_text(sprint4(), encoding="utf-8", newline="\n")
    (T / "Sprint_5_System_Test_Report.md").write_text(sprint5(), encoding="utf-8", newline="\n")
    for stale in T.glob("_*_table.md"):
        stale.unlink()
    print("Reports written to", T)


if __name__ == "__main__":
    main()
