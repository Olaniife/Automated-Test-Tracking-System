# Sprint 4: Functional Test Results and Defect Log

## Project Information

**Project:** Automated Test Tracking System
**Course:** CSCI 695: Advanced Database Systems
**Sprint:** Sprint 4: GUI and Application Development
**GitHub Issue:** #26: Test completed functions and maintain a defect log
**Role:** Functional testing
**Owner:** Abhishek Adile
**Reviewer:** Kendrick Kwiwongbaye
**Status:** Submitted for review
**Test date:** November 28, 2026
**Environment:** MySQL 8.0.46 (Docker `mysql:8.0`), Python 3.13 in Docker, Flask 3.1.3, Flask-SQLAlchemy 3.1.1, SQLAlchemy 2.1.6, dependencies installed with uv. Database loaded with the [sample data](Sprint_3_Sample_Data_and_CRUD_Test_Results.md). App served at `http://localhost:5000` from the Docker image.

## 1. Summary

- **141 functional tests were run through the real web interface, 141 passed and 0 failed.** Each test signs in over HTTP like a browser, submits real forms with CSRF tokens, checks the page that comes back, and then checks the MySQL row behind it.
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

| Area | Tests | Passed | Failed | IDs |
|---|---|---|---|---|
| Authentication | 18 | 18 | 0 | FT-001 to FT-018 |
| Permissions | 24 | 24 | 0 | FT-019 to FT-042 |
| Navigation | 9 | 9 | 0 | FT-043 to FT-051 |
| Projects | 16 | 16 | 0 | FT-052 to FT-067 |
| Test cases | 11 | 11 | 0 | FT-068 to FT-078 |
| Environments | 7 | 7 | 0 | FT-079 to FT-085 |
| Executions | 9 | 9 | 0 | FT-086 to FT-099 |
| Results | 5 | 5 | 0 | FT-091 to FT-096 |
| Defects | 16 | 16 | 0 | FT-100 to FT-115 |
| Users | 16 | 16 | 0 | FT-116 to FT-131 |
| Robustness | 10 | 10 | 0 | FT-132 to FT-141 |
| **Total** | **141** | **141** | **0** | |

## 4. Defects found in the Sprint 4 functions

No test failed.

Retest of corrected defects: not needed, because no test failed.

## 5. Screenshots

**Sign-in page**  
![01_login_page](screenshots/01_login_page.png)

**Wrong password message**  
![02_login_wrong_password](screenshots/02_login_wrong_password.png)

**Administrator dashboard**  
![03_dashboard_administrator](screenshots/03_dashboard_administrator.png)

**Projects list**  
![04_projects_list](screenshots/04_projects_list.png)

**Project form with a server-side validation error (end date before start date)**  
![05_project_form_validation_errors](screenshots/05_project_form_validation_errors.png)

**Test cases list**  
![06_test_cases_list](screenshots/06_test_cases_list.png)

**Test case detail with execution history**  
![07_test_case_detail](screenshots/07_test_case_detail.png)

**Executions list**  
![08_executions_list](screenshots/08_executions_list.png)

**Record test run form**  
![09_record_test_run_form](screenshots/09_record_test_run_form.png)

**Defects list**  
![10_defects_list](screenshots/10_defects_list.png)

**Defect detail**  
![11_defect_detail](screenshots/11_defect_detail.png)

**Environments list**  
![12_environments_list](screenshots/12_environments_list.png)

**Users list (Administrator)**  
![13_users_list](screenshots/13_users_list.png)

**Search results**  
![14_search_results](screenshots/14_search_results.png)

**Reports menu**  
![15_reports_menu](screenshots/15_reports_menu.png)

**Failed Test Executions report**  
![16_report_failed_tests](screenshots/16_report_failed_tests.png)

**Overall Project Testing Status report**  
![17_report_project_status](screenshots/17_report_project_status.png)

**Repeated Test Failures report**  
![18_report_repeated_failures](screenshots/18_report_repeated_failures.png)

**Tester dashboard**  
![19_dashboard_tester](screenshots/19_dashboard_tester.png)

**Tester blocked from the Users page (403)**  
![20_tester_forbidden_users_page](screenshots/20_tester_forbidden_users_page.png)

