# Sprint 4 Backend: Authentication, Routes, Validation, and CRUD

## Project Information

**Project:** Automated Test Tracking System  
**Course:** CSCI 695: Advanced Database Systems  
**Sprint:** Sprint 4  
**GitHub Issue:** #21: Develop authentication, routes, validation and CRUD application logic  
**Owner:** Kendrick Kwiwongbaye  
**Reviewer:** Syed Aziz  
**Status:** Submitted for review  
**Related database support:** [Sprint 4 Database and Automation Workflow Implementation](Sprint_4_Database_Automation_Workflow_Implementation.md) — GitHub issue #23
**Builds on:** [Sprint 2 Flask Architecture and Database-Connection Plan](../design/Sprint_2_Flask_Architecture_and_Connection_Plan.md) and [Sprint 3 Backend Foundation: Setup and Test Results](Sprint_3_Backend_Setup_and_Test_Results.md)

## 1. Summary

- Users now sign in with their username or email and password. Every page except the sign-in page requires a signed-in user.
- The approved permissions matrix is enforced on every route. Each role sees only the buttons and menu links it may use, and a blocked action shows a "permission" page (403).
- Flask routes were built for every function planned for Sprint 4: user accounts, test environments, projects and team members, test cases, test executions and results, defects, and the dashboard.
- Every form is checked on the server. Errors appear next to the field, and database errors are turned into clear messages instead of error pages.
- Create, view, update, and delete (CRUD) logic works for all main records, connected to MySQL through Flask-SQLAlchemy.
- **262 automated tests passed on MySQL 8.0.46** (35 from Sprint 3 and 227 new). A separate check with sample data, run against the development database with form protection turned on, passed 20 of 20 steps.
- No new Python packages were needed, and the database schema did not change.

## 2. What Was Added or Changed

| Path | Purpose |
|---|---|
| `app/routes/auth.py` | Sign in and sign out. |
| `app/routes/dashboard.py` | Dashboard with totals, results by status, recent executions, and a Developer's assigned defects. Replaces the Sprint 3 placeholder home page. |
| `app/routes/users.py` | User accounts: list, search, create, edit, deactivate, and reactivate (Administrator only). |
| `app/routes/environments.py` | Test environments: list for everyone; add, edit, and delete for the Administrator. |
| `app/routes/projects.py` | Projects and project team members. |
| `app/routes/test_cases.py` | Test cases and their execution history. |
| `app/routes/executions.py` | Test executions, results, and creating a defect from a failed result. |
| `app/routes/defects.py` | Defects: edit, assign, update resolution, and delete. |
| `app/forms/` | One file of forms per area, with all field rules. |
| `app/utils/permissions.py` | The permissions matrix and the `@permission_required` check. |
| `app/utils/saving.py` | Saves changes and turns MySQL errors into clear messages. |
| `app/utils/lookups.py` | Drop-down lists and filter helpers. |
| `app/utils/templating.py` | Date formats and badge colors used by the pages. |
| `app/utils/errors.py` | Error pages for 400, 403, 404, and 500 (replaces the Sprint 3 plain-text responses). |
| `app/utils/cli.py` | Adds `flask seed-sample-data` for trying the pages with sample records. |
| `app/models/user.py` | Adds `can()` and `has_role()`. A deactivated account is signed out on its next page. |
| `app/templates/`, `app/static/css/style.css` | Simple Bootstrap 5 pages for every route (Section 3.3). |
| `tests/` | 227 new tests in 9 new files, a shared `tests/helpers.py`, and one updated Sprint 3 test (the home page now sends signed-out visitors to sign in). |

### 2.1 Decisions for the reviewer to confirm

| Decision | Reason | How to change it |
|---|---|---|
| A new `delete_records` permission (Administrator only) controls deleting executions and defects. | The matrix does not list deleting these records. Deleting them removes history, so only the Administrator can do it. | Edit `PERMISSIONS` in `app/utils/permissions.py`. |
| A Developer can set an assigned defect to In Progress or Resolved. Closing and reopening are left to the Administrator. | The matrix gives "update defect resolution" to the Administrator and the assigned Developer only. Closing is a verification step, so it is not left to the person who made the fix. | Edit `DEVELOPER_STATUSES` in `app/routes/defects.py`. |
| Once a result is recorded, the execution and its result cannot be changed. "Run again" records a new execution. | The Sprint 2 plan (Section 8.5) and FR-08 say each run is kept and earlier results are never overwritten. An Administrator can delete an execution entered by mistake if it has no defects. | Change `refuse_if_result_recorded()` in `app/routes/executions.py`. |
| Records with history are protected rather than deleted. | A test case with executions is marked Inactive. A project with test cases, or an environment used by executions, cannot be deleted. Users are deactivated, never deleted. | Section 7. |

## 3. Authentication and Access Control

### 3.1 Signing in

- Users sign in with a username or email and a password. Any failure shows the same message, "Invalid username/email or password," so the page does not reveal which accounts exist.
- Passwords are stored only as Werkzeug hashes. There is no public registration page; the Administrator creates accounts.
- Deactivated accounts cannot sign in, and an account deactivated while in use is signed out on its next page.
- After signing in, the user returns to the page they first asked for, but only if it is a page on this site. Links that point to another website are ignored.
- Signing out is a form button (POST), so another website cannot sign a user out with a link.
- All forms carry a hidden security token (CSRF protection). A form posted without it is refused with a 400 page.

### 3.2 Permissions

The matrix is kept in one place, `app/utils/permissions.py`. Routes, the menu, and the buttons on each page all read from it.

| Permission | Administrator | Test Manager | Tester | Developer |
|---|---|---|---|---|
| Manage users and roles (`manage_users`) | Yes | No | No | No |
| View test environments (`view_environments`) | Yes | Yes | Yes | Yes |
| Manage test environments (`manage_environments`) | Yes | No | No | No |
| Create projects and assignments (`manage_projects`) | Yes | Yes | No | No |
| Create and maintain test cases (`manage_test_cases`) | Yes | No | Yes | No |
| Record executions and results (`record_executions`) | Yes | No | Yes | No |
| Create defects (`create_defects`) | Yes | No | Yes | No |
| Assign defects (`assign_defects`) | Yes | Yes | No | No |
| Update defect resolution (`update_defect_resolution`) | Yes | No | No | Assigned defects only |
| Delete executions and defects (`delete_records`, new) | Yes | No | No | No |
| Search records, view reports (Sprint 5) | Yes | Yes | Yes | Yes |
| Generate reports (Sprint 5) | Yes | Yes | No | No |

Every role can open the list and detail pages for projects, test cases, executions, defects, and environments ("view" and "monitor" in the matrix). Rules that depend on a specific record, such as a Developer updating only defects assigned to them, are checked inside the route.

### 3.3 Pages

Each route has a simple Bootstrap 5 page so the routes can be used and tested now. The GUI templates from issue #18 can replace these files without changing the routes, as long as they use the same page variables. Bootstrap is loaded from the jsDelivr CDN with integrity hashes, which were checked against the downloaded files.

## 4. Routes

All routes require a signed-in user except `/login`.