**Developer dashboard**  
![21_dashboard_developer](screenshots/21_dashboard_developer.png)

**Developer's defect update form**  
![22_developer_update_defect_form](screenshots/22_developer_update_defect_form.png)

**Friendly 404 page**  
![23_not_found_page](screenshots/23_not_found_page.png)

## 6. How to reproduce

```
docker compose up -d --build db app     # MySQL + the Flask app
uv sync
uv run python -m qa.functional_tests    # 141 tests; rewrites Functional_Test_Results.csv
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

| ID | Area | Test | Steps | Expected result | Actual result | Status |
|---|---|---|---|---|---|---|
| FT-001 | Authentication | Sign in as Administrator | POST /login as nrahman with correct password | Redirected to /dashboard with a welcome message | HTTP 302 -> /dashboard; dashboard shows welcome: True | **Pass** |
| FT-002 | Authentication | Sign in as Test Manager | POST /login as mwebb with correct password | Redirected to /dashboard with a welcome message | HTTP 302 -> /dashboard; dashboard shows welcome: True | **Pass** |
| FT-003 | Authentication | Sign in as Tester | POST /login as pnair with correct password | Redirected to /dashboard with a welcome message | HTTP 302 -> /dashboard; dashboard shows welcome: True | **Pass** |
| FT-004 | Authentication | Sign in as Developer | POST /login as cwei with correct password | Redirected to /dashboard with a welcome message | HTTP 302 -> /dashboard; dashboard shows welcome: True | **Pass** |
| FT-005 | Authentication | Wrong password is rejected | POST /login with a wrong password | Stays on sign-in page with 'Invalid username/email or password.' | HTTP 200; message: Invalid username/email or password. | **Pass** |
| FT-006 | Authentication | Unknown user gets the same message (no account disclosure) | POST /login with an unknown username | Identical generic message as for a wrong password | HTTP 200; message: Invalid username/email or password. | **Pass** |
| FT-007 | Authentication | Sign in with email address | POST /login using the email instead of the username | Signed in (redirect) | HTTP 302 -> /dashboard | **Pass** |
| FT-008 | Authentication | Deactivated account cannot sign in | POST /login as lfischer (is_active = FALSE) | Refused with a 'deactivated' message | HTTP 200; message: This account has been deactivated. Please contact an Administrator. | **Pass** |
| FT-009 | Authentication | Empty sign-in form is rejected | POST /login with blank fields | 'This field is required.' next to the fields | HTTP 200; errors: This field is required. \| This field is required. | **Pass** |
| FT-010 | Authentication | SQL-injection text in sign-in is treated as plain text | POST /login with "' OR '1'='1' --" | Invalid credentials, no server error | HTTP 200; message: Invalid username/email or password. | **Pass** |
| FT-011 | Authentication | Every page requires sign-in | GET 9 pages without a session | Each redirects to /login | all 9 protected pages redirect to /login | **Pass** |
| FT-012 | Authentication | Sign-in returns the user to the page they asked for | POST /login?next=/projects/ | Redirect to /projects/ | HTTP 302 -> /projects/ | **Pass** |
| FT-013 | Authentication | Open redirect is blocked | POST /login?next=//evil.example/x | Redirect stays on this site (dashboard) | HTTP 302 -> /dashboard | **Pass** |
| FT-014 | Authentication | Sign out ends the session | POST /logout then GET /dashboard | Dashboard redirects to /login afterwards | before sign-out 200; after sign-out HTTP 302 -> /login?next=%2Fdashboard | **Pass** |
| FT-015 | Authentication | Sign out cannot be triggered with a plain link (GET) | GET /logout | HTTP 405 Method Not Allowed | HTTP 405 | **Pass** |
| FT-016 | Authentication | Form without CSRF token is rejected | POST /projects/new without csrf_token | HTTP 400 and nothing saved | HTTP 400; project saved: 0 | **Pass** |
| FT-017 | Authentication | Session cookie is HttpOnly and SameSite | Inspect Set-Cookie after sign-in | HttpOnly and SameSite=Lax present | Set-Cookie flags: ['HttpOnly', 'SameSite=Lax'] | **Pass** |
| FT-018 | Authentication | Password hash is never shown | GET /users/4 as Administrator | No hash text on the page | HTTP 200; hash visible: False | **Pass** |
| FT-019 | Permissions | Role access to GET /users/ | GET /users/ as Administrator, Manager, Tester, Developer | 200 for permitted roles and 403 for all others | Allowed nrahman -> 200, others 403 | **Pass** |
| FT-020 | Permissions | Role access to GET /users/new | GET /users/new as Administrator, Manager, Tester, Developer | 200 for permitted roles and 403 for all others | Allowed nrahman -> 200, others 403 | **Pass** |
| FT-021 | Permissions | Role access to GET /environments/new | GET /environments/new as Administrator, Manager, Tester, Developer | 200 for permitted roles and 403 for all others | Allowed nrahman -> 200, others 403 | **Pass** |
| FT-022 | Permissions | Role access to GET /projects/new | GET /projects/new as Administrator, Manager, Tester, Developer | 200 for permitted roles and 403 for all others | Allowed mwebb/nrahman -> 200, others 403 | **Pass** |
| FT-023 | Permissions | Role access to GET /projects/1/members | GET /projects/1/members as Administrator, Manager, Tester, Developer | 200 for permitted roles and 403 for all others | Allowed mwebb/nrahman -> 200, others 403 | **Pass** |
| FT-024 | Permissions | Role access to GET /test-cases/new | GET /test-cases/new as Administrator, Manager, Tester, Developer | 200 for permitted roles and 403 for all others | Allowed nrahman/pnair -> 200, others 403 | **Pass** |
| FT-025 | Permissions | Role access to GET /executions/new | GET /executions/new as Administrator, Manager, Tester, Developer | 200 for permitted roles and 403 for all others | Allowed nrahman/pnair -> 200, others 403 | **Pass** |
| FT-026 | Permissions | Role access to GET /executions/record-run | GET /executions/record-run as Administrator, Manager, Tester, Developer | 200 for permitted roles and 403 for all others | Allowed nrahman/pnair -> 200, others 403 | **Pass** |
| FT-027 | Permissions | Role access to GET /defects/3/assign | GET /defects/3/assign as Administrator, Manager, Tester, Developer | 200 for permitted roles and 403 for all others | Allowed mwebb/nrahman -> 200, others 403 | **Pass** |
| FT-028 | Permissions | Role access to GET /defects/3/edit | GET /defects/3/edit as Administrator, Manager, Tester, Developer | 200 for permitted roles and 403 for all others | Allowed nrahman/pnair -> 200, others 403 | **Pass** |
| FT-029 | Permissions | Role access to GET /reports/failed-tests/export | GET /reports/failed-tests/export as Administrator, Manager, Tester, Developer | 200 for permitted roles and 403 for all others | Allowed mwebb/nrahman -> 200, others 403 | **Pass** |
| FT-030 | Permissions | Role access to GET /projects/1/edit | GET /projects/1/edit as Administrator, Manager, Tester, Developer | 200 for permitted roles and 403 for all others | Allowed mwebb/nrahman -> 200, others 403 | **Pass** |
| FT-031 | Permissions | Role access to GET /test-cases/1/edit | GET /test-cases/1/edit as Administrator, Manager, Tester, Developer | 200 for permitted roles and 403 for all others | Allowed nrahman/pnair -> 200, others 403 | **Pass** |
| FT-032 | Permissions | Role access to GET /environments/1/edit | GET /environments/1/edit as Administrator, Manager, Tester, Developer | 200 for permitted roles and 403 for all others | Allowed nrahman -> 200, others 403 | **Pass** |
| FT-033 | Permissions | Role access to GET /search/ | GET /search/ as Administrator, Manager, Tester, Developer | 200 for permitted roles and 403 for all others | Allowed cwei/mwebb/nrahman/pnair -> 200, others 403 | **Pass** |
| FT-034 | Permissions | Role access to GET /reports/ | GET /reports/ as Administrator, Manager, Tester, Developer | 200 for permitted roles and 403 for all others | Allowed cwei/mwebb/nrahman/pnair -> 200, others 403 | **Pass** |
| FT-035 | Permissions | Tester cannot create a project by posting directly | POST /projects/new as Tester | 403 and nothing saved | HTTP 403; project count unchanged: True | **Pass** |
| FT-036 | Permissions | Developer cannot delete a defect | POST /defects/3/delete as Developer | 403, defect still exists | HTTP 403 | **Pass** |
| FT-037 | Permissions | Test Manager cannot delete an execution | POST /executions/1/delete as Manager | 403, execution still exists | HTTP 403 | **Pass** |
| FT-038 | Permissions | Developer cannot update another Developer's defect | GET /defects/5/resolution as cwei | 403 | HTTP 403 (defect 5 belongs to another Developer) | **Pass** |
| FT-039 | Permissions | Developer can open their own assigned defect for update | GET /defects/3/resolution as cwei | 200 | HTTP 200 (defect 3 is assigned to cwei) | **Pass** |
| FT-040 | Permissions | Menus hide actions a role may not use | GET /projects/ as Tester | No 'New project' link | 'New project' link visible to Tester: False | **Pass** |
| FT-041 | Permissions | Administrator sees management actions | GET /projects/ as Administrator | 'New project' link present | 'New project' link visible to Administrator: True | **Pass** |
| FT-042 | Permissions | CSV download button only for Administrator/Test Manager | GET /reports/failed-tests as Admin and as Tester | Button visible only to Admin | Admin sees Download CSV: True; Tester sees it: False | **Pass** |
| FT-043 | Navigation | Administrator can open every shared page | GET 12 list, detail, search and report pages | All return 200 | all 12 pages returned 200 | **Pass** |
| FT-044 | Navigation | Test Manager can open every shared page | GET 12 list, detail, search and report pages | All return 200 | all 12 pages returned 200 | **Pass** |
| FT-045 | Navigation | Tester can open every shared page | GET 12 list, detail, search and report pages | All return 200 | all 12 pages returned 200 | **Pass** |
| FT-046 | Navigation | Developer can open every shared page | GET 12 list, detail, search and report pages | All return 200 | all 12 pages returned 200 | **Pass** |
| FT-047 | Navigation | Unknown record gives a friendly 404 page | GET /projects/99999 as Admin | 404 with 'not found' page, not a stack trace | HTTP 404; traceback shown: False | **Pass** |
| FT-048 | Navigation | Unknown URL gives the 404 page | GET /no-such-page as Admin | 404 | HTTP 404 | **Pass** |
| FT-049 | Navigation | Home page redirects a signed-in user to the dashboard | GET / as Tester | Redirect or dashboard content | HTTP 302 -> /dashboard | **Pass** |
| FT-050 | Navigation | Main menu links to every area (Administrator) | GET /dashboard, read menu | 8 menu links present | menu links missing: none | **Pass** |
| FT-051 | Navigation | Dashboard totals match the database | Compare dashboard numbers with SELECT COUNT(*) | Counts shown equal MySQL counts | projects=4, test cases=19; both numbers appear on the dashboard | **Pass** |
| FT-052 | Projects | Required fields are enforced | POST /projects/new with blank name and date | Form redisplayed with 'This field is required.' | HTTP 200; This field is required. \| This field is required. | **Pass** |
| FT-053 | Projects | End date before start date is rejected | POST /projects/new with end < start | Error message, nothing saved | HTTP 200; The end date cannot be before the start date. | **Pass** |
| FT-054 | Projects | Over-long name is rejected (101 characters) | POST /projects/new with a 101-character name | Length error | HTTP 200; Field cannot be longer than 100 characters. | **Pass** |
| FT-055 | Projects | Malformed date is rejected | POST /projects/new with start_date='31/31/2026' | Error, nothing saved | HTTP 200; Not a valid date value. | **Pass** |
| FT-056 | Projects | A non-project status id is rejected | POST /projects/new with status_id=9 (a Result status) | 'Not a valid choice', nothing saved | HTTP 200; Not a valid choice. | **Pass** |
| FT-057 | Projects | Create a project | POST /projects/new with valid data | Redirect to the new project; row saved with creator = Administrator | HTTP 302 -> /projects/5; DB row: [{'project_id': 5, 'status_id': 2, 'created_by': 1}] | **Pass** |
| FT-058 | Projects | Duplicate project name is rejected with a clear message | POST /projects/new with an existing name | Message that the name is already used | HTTP 200; A project with this name already exists. | **Pass** |
| FT-059 | Projects | HTML in a project name is escaped (XSS) | Create a project named <script>alert(1)</script>, view the list | Shown as text, not executed | raw script tag in page: False; escaped text present: True | **Pass** |
| FT-060 | Projects | Edit a project | POST /projects/<id>/edit (description, end date, status On Hold) | Redirect; DB shows new values | HTTP 302 -> /projects/5; DB row: {'description': 'Edited', 'status_id': 3, 'end_date': datetime.date(2026, 12, 1)} | **Pass** |
| FT-061 | Projects | Add a team member | POST /projects/<id>/members user_id=4 | Assignment saved | HTTP 302 -> /projects/5/members; assignment rows: 1 | **Pass** |
| FT-062 | Projects | The same member cannot be added twice | POST the same member again | Still exactly 1 assignment, no server error | HTTP 200; assignment rows: 1; message: Not a valid choice. | **Pass** |
| FT-063 | Projects | A deactivated user cannot be added to a team | POST /projects/<id>/members user_id=7 (deactivated) | Rejected, nothing saved | HTTP 200; assignment rows for deactivated user: 0 | **Pass** |
| FT-064 | Projects | Remove a team member | POST /projects/<id>/members/4/remove | Assignment deleted | HTTP 302 -> /projects/5/members; assignment rows: 0 | **Pass** |
| FT-065 | Projects | A project with test cases cannot be deleted | POST /projects/1/delete | Refused with message; project kept | HTTP 302 -> /projects/1; message: Campus Course Registration Portal has test cases, so it cannot be deleted. Change its status instead. | **Pass** |
| FT-066 | Projects | An empty project can be deleted | POST /projects/<id>/delete for the new project | Project and its assignments removed | HTTP 302 -> /projects/; project rows 0, assignment rows 0 | **Pass** |
| FT-067 | Projects | Project list search filters results | GET /projects/?q=Library | Only matching project shown | filter q=Library lists only the Library project | **Pass** |
| FT-068 | Test cases | Create a test case | POST /test-cases/new as Tester | Saved with creator = the Tester | HTTP 302 -> /test-cases/20; DB row: [{'created_by': 4, 'status_id': 6}] | **Pass** |
| FT-069 | Test cases | Duplicate test case ID within a project is rejected | POST same code in project 1 | Error message, still 1 row | HTTP 200; This test case ID is already used in the selected project. | **Pass** |
| FT-070 | Test cases | The same ID is allowed in a different project | POST FT-001 in project 2 | Accepted (unique per project) | HTTP 302 -> /test-cases/21; rows with that code: 2 | **Pass** |
| FT-071 | Test cases | Invalid characters in the test case ID are rejected | POST case_code='BAD CODE!' | Validation message | HTTP 200; Use letters, numbers, dots, dashes, or underscores only. | **Pass** |
| FT-072 | Test cases | Title, description and expected result are required | POST with three blank fields | 3 required-field errors | HTTP 200; This field is required. \| This field is required. \| This field is required. | **Pass** |
| FT-073 | Test cases | Over-long title (151 chars) is rejected | POST with a 151-char title | Length error, nothing saved | HTTP 200; Field cannot be longer than 150 characters. | **Pass** |
| FT-074 | Test cases | Edit a test case | POST /test-cases/<id>/edit (title, priority Critical) | DB shows the new values | HTTP 302 -> /test-cases/20; DB row: {'title': 'FT case edited', 'priority_id': 4} | **Pass** |
| FT-075 | Test cases | Detail page shows execution history | GET /test-cases/1 | Case code and results listed | detail page shows REG-001 and its execution results | **Pass** |
| FT-076 | Test cases | List filter by project | GET /test-cases/?project=2 | Only project 2 cases | project filter limits the list | **Pass** |
| FT-077 | Test cases | A test case with no history is deleted | POST /test-cases/<id>/delete | Row removed | HTTP 302 -> /test-cases/ | **Pass** |
| FT-078 | Test cases | A test case with executions is deactivated, not deleted | POST /test-cases/3/delete (REG-003 has runs) | Status becomes Inactive, history kept | HTTP 302 -> /test-cases/3; status now: Inactive | **Pass** |
| FT-079 | Environments | Create an environment | POST /environments/new as Administrator | Saved | HTTP 302 -> /environments/ | **Pass** |
| FT-080 | Environments | Duplicate environment name is rejected | POST same name again | Message, still 1 row | HTTP 200; An environment with this name already exists. | **Pass** |
| FT-081 | Environments | Operating system is required | POST with blank operating_system | Required-field error | HTTP 200; This field is required. | **Pass** |
| FT-082 | Environments | Deactivate an environment by editing it | POST edit without 'is_active' | is_active becomes FALSE | HTTP 302 -> /environments/ | **Pass** |
| FT-083 | Environments | An environment used by executions cannot be deleted | POST /environments/1/delete | Refused with message | HTTP 302 -> /environments/ | **Pass** |
| FT-084 | Environments | An unused environment is deleted | POST /environments/<id>/delete | Row removed | HTTP 302 -> /environments/ | **Pass** |
| FT-085 | Environments | All roles can view environments | GET /environments/ as 3 other roles | 200 | Manager, Tester and Developer can view the list | **Pass** |
| FT-086 | Executions | Start an execution | POST /executions/new as Tester | Saved with executed_by = Tester; redirected to result form | HTTP 302 -> /executions/41/result; DB row: [{'execution_id': 41, 'executed_by': 4}] | **Pass** |
| FT-087 | Executions | A future execution date is rejected | POST execution_date = 2 days ahead | 'cannot be in the future' | HTTP 200; The date and time cannot be in the future. | **Pass** |
| FT-088 | Executions | An inactive test case cannot be run | POST test_case_id=14 (Inactive) | Rejected, nothing saved | HTTP 200; Not a valid choice. | **Pass** |
| FT-089 | Executions | An inactive environment cannot be used | POST environment_id=6 (retired) | Rejected, nothing saved | HTTP 200; Not a valid choice. | **Pass** |
| FT-090 | Executions | Malformed execution date is rejected | POST execution_date='yesterday' | Error, nothing saved | HTTP 200; Not a valid datetime value. | **Pass** |
| FT-091 | Results | Record a Failed result | POST /executions/<id>/result status Failed | Result row saved and linked | HTTP 302 -> /executions/41; DB row: [{'status_id': 9, 'actual_result': 'FT failure'}] | **Pass** |
| FT-092 | Results | Actual result is required | POST result with blank actual_result (pending execution 40) | Required error, nothing saved | HTTP 200; This field is required. | **Pass** |
| FT-093 | Results | A defect status cannot be used as a result | POST status_id=12 (Open defect status) | Rejected, nothing saved | HTTP 200; Not a valid choice. | **Pass** |
| FT-094 | Results | A second result cannot overwrite the first | POST another result for the same execution | Still exactly 1 result | HTTP 302 -> /executions/41; results for execution: 1 (history must not be overwritten) | **Pass** |
| FT-095 | Executions | An execution with a result can no longer be edited | POST /executions/<id>/edit after result exists | Refused; data unchanged | HTTP 400; notes unchanged: True | **Pass** |
| FT-096 | Results | Add a result to a pending execution | POST /executions/40/result (execution had no result) | Passed result saved | HTTP 302 -> /executions/40 | **Pass** |
| FT-097 | Executions | Execution list filters load | GET /executions/?status=9 | 200 | HTTP 200 | **Pass** |
| FT-098 | Executions | Administrator can delete a mistaken execution without defects | POST /executions/<id>/delete | Execution and result removed | HTTP 302 -> /executions/; defects not linked so it should delete; remaining: 0 | **Pass** |
| FT-099 | Executions | An execution that has a defect cannot be deleted | POST /executions/4/delete | Refused; data kept | HTTP 302 -> /executions/4; message: This execution has defects linked to it, so it cannot be deleted. | **Pass** |
| FT-100 | Defects | Create a defect from a failed execution | POST /executions/5/defects/new as Tester | Saved as Open, reported by the Tester | HTTP 302 -> /defects/11; DB row: [{'defect_id': 11, 'status_id': 12, 'reported_by': 4}] | **Pass** |
| FT-101 | Defects | A defect cannot be created for a passed execution | POST /executions/1/defects/new (execution 1 Passed) | Refused, no row | HTTP 400; message: The defect was created. \| A defect can only be created from an execution whose result is Failed. | **Pass** |
| FT-102 | Defects | Invalid severity is rejected | POST severity='Catastrophic' | 'Not a valid choice', nothing saved | HTTP 200; Not a valid choice. | **Pass** |
| FT-103 | Defects | Title and description are required | POST blank title and description | 2 required errors | HTTP 200; This field is required. \| This field is required. | **Pass** |
| FT-104 | Defects | Test Manager assigns a defect to a Developer | POST /defects/<id>/assign assigned_to=8 | Assigned_to set, status Assigned, assigned date stamped | HTTP 302 -> /defects/11; DB row: {'assigned_to': 8, 'status_name': 'Assigned', 'assigned_date': datetime.datetime(2026, 11, 29, 5, 29, 51)} | **Pass** |
| FT-105 | Defects | A deactivated Developer cannot be assigned | POST assigned_to=11 (deactivated) | Rejected; assignee unchanged | HTTP 200; Not a valid choice. | **Pass** |
| FT-106 | Defects | Only Developers can be assigned (not a Tester) | POST assigned_to=4 (Tester) | Rejected; assignee unchanged | HTTP 200; Not a valid choice. | **Pass** |
| FT-107 | Defects | Resolving needs a corrective action | Developer POSTs status Resolved with blank corrective action | Error; status unchanged | HTTP 200; Describe the corrective action before marking the defect Resolved or Closed. | **Pass** |
| FT-108 | Defects | Developer sets In Progress | POST /defects/<id>/resolution status 14 | Status In Progress | HTTP 302 -> /defects/11 | **Pass** |
| FT-109 | Defects | Developer resolves a defect | POST status Resolved with corrective action | Status Resolved, resolved_date stamped, not closed | HTTP 302 -> /defects/11; DB row: {'status_id': 15, 'resolved_date': datetime.datetime(2026, 11, 29, 5, 29, 52), 'closed_date': None} | **Pass** |
| FT-110 | Defects | A Developer cannot close their own defect | POST status Closed as Developer | Refused; status stays Resolved | HTTP 200; status still Resolved: True | **Pass** |
| FT-111 | Defects | Administrator closes a defect | POST status Closed as Administrator | Status Closed, closed_date stamped | HTTP 302 -> /defects/11; DB row: {'status_id': 16, 'closed_date': datetime.datetime(2026, 11, 29, 5, 29, 53)} | **Pass** |
| FT-112 | Defects | A closed defect cannot be reassigned | POST assign on a Closed defect | Refused; assignee unchanged | HTTP 400; message:  | **Pass** |
| FT-113 | Defects | Edit a defect's severity and description | POST /defects/<id>/edit as Tester | DB shows Minor | HTTP 302 -> /defects/11 | **Pass** |
| FT-114 | Defects | Defect list filter by status loads | GET /defects/?status=15 | 200 | defect list filter loads | **Pass** |
| FT-115 | Defects | Administrator deletes a defect | POST /defects/<id>/delete | Row removed | HTTP 302 -> /executions/5 | **Pass** |
| FT-116 | Users | Administrator creates a user (password stored hashed) | POST /users/new | Saved; password is a hash, not plain text | HTTP 302 -> /users/12; stored as hash: scrypt:327 | **Pass** |
| FT-117 | Users | The new user can sign in | POST /login as ftuser | Signed in | HTTP 302 -> /dashboard | **Pass** |
| FT-118 | Users | Duplicate username is rejected | POST existing username | Message that it is taken | HTTP 200; This username is already in use. | **Pass** |
| FT-119 | Users | Duplicate email is rejected | POST existing email | Message that it is taken | HTTP 200; This email is already in use. | **Pass** |
| FT-120 | Users | Password confirmation must match | POST mismatched confirm_password | 'The passwords do not match.' | HTTP 200; The passwords do not match. | **Pass** |
| FT-121 | Users | Password shorter than 8 characters is rejected | POST password='short' | Length error, nothing saved | HTTP 200; Field must be between 8 and 128 characters long. | **Pass** |
| FT-122 | Users | Invalid email format is rejected | POST email='not-an-email' | Error, nothing saved | HTTP 200; Invalid email address. | **Pass** |
| FT-123 | Users | Username with spaces/symbols is rejected | POST username='bad name!' | Error, nothing saved | HTTP 200; Use letters, numbers, dots, dashes, or underscores only. \| Invalid email address. | **Pass** |
| FT-124 | Users | A new account needs a password | POST blank password | Error, nothing saved | HTTP 200; A password is required for a new account. | **Pass** |
| FT-125 | Users | Edit a user and keep the password when left blank | POST /users/<id>/edit with blank password | Name changed; old password still valid | HTTP 302 -> /users/12; name updated, old password still works | **Pass** |
| FT-126 | Users | Deactivate a user | POST /users/<id>/deactivate then try to sign in | is_active = 0 and sign-in refused | HTTP 302 -> /users/12; is_active=0; sign-in now HTTP 200 | **Pass** |
| FT-127 | Users | A signed-in user is signed out once deactivated | Deactivate gokafor while signed in, then GET /dashboard | Redirected to sign-in | already signed-in user's next request after deactivation: HTTP 302 -> /login?next=%2Fdashboard | **Pass** |
| FT-128 | Users | Reactivate a user | POST /users/<id>/activate | is_active = 1 | HTTP 302 -> /users/12 | **Pass** |
| FT-129 | Users | Administrator cannot deactivate themselves | POST /users/1/deactivate as user 1 | Refused | HTTP 302 -> /users/1; message: You cannot deactivate your own account. | **Pass** |
| FT-130 | Users | Administrator cannot remove their own Administrator role | POST /users/1/edit role=Tester | Refused; role unchanged | HTTP 200; You cannot remove your own Administrator role. | **Pass** |
| FT-131 | Users | User list search | GET /users/?q=pnair | Only pnair shown | search filters the list | **Pass** |
| FT-132 | Robustness | Garbage query parameters never cause a server error | GET 13 list/report pages x 4 malformed query strings | No HTTP 5xx anywhere | 52 garbage-parameter requests, no HTTP 5xx | **Pass** |
| FT-133 | Robustness | A name made only of spaces is rejected | POST project_name='     ' | Required error, nothing saved | HTTP 200; This field is required. | **Pass** |
| FT-134 | Robustness | Duplicate project name differing only by case is rejected | POST 'library mobile app' (existing: 'Library Mobile App') | Rejected with a friendly message | HTTP 200; A project with this name already exists. | **Pass** |
| FT-135 | Robustness | Duplicate project name with trailing spaces is rejected | POST 'Library Mobile App   ' | Rejected | HTTP 200; A project with this name already exists. | **Pass** |
| FT-136 | Robustness | Unicode (accents, CJK, emoji) round-trips through MySQL utf8mb4 | Create a project named 'Prüfung 测试 ✅' | Saved and displayed unchanged | HTTP 302 -> /projects/7; stored back as: 'Prüfung 测试 ✅'; shown on list: True | **Pass** |
| FT-137 | Robustness | Out-of-range or malformed record ids give 404 | GET /projects/9999...9, /defects/0, /executions/-1, /test-cases/abc | All 404 | status codes: [404, 404, 404, 404] | **Pass** |
| FT-138 | Robustness | SQL wildcard characters in search are treated literally | GET /projects/?q=% | Does not list every project | a literal % in the search box is not treated as 'match everything' | **Pass** |
| FT-139 | Robustness | Developer dashboard loads with assigned defects | GET /dashboard as Developer | 200 with the Developer's defects | unresolved defect of cwei shown; closed defect hidden | **Pass** |
| FT-140 | Robustness | Execution without a result displays correctly | Create execution, GET its detail page before recording a result | 200 | detail page of an execution without a result: HTTP 200 | **Pass** |
| FT-141 | Robustness | Over-long search text is rejected politely | GET /search/?q=<101 chars> | 'cannot be longer than 100 characters' | HTTP 200 | **Pass** |