| Area | Address | Methods | What it does | Who can use it |
|---|---|---|---|---|
| Sign in | `/login` | GET, POST | Sign-in form | Everyone |
| Sign out | `/logout` | POST | Signs out | Signed-in users |
| Dashboard | `/`, `/dashboard` | GET | Totals, results by status, recent executions, a Developer's open defects | All roles |
| Users | `/users/` | GET | List with search, role, and active filters | Administrator |
| | `/users/new`, `/users/<id>/edit` | GET, POST | Create or edit an account | Administrator |
| | `/users/<id>` | GET | Account details and projects | Administrator |
| | `/users/<id>/deactivate`, `/users/<id>/activate` | POST | Deactivate or reactivate | Administrator |
| Environments | `/environments/` | GET | List | All roles |
| | `/environments/new`, `/environments/<id>/edit` | GET, POST | Add or edit | Administrator |
| | `/environments/<id>/delete` | POST | Delete if never used | Administrator |
| Projects | `/projects/`, `/projects/<id>` | GET | List with search and status filter; project details and test cases | All roles |
| | `/projects/new`, `/projects/<id>/edit` | GET, POST | Create or edit | Administrator, Test Manager |
| | `/projects/<id>/delete` | POST | Delete if it has no test cases | Administrator, Test Manager |
| | `/projects/<id>/members` | GET, POST | List and add team members | Administrator, Test Manager |
| | `/projects/<id>/members/<user_id>/remove` | POST | Remove a team member | Administrator, Test Manager |
| Test cases | `/test-cases/`, `/test-cases/<id>` | GET | List with search, project, status, and priority filters; details and execution history | All roles |
| | `/test-cases/new`, `/test-cases/<id>/edit` | GET, POST | Create or edit | Administrator, Tester |
| | `/test-cases/<id>/delete` | POST | Delete, or mark Inactive if it has history | Administrator, Tester |
| Executions | `/executions/`, `/executions/<id>` | GET | List with project, environment, result, and date filters; details, result, and defects | All roles |
| | `/executions/new` | GET, POST | Record an execution | Administrator, Tester |
| | `/executions/<id>/edit`, `/executions/<id>/result` | GET, POST | Correct the details or record the result, until a result is recorded | Administrator, Tester |
| | `/executions/<id>/delete` | POST | Delete if it has no defects | Administrator |
| | `/executions/<id>/defects/new` | GET, POST | Create a defect from a Failed result | Administrator, Tester |
| Defects | `/defects/`, `/defects/<id>` | GET | List with search, project, severity, priority, status, and assignee filters; details and history | All roles |
| | `/defects/<id>/edit` | GET, POST | Edit title, description, severity, priority | Administrator, Tester |
| | `/defects/<id>/assign` | GET, POST | Assign or reassign to an active Developer | Administrator, Test Manager |
| | `/defects/<id>/resolution` | GET, POST | Update status, corrective action, and notes | Administrator; Developer for defects assigned to them |
| | `/defects/<id>/delete` | POST | Delete | Administrator |

The search and report routes (`/search`, `/reports`) are part of Sprint 5 (issue #27).

## 5. Validation and Error Handling

### 5.1 Validation layers

| Layer | Examples |
|---|---|
| Browser | Required fields, email and date inputs, and lists that offer only valid choices. Quick feedback only; the server repeats every check. |
| Server forms (Flask-WTF) | Required fields, maximum lengths, email format, username and test case ID characters, matching passwords, end date not before start date, execution date not in the future, and choices limited to valid values (for example, the four result statuses and the four severities). |
| Business rules (routes) | Unique usernames, emails, project names, environment names, and test case IDs within a project; defects only from Failed results; defects assigned only to active Developers; a corrective action before Resolved or Closed; only active test cases and environments for new executions; an Administrator cannot remove their own role or deactivate themselves. |
| Database (MySQL) | Keys, `UNIQUE`, `NOT NULL`, and `CHECK` rules. If MySQL rejects a change, it is rolled back and a clear message is shown. |

### 5.2 Messages and error pages

| Situation | What the user sees |
|---|---|
| Successful save | Green message, then the record's page |
| Invalid form value | The form again, with the message under the field |
| Database rule broken (duplicate, missing record, record in use, `CHECK` rule) | Red message, for example "A record with the same value already exists. Nothing was saved." |
| Missing or expired security token | 400 page asking the user to refresh and try again |
| Role not allowed | 403 page: "You do not have permission to do that" |
| Record or page not found | 404 page |
| Unexpected error | 500 page; nothing is saved and details go to the server log only |

## 6. CRUD Logic

| Record | Create | Read | Update | Delete |
|---|---|---|---|---|
| User | Administrator, with a required password | List, search, details | Name, email, role, optional new password | Not deleted; deactivated and reactivated instead |
| Test environment | Administrator | All roles | Administrator, including Active on or off | Only if no execution uses it |
| Project | Administrator, Test Manager | All roles | Name, dates, status, description | Only if it has no test cases; its team list is removed with it |
| Project team member | Active users not already on the project | Project details and team page | Not needed | Remove from project |
| Test case | Administrator, Tester | All roles, with execution history | All fields | Deleted if never run; otherwise marked Inactive |
| Test execution | Administrator, Tester; only active test cases and environments | All roles | Until a result is recorded | Administrator, only if no defects are linked |
| Test result | One per execution | Execution page | Not changed once recorded (FR-08) | Deleted with its execution |
| Defect | From a Failed result; starts as Open | All roles | Details (Administrator, Tester); assignment (Administrator, Test Manager); resolution (Administrator, assigned Developer) | Administrator |

Defect dates follow the status: assigning sets the assigned date (and changes Open or Reopened to Assigned), Resolved sets the resolved date, Closed sets the closed date, and reopening clears both.

## 7. Setup Instructions

Sections 3 and 4 of the [Sprint 3 setup document](Sprint_3_Backend_Setup_and_Test_Results.md) still apply. No new packages or database changes are needed. After pulling the latest code:

1. **Activate the virtual environment** (Windows: `.venv\Scripts\activate`; macOS and Linux: `source .venv/bin/activate`).

2. **Run the automated tests.**

   ```text
   python -m pytest
   ```

   Expected result: `262 passed`.

3. **Create the first Administrator** (skip if already done).

   ```text
   flask --app run create-admin
   ```

4. **Optional: add sample data** to try the pages. Use this only on a development database.

   ```text
   flask --app run seed-sample-data
   ```

   The command asks for one password for the four sample accounts (`sample.admin`, `sample.manager`, `sample.tester`, `sample.developer`). It adds two environments, a sample project with three test cases, a Passed and a Failed execution, and a defect assigned to the sample Developer. It refuses to run twice.

5. **Start the application.**

   ```text
   flask --app run run
   ```

   Open `http://127.0.0.1:5000`. The browser is sent to the sign-in page. After signing in, the dashboard appears and the menu shows only the pages the role can use.

### 7.1 Common problems

| Message | Cause | Fix |
|---|---|---|
| "Invalid username/email or password." | Wrong details, or no account yet | Check the details, or create the Administrator in step 3. |
| "This account has been deactivated." | The account was deactivated | An Administrator can reactivate it from the Users page. |
| 400 page after a long pause | The form's security token expired | Refresh the page and submit again. |
| "The sample data has already been added." | `seed-sample-data` was run before | Nothing to do; the sample accounts already exist. |

## 8. Test Environment

| Item | Version |
|---|---|
| Platform | GitHub Codespaces (Linux) |
| Python | 3.14.2 |
| MySQL | 8.0.46 (official `mysql:8.0` Docker image) |
| Flask / Flask-SQLAlchemy / SQLAlchemy | 3.1.3 / 3.1.1 / 2.1.6 |
| Flask-Login / Flask-WTF / WTForms | 0.6.3 / 1.3.0 / 3.3.1 |
| pytest | 9.2.0 |
| Test date | November 24, 2026 |

The same draft schema, `att_app` permissions, and private `.env` settings from Sprint 3 were used.

## 9. Test Results

### 9.1 Automated tests

**Result: 262 passed, 0 failed, 0 warnings, in 69.37 seconds.**

The tests sign in through the real sign-in page and use the pages the same way a browser does. Records are created in the separate test database, which is rebuilt on every run.

| Test group | File | Tests | What the tests show | Result |
|---|---|---|---|---|
| Sign in and sign out | `test_auth.py` | 17 | Sign in by username or email; one message for wrong details or unknown accounts; empty form rejected; deactivated accounts refused; sign-out only by POST; return to the requested page; links to other websites ignored; **all 38 protected routes send signed-out visitors to sign in**; forms without the security token refused. | Passed |
| Permissions | `test_permissions.py` | 128 | Every role tried on 26 pages (104 checks): allowed roles get the page and others get the 403 page. 16 delete or deactivate actions refused for roles without permission. Dashboard shows only allowed links. The matrix matches the approved design. | Passed |
| Users | `test_users.py` | 17 | Create an account (hashed password, email saved in lowercase) and sign in with it; 7 kinds of invalid input rejected; duplicate username and email refused; password kept when left blank; an Administrator cannot remove their own role or deactivate themselves; deactivation signs the user out on the next page; reactivation; search and role filter; 404 for a missing user. | Passed |
| Environments | `test_environments.py` | 7 | Create, edit, mark inactive, and delete; duplicate name and missing operating system rejected; an environment used by executions cannot be deleted; Testers can view but not change. | Passed |
| Projects | `test_projects.py` | 11 | Test Manager creates a project; end before start, bad date, empty name, and invalid status rejected; duplicate name refused; edit; add and remove team members (no duplicates); a project with test cases cannot be deleted; deleting an empty project removes its team list; search and status filter. | Passed |
| Test cases | `test_test_cases.py` | 13 | Tester creates a test case; 5 kinds of invalid input rejected; test case ID unique within a project but reusable in another; edit; delete when never run; marked Inactive instead when it has history; inactive test cases not offered for new executions; filters. | Passed |
| Executions and results | `test_executions.py` | 15 | Record an execution and its result; a recorded result cannot be replaced and the execution cannot be edited afterward, while an execution without a result can be corrected; future, badly formatted, and invalid values rejected; a result needs an actual result; a defect is created from a Failed result (status Open, reporter saved) but not from a Passed one; invalid severity rejected; delete without defects; blocked with defects; filters by result, "not recorded", date range, environment, and project. | Passed |
| Defects | `test_defects.py` | 13 | Assign to a Developer (status Assigned, date saved); only active Developers can be chosen; the assigned Developer moves the defect to In Progress and Resolved (date saved); Resolved needs a corrective action; other Developers get the 403 page; Developers cannot close or reopen; In Progress needs an assignee; Administrator closes (dates saved) and reopens (dates cleared); a closed defect cannot be reassigned; edit; filters; Developer's dashboard list; delete. | Passed |
| Dashboard and error pages | `test_pages.py` | 5 | Dashboard totals match the database; dashboard sections shown; 404 pages for unknown addresses and missing records; text typed by users is shown as text, never run as code. | Passed |
| Commands | `test_commands.py` | 2 | `create-admin` (Sprint 3) and `seed-sample-data`, which adds one account per role and the sample records, and refuses to run twice. | Passed |
| Sprint 3 tests | `test_connection.py`, `test_constraints.py`, `test_lookup_values.py`, `test_models_match_schema.py`, `test_read_write.py` | 34 | Unchanged, except that the home page test now expects signed-out visitors to be sent to the sign-in page. | Passed |
| **Total** | | **262** | | **262 passed** |

### 9.2 Sample data check

After `flask --app run seed-sample-data`, a short script signed in as each sample account against the development database, with form protection turned on, as in normal use. It did not use the test database.

```text
PASS sample.admin signs in
PASS sample.admin opens 7 pages: [200, 200, 200, 200, 200, 200, 200]
PASS sample.manager signs in
PASS sample.manager opens 6 pages: [200, 200, 200, 200, 200, 200]
PASS sample.tester signs in
PASS sample.tester opens 6 pages: [200, 200, 200, 200, 200, 200]
PASS sample.developer signs in
PASS sample.developer opens 6 pages: [200, 200, 200, 200, 200, 200]
PASS sample.tester is refused the Users page (403)
PASS form without security token is refused (400)
PASS tester records an execution
PASS tester records a Failed result
PASS tester creates a defect from the failed execution
PASS manager assigns the defect to the developer
PASS developer marks it Resolved
PASS developer cannot close it (choice refused)
PASS administrator closes it
PASS defect page shows Closed with resolved and closed dates
PASS tester cannot delete the execution (403)
PASS sign out

20 of 20 checks passed
```

### 9.3 Application start check

`flask --app run run` started without errors. `/login` returned 200, `/static/css/style.css` returned 200, `/dashboard` sent a signed-out visitor to sign in (302), and an unknown address returned the 404 page.

## 10. Requirements Coverage

| Requirement | How it is met | Tests |
|---|---|---|
| FR-01 User Authentication | Sign in by username or email; secure session; every protected page requires sign-in | `test_auth.py` |
| FR-02 Role-Based Access Control | Permissions matrix on every route, menu, and button | `test_permissions.py` |
| FR-03 User Account Management | Create, view, edit, assign roles, deactivate, reactivate (Administrator only) | `test_users.py` |
| FR-04 Test Environment Management | Operating system, browser, version, configuration, active flag | `test_environments.py` |
| FR-05 Project and Assignment Management | Projects and team members | `test_projects.py` |
| FR-06 Test Case Management | Create, view, update, remove (or mark Inactive when it has history) | `test_test_cases.py` |
| FR-07 Execution Recording | Date, tester, environment, configuration notes, actual result, and status | `test_executions.py` |
| FR-08 Execution History | Each run is a new execution; recorded results are not overwritten | `test_executions.py`, `test_test_cases.py` |
| FR-09 Result Classification | Only Passed, Failed, Blocked, or Skipped | `test_executions.py`, `test_lookup_values.py` |
| FR-10 Defect Traceability | Defects created from the Failed execution, with severity, priority, assignee, status, and dates | `test_executions.py`, `test_defects.py` |
| FR-11 Defect Resolution Updates | Assigned Developer updates status, corrective action, and notes | `test_defects.py` |
| FR-14 Input Validation | Server-side checks on every form, with clear messages | All page tests |
| FR-12 Search and Filtering | List filters added now; the full search page is Sprint 5 (#27) | List filter tests |
| FR-13 Reporting | Sprint 5 (#27) | Not yet |

## 11. Findings

1. **Format errors on required dates.** WTForms' `DataRequired` rule replaces a "Not a valid date value" message with "This field is required." Date fields use `InputRequired` instead, so a badly typed date gets the clearer message.
2. **Shared page pieces and page values.** Jinja macros imported from another file do not see values added by a context processor. The badge colors are registered as Jinja globals so every page and macro can use them.
3. **Deactivating a signed-in user.** By default, Flask-Login keeps a deactivated user signed in until the session ends. The user loader now refuses inactive accounts, so deactivation takes effect on the next page.
4. **WTForms 3.4 change.** WTForms 3.3.1 warns that drop-down choices given as pairs will stop working in WTForms 3.4. The severity list now uses plain values. The other lists, which the routes fill in, still use pairs, so keep WTForms at the pinned 3.3.1 until they are reviewed for 3.4.
5. **MySQL error types.** As found in Sprint 3, `CHECK` failures arrive as `OperationalError` and key failures as `IntegrityError`. `app/utils/saving.py` handles both, and the tests confirm the user sees a message instead of an error page.

## 12. Dependencies

- **Approved schema (issues #9 and #16, Syed Aziz):** the routes use the models from Sprint 3, which follow the draft schema. When the approved schema is added, run the tests; any differences appear in `tests/test_models_match_schema.py`.
- **GUI templates (issue #18, Zulaykha Malik):** the pages in `app/templates/` can be replaced with the approved designs. The route tests check page content such as messages and links, so they will show if a replaced template leaves something out.
- **Sample data (issue #20, Abhishek Adile):** `flask seed-sample-data` is for trying the pages. The team's sample data script can replace it; passwords must be created with `User.set_password()`.
- **Search and reports (issue #27, Sprint 5):** will use the `search_records`, `view_reports`, and `generate_reports` permissions that are already in the matrix.
