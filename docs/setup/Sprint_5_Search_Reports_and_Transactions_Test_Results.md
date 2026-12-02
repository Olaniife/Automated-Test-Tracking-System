# Sprint 5 Backend: Search, Filters, Reports, and Predefined Transactions

## Project Information

**Project:** Automated Test Tracking System  
**Course:** CSCI 695: Advanced Database Systems  
**Sprint:** Sprint 5  
**GitHub Issue:** #27: Develop searches, filters, report routes and predefined transactions  
**Owner:** Kendrick Kwiwongbaye  
**Reviewer:** Syed Aziz  
**Status:** Submitted for review  
**Related database operations:** [Sprint 5 Advanced Database Operations](Sprint_5_Advanced_Database_Operations.md) - GitHub issue #28
**Builds on:** [Sprint 4 Backend: Authentication, Routes, Validation, and CRUD](Sprint_4_Backend_Application_Logic_and_Test_Results.md) and [Sprint 3 Report Requirements and Implementation Progress](../reports/Sprint_3_Report_Requirements_and_Progress.md)

## 1. Summary

- A new **Search** page finds projects, test cases, test executions, and defects. Users can type words, choose filters (project, test case, status, environment, assigned user, severity, and a date range), or both. Results are grouped by record type and link to each record.
- The six reports in the report requirements now have their own pages: **Failed Test Executions, Unresolved Defects, Repeated Test Failures, Test Execution History, Test Results by Environment, and Overall Project Testing Status.** Each report has its own filters, summary figures, and a results table. Administrators and Test Managers can also download each report as a CSV file.
- Three **predefined transactions** save several related records together, so either every change is saved or none is: **Record test run** (execution, result, and an optional defect), **Retest fix** (a new run of a Resolved defect's test case that closes or reopens the defect), and **Hand over defects** (moves a Developer's unresolved defects to another Developer and can deactivate the account in the same step).
- Everything reads from and writes to MySQL through Flask-SQLAlchemy. Every filter and form is checked on the server, with a clear message next to the field.
- **404 automated tests passed on MySQL 8.0.46** (262 from Sprint 4 and 142 new). A separate check on the development database, with form protection turned on, passed 46 of 46 steps. In that check, every report and search count was compared with a hand-written SQL query run directly on MySQL.
- No new Python packages were needed, and the database schema did not change.

## 2. What Was Added or Changed

| Path | Purpose |
|---|---|
| `app/services/search.py` | New. Builds the search queries and decides which filters apply to which record types. |
| `app/services/reports.py` | New. The six reports: their columns, filters, summary figures, and queries. |
| `app/services/transactions.py` | New. The three predefined transactions and the business rules they check. The defect status rules from Sprint 4 (`apply_status`) moved here so every page uses the same rules. |
| `app/routes/search.py` | New. The Search page. |
| `app/routes/reports.py` | New. The report menu, the report pages, and the CSV downloads. |
| `app/routes/executions.py` | Adds the Record test run page. |
| `app/routes/defects.py` | Adds the Retest fix page. Uses `apply_status` from the services folder. |
| `app/routes/users.py` | Adds the Hand over defects page and a list of a Developer's unresolved defects on the user page. |
| `app/routes/__init__.py` | Registers the Search and Reports pages. |
| `app/forms/search_forms.py`, `report_forms.py`, `transaction_forms.py` | New. The search form, the report filter form, and the forms for the three transactions. |
| `app/utils/lookups.py` | Adds the test case drop-down list and helpers for optional filters ("All projects", "Anyone"). |
| `app/templates/search/`, `app/templates/reports/` | New. Search page, report menu, and report page. |
| `app/templates/executions/record_run.html` | New. Record test run page. The defect fields appear only when "Create a defect for this failure" is ticked. |
| Other templates | Search and Reports added to the menu. "Record test run" added to the dashboard, executions list, test case page, and execution page ("Run again"). "Retest fix" added to Resolved defects. A Developer's user page lists unresolved defects with a "Hand over to another Developer" button. |
| `tests/` | 3 new test files (78 tests), a known report data set in `tests/helpers.py`, and 64 new page checks in `tests/test_permissions.py`. |

### 2.1 Decisions for the reviewer to confirm

| Decision | Reason | How to change it |
|---|---|---|
| The six reports follow the report requirements document. The columns, filters, and summary figures were chosen from the system requirements and the GUI requirements. | The report requirements document is still marked Draft and lists report names only. | Edit `REPORTS` in `app/services/reports.py`. |
| Every role can view reports. Only the Administrator and Test Manager can download them as CSV. | The permissions matrix gives `view_reports` to all roles and `generate_reports` to the Administrator and Test Manager (Sprint 1 backend plan). | Edit `PERMISSIONS` in `app/utils/permissions.py`. |
| A Tester (or Administrator) who retests a Resolved defect closes it when the test passes and reopens it when the test fails. | In Sprint 4, only the Administrator could close or reopen a defect. A retest is the verification step, and it is done by a person other than the Developer who made the fix. | Change `retest_defect()` in `app/services/transactions.py`, or the `record_executions` permission. |
| "Update test results" is done by recording a new run, not by changing a saved result. | FR-08 says earlier results are never overwritten. Record test run and Retest fix add a new execution and result, so the history is kept. | Sprint 4 decision, `refuse_if_result_recorded()` in `app/routes/executions.py`. |
| Hand over defects is for the Administrator only, and it moves only unresolved defects (Open, Assigned, In Progress, Reopened). Moved defects become Assigned with a new assigned date. | It changes another person's work and can deactivate an account, which are Administrator actions. Resolved defects stay with the Developer who fixed them. | Change `hand_over_defects()` in `app/services/transactions.py`. |
| On the Search page, each filter applies only to the records it describes (Section 3.2). For example, a "Result: Failed" status shows executions only. | Every record shown then matches every chosen filter. | Edit `FILTER_APPLIES_TO` in `app/services/search.py`. |
| Reports use queries with joins, `GROUP BY`, `HAVING`, and `CASE` written with SQLAlchemy, not database views or stored procedures. | The approved schema does not include views or procedures yet. If the database team adds them, the report functions can call them, and `tests/test_reports.py` will show whether the numbers stay the same. | Replace a report's query in `app/services/reports.py`. |
| A report shows up to 1,000 rows, and a search shows the first 50 records of each type with the full count. | Keeps the pages fast. A report that reaches the limit says so. | `ROW_LIMIT` in `app/services/reports.py`, `RESULT_LIMIT` in `app/services/search.py`. |

## 3. Search and Filters

### 3.1 What the Search page searches

Words are matched anywhere in the fields below, ignoring upper and lower case. Characters such as `%` and `_` are searched as plain text.

| Record type | Words are looked for in | Date range uses |
|---|---|---|
| Projects | Name, description | Start date |
| Test cases | Test case ID, title, description, expected result | Date created |
| Test executions | Test case ID and title, configuration notes, actual result, notes | Execution date |
| Defects | Title, description, corrective action, resolution notes | Date reported |

### 3.2 Which filter applies to which records

| Filter | Projects | Test cases | Executions | Defects |
|---|---|---|---|---|
| Project | Yes | Yes | Yes | Yes |
| Test case | | Yes | Yes | Yes (defects from its runs) |
| Status | Project statuses | Test case statuses | Result statuses | Defect statuses |
| Environment | | | Yes | Yes (environment of the failed run) |
| Assigned user | Team member | | Executed by | Assigned to |
| Severity | | | | Yes |
| From and To dates | Yes | Yes | Yes | Yes |

"Show" limits the results to one record type. A record type that a chosen filter does not apply to is left out. The status list labels each status with its record type, for example "Result: Failed" or "Defect: Open".

### 3.3 Messages

| Input | Message |
|---|---|
| Nothing entered | "Enter a word or choose at least one filter." |
| End date before start date | "The end date cannot be before the start date." |
| Badly typed date | "Not a valid date value." |
| More than 100 characters | "Field cannot be longer than 100 characters." |
| A value not in a list | "Not a valid choice." |
| Filters that no record type can match (for example, a result status and a severity) | "No record type matches all of the chosen filters. Remove a filter and try again." |

## 4. Reports

### 4.1 The six reports

| Report | What it shows | Filters | Summary figures |
|---|---|---|---|
| Failed Test Executions | Every execution whose result is Failed, newest first, with the number of defects raised from it | Project, test case, environment, dates | Failed executions, test cases affected, failures without a defect |
| Unresolved Defects | Defects that are not Resolved or Closed, most severe first, then highest priority, then oldest, with days open | Project, environment, severity, assigned Developer, dates reported | Unresolved defects, Critical, not assigned, oldest (days open) |
| Repeated Test Failures | Test cases that failed at least the chosen number of times (2 by default), with failures, runs, failure rate, last failure, and latest result | Project, environment, dates, minimum failures (2 to 100) | Test cases failing repeatedly, total failures, still failing (latest run Failed) |
| Test Execution History | Every execution and its result, newest first | Project, test case, environment, result, tester, dates | Executions, and a count for each result and for "Not recorded" |
| Test Results by Environment | Runs and results for each environment, with the pass rate | Project, test case, dates | Environments, runs, overall pass rate |
| Overall Project Testing Status | One line per project: team size, test cases, active test cases, active test cases never run, runs, passed, failed, pass rate, unresolved defects, Critical unresolved defects, last run | Project, project status | Projects, runs, unresolved defects, Critical unresolved |

### 4.2 How the numbers are worked out

- **Pass rate** is Passed divided by the number of runs that have a result, shown with one decimal place. An execution without a result yet is counted as "Not recorded" and is left out of the pass rate. When no run has a result, the pass rate is blank ("n/a" on the page).
- **Failure rate** is failures divided by the number of runs that have a result.
- **Unresolved** means any defect status except Resolved and Closed.
- **Dates:** the To date includes the whole day. Report filters on executions use the execution date, and the Unresolved Defects report uses the date reported.

### 4.3 CSV download

- The **Download CSV** button appears only for the Administrator and Test Manager. It downloads the report with the same filters shown on the page.
- The file is named after the report and the day, for example `failed-tests-2026-11-24.csv`. The first line has the column names.
- A text value that starts with `=`, `+`, `-`, or `@` gets a leading apostrophe, so spreadsheet programs show it as text instead of running it as a formula.

### 4.4 Messages

Invalid filters show the message next to the field and the alert "Please correct the filters above." The report is not run, and a download with invalid filters is refused (400).

| Input | Message |
|---|---|
| End date before start date | "The end date cannot be before the start date." |
| Minimum failures outside 2 to 100 | "Enter a number from 2 to 100." |
| A list value that is not a number | "Invalid Choice: could not coerce." |
| Badly typed date | "Not a valid date value." |
| Unknown report address | 404 page |

## 5. Predefined Transactions

| Transaction | Page | Who | Saved together | Rules checked before saving |
|---|---|---|---|---|
| Record test run | Executions, "Record test run" | Administrator, Tester | A test execution, its result, and (for a Failed result) a new defect with status Open | Active test case and environment; date not in the future; result is Passed, Failed, Blocked, or Skipped; a defect only for a Failed result, with title, description, severity, and priority |
| Retest fix | A Resolved defect, "Retest fix" | Administrator, Tester | A new execution of the defect's test case, its result, and the defect status. Passed closes the defect (closed date set). Failed reopens it (resolved date cleared). A note is added, for example "Retest passed on 2026-11-24 14:30 in Sample: macOS 14, Safari (by Taylor Kim)." | The defect is Resolved; its test case is active; the result is Passed or Failed |
| Hand over defects | A Developer's user page, "Hand over to another Developer" | Administrator | Every unresolved defect of that Developer moves to another Developer (status Assigned, new assigned date). If "Also deactivate this account" is ticked, the account is deactivated in the same step. | The new Developer is a different, active Developer; there is at least one unresolved defect; an Administrator cannot deactivate their own account |

The Sprint 4 pages for starting an execution and adding its result later still work ("Start execution, result later" on the Executions page). They are useful when a run starts before its result is known.

### 5.1 How "all or nothing" works

Each transaction adds all of its changes to one database session and saves them with one commit. If a business rule fails, nothing is saved and the user sees the reason. If MySQL rejects any part (for example, a value refused by a `CHECK` rule), the whole transaction is rolled back and the user sees a message instead of an error page. A test confirms this: a run whose defect has a severity MySQL refuses leaves no execution, result, or defect behind.

### 5.2 Predefined transactions named in the project proposal

| Proposal item | Where it is done |
|---|---|
| Add projects and test cases | Project and test case pages (Sprint 4) |
| Record test executions | Record test run (new) and the execution pages (Sprint 4) |
| Update test results | A new run through Record test run or Retest fix. Saved results are kept (FR-08). |
| Create defects | Record test run (new) and from a Failed result (Sprint 4) |
| Change defect statuses | Retest fix (new), assignment and resolution pages (Sprint 4) |
| Assign responsibilities | Hand over defects (new), defect assignment and project team members (Sprint 4) |
| Search historical records | Search page (new) |
| Generate reports | The six reports and CSV downloads (new) |

## 6. Routes

| Address | Method | Permission | Purpose |
|---|---|---|---|
| `/search/` | GET | `search_records` (all roles) | Search page |
| `/reports/` | GET | `view_reports` (all roles) | Report menu |
| `/reports/<report>` | GET | `view_reports` (all roles) | One report with its filters |
| `/reports/<report>/export` | GET | `generate_reports` (Administrator, Test Manager) | CSV download |
| `/executions/record-run` | GET, POST | `record_executions` (Administrator, Tester) | Record test run |
| `/defects/<id>/retest` | GET, POST | `record_executions` (Administrator, Tester) | Retest fix |
| `/users/<id>/handover` | GET, POST | `manage_users` (Administrator) | Hand over defects |

The report addresses are `failed-tests`, `unresolved-defects`, `repeated-failures`, `execution-history`, `results-by-environment`, and `project-status`. Search and reports use GET, so a filtered page can be bookmarked or shared as a link.

## 7. Setup Instructions

Section 7 of the [Sprint 4 document](Sprint_4_Backend_Application_Logic_and_Test_Results.md) still applies. No new packages or database changes are needed. After pulling the latest code:

1. **Activate the virtual environment** (Windows: `.venv\Scripts\activate`; macOS and Linux: `source .venv/bin/activate`).

2. **Run the automated tests.**

   ```text
   python -m pytest
   ```

   Expected result: `404 passed`.

3. **Start the application** and sign in.

   ```text
   flask --app run run
   ```

4. **Try the new pages** (the sample data from `flask --app run seed-sample-data` is enough):
   - **Search** in the menu: type "password", or choose the status "Result: Failed".
   - **Reports** in the menu: open a report, choose filters, and select Run report. Sign in as `sample.manager` or `sample.admin` to see **Download CSV**.
   - **Record test run** on the dashboard or the Executions page (as `sample.tester`): choose Failed, tick "Create a defect for this failure", and fill in the defect.
   - **Retest fix**: after `sample.developer` marks a defect Resolved, open the defect as `sample.tester`.
   - **Hand over defects**: as `sample.admin`, open the Developer's user page. A second active Developer account is needed.

### 7.1 Common problems

| Message or problem | Cause | Fix |
|---|---|---|
| "Enter a word or choose at least one filter." | The search was empty | Type a word or choose a filter. |
| "No record type matches all of the chosen filters." | The filters belong to different record types | Remove one of the filters (Section 3.2). |
| No Download CSV button | The role can view but not download reports | Sign in as an Administrator or Test Manager. |
| "Only a Resolved defect can be retested." | The defect is not Resolved yet | The assigned Developer marks it Resolved first. |
| "... has no unresolved defects to hand over." | Nothing to move | Nothing to do. |
| The hand-over list is empty | There is no other active Developer | Add or reactivate a Developer account first. |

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

**Result: 404 passed, 0 failed, 0 warnings, in 106.78 seconds.**

The report tests use a known set of records, so every expected number can be worked out by hand:

| Run | Test case | Environment | Date | Result | Defects raised |
|---|---|---|---|---|---|
| a1 | A | Env 1 | March 1, 10:00 | Failed | d1 (Critical, Assigned), d4 (Trivial, Closed) |
| a2 | A | Env 2 | March 5, 10:00 | Failed | d2 (Major, Open, not assigned), d3 (Minor, Resolved) |
| a3 | A | Env 1 | March 10, 10:00 | Passed | |
| b1 | B | Env 1 | March 5, 11:00 | Failed | |
| b2 | B | Env 2 | March 10, 11:00 | Passed | |
| c1 | C | Env 1 | March 7, 09:00 | Blocked | |
| c2 | C | Env 2 | March 8, 09:00 | No result yet | |

The project also has an active test case D that was never run and an inactive test case X. A second project is On Hold with one active test case that was never run.

| Test group | File | Tests | What the tests show | Result |
|---|---|---|---|---|
| Reports | `test_reports.py` | 34 | Failed executions b1, a2, a1 in that order with 0, 2, and 2 defects; unresolved defects d1 then d2, with d2 "Not assigned"; test case A failed 2 of 3 runs (66.7%), latest result Passed; 7 runs in the history including one "Not recorded"; Env 1: 4 runs, 1 passed, 2 failed, 1 blocked, 25.0%; Env 2: 3 runs, 1 passed, 1 failed, 1 not recorded, 50.0%; overall pass rate 33.3%; project line: team 2, 5 test cases, 4 active, 1 never run, 7 runs, 2 passed, 3 failed, 33.3%, 2 unresolved, 1 Critical, last run March 10 11:00; On Hold project with a blank pass rate; every filter of every report; 4 kinds of invalid filters explained and not run, with downloads refused (400); unknown report 404; Download CSV only for the Administrator and Test Manager; CSV file name and headings; a title starting with `=` is protected in the CSV. | Passed |
| Search | `test_search.py` | 20 | Every role can open the page; empty search explained; words find a project, a test case with its executions, and a defect; record type, severity, result status, defect status, test case status, environment, test case, assigned user, and date filters each return exactly the expected records; filters that cannot all apply explained; 4 kinds of invalid input explained; `%` and `_` searched as plain text. | Passed |
| Predefined transactions | `test_transactions.py` | 24 | Record test run saves a Passed run, and a Failed run with its Open defect, in one step; 5 kinds of invalid input save nothing; a part refused by MySQL rolls back the whole run; inactive test cases refused; a passing retest closes the defect, adds a Passed run and a note; a failing retest reopens it; only Resolved defects can be retested and only with Passed or Failed; Developers cannot retest; hand over moves only unresolved defects, sets Assigned, and can deactivate in the same step; the same Developer or an inactive Developer is refused and nothing changes; only the Administrator can hand over; the Developer's user page lists unresolved defects. | Passed |
| Permissions | `test_permissions.py` | 192 | Now 42 pages for every role (168 checks), including Record test run, Search, the report menu, the six reports, and the six downloads. The dashboard test now looks for "Record test run". | Passed |
| Sprint 3 and 4 tests | 14 other files | 134 | Unchanged. The check that every protected page sends signed-out visitors to sign in now also covers the 7 new routes. | Passed |
| **Total** | | **404** | | **404 passed** |

### 9.2 Sample data check

A script signed in as each sample account against the development database, with form protection turned on, as in normal use. It compared every report and search count with a hand-written SQL query run directly on MySQL, then ran the three transactions through the pages and checked the tables. It did not use the test database. The report figures shown were taken before the transaction steps.

```text
1. Pages and permissions
PASS sample.admin signs in
PASS sample.manager signs in
PASS sample.tester signs in
PASS sample.developer signs in
PASS sample.admin opens search, the report menu and all six reports
PASS sample.manager opens search, the report menu and all six reports
PASS sample.tester opens search, the report menu and all six reports
PASS sample.developer opens search, the report menu and all six reports
PASS sample.admin CSV downloads give 200
PASS sample.manager CSV downloads give 200
PASS sample.tester CSV downloads give 403
PASS sample.developer CSV downloads give 403
PASS Tester dashboard links to Record test run

2. Reports compared with direct SQL
PASS Failed Test Executions: 3 rows, same executions and defect counts as SQL
PASS Failed Test Executions: newest first
PASS Unresolved Defects: 1 rows, same defects as SQL
PASS Unresolved Defects: most severe first
PASS Repeated Test Failures: 1 rows, same failures, runs and rates as SQL
PASS Test Execution History: 4 rows, same count per result as SQL
PASS Test Results by Environment: 2 rows, same counts and pass rates as SQL
      Sample: Windows 11, Chrome {'Runs': '1', 'Passed': '1', 'Failed': '0', 'Blocked': '0', 'Skipped': '0', 'Not recorded': '0', 'Pass rate': '100.0'}
      Sample: macOS 14, Safari {'Runs': '3', 'Passed': '0', 'Failed': '3', 'Blocked': '0', 'Skipped': '0', 'Not recorded': '0', 'Pass rate': '0.0'}
PASS Overall Project Testing Status: 1 rows, same numbers as SQL
      Sample: Student Portal {'Team': '3', 'Test cases': '3', 'Runs': '4', 'Passed': '1', 'Failed': '3', 'Pass rate': '25.0', 'Unresolved defects': '1', 'Critical': '1'}

3. Report filters compared with direct SQL
PASS Failed tests filtered by environment: 3 rows, same as SQL
PASS Execution history for the sample project in the last 7 days: 4 rows, same as SQL
PASS Unresolved Critical defects: 1 rows, same as SQL
PASS Report refuses an end date before the start date, with a message

4. Search compared with direct SQL
PASS Words 'wrong password': 1 defects and 1 test cases, same as SQL
PASS Status 'Result: Failed' finds executions only: {'executions': 3}
PASS Severity Critical finds defects only: {'defects': 1}
PASS Project + environment filters: 3 executions, same as SQL
PASS Search with nothing entered asks for a word or filter

5. Predefined transactions
PASS Record test run (Failed + new defect) saves
PASS   tables: 1 execution, 1 Failed result and 1 Open defect, linked and reported by the tester
PASS Record test run refuses a defect on a Passed result and saves nothing
PASS Manager assigns the new defect to Riley Chen
PASS Developer marks it Resolved
PASS Tester sees the Retest fix button
PASS Developer cannot open the retest page (403)
PASS Passing retest saves and says the defect was closed
PASS   tables: defect Closed with a closed date and a retest note; new Passed run by the tester
PASS Administrator adds a second Developer (check.dev071651)
PASS Riley Chen has unresolved defects to hand over: [1]
PASS Tester cannot open the hand-over page (403)
PASS Hand over Riley Chen's defects to the second Developer
PASS   tables: all 1 moved, all Assigned, Riley has none left
PASS Hand them back and deactivate the second Developer in the same step
PASS   tables: Riley has them again, the second Developer is inactive

46 of 46 checks passed
```

The second Developer account was created only for this check, with a random password that was not shown or saved, and it was deactivated by the last hand-over.

### 9.3 Application start check

`flask --app run run` started without errors. `/login` returned 200, and `/search/`, `/reports/`, and `/reports/failed-tests` sent a signed-out visitor to sign in (302).

## 10. Requirements Coverage

| Requirement | How it is met | Tests |
|---|---|---|
| FR-12 Search and Filtering | Search page with words and filters for project, test case, status, environment, assigned user, severity, and dates; list filters from Sprint 4 remain | `test_search.py` |
| FR-13 Reporting | Six reports with filters, summary figures, and CSV download | `test_reports.py` |
| Predefined transactions (project proposal) | Record test run, Retest fix, and Hand over defects, each saved all or nothing (Section 5.2) | `test_transactions.py` |
| FR-02 Role-Based Access Control | New pages follow the permissions matrix: `search_records`, `view_reports`, `generate_reports`, `record_executions`, `manage_users` | `test_permissions.py`, `test_transactions.py` |
| FR-08 Execution History | Retesting and re-running add new executions; saved results are not changed | `test_transactions.py` |
| FR-10 and FR-11 Defects | Defects created with their failed run; retest closes or reopens with dates kept in step | `test_transactions.py` |
| FR-14 Input Validation | Every filter and form is checked on the server, with clear messages | All new test files |

## 11. Findings

1. **Saving several records at once.** By default, SQLAlchemy can send a half-built record to MySQL while the next record is being prepared ("autoflush"). The transactions build all their records first and save them with one commit, so MySQL never sees a partial transaction.
2. **Counting with outer joins.** A run with no result yet must still count as a run. The report queries count executions and results separately (`COUNT(execution_id)` and `COUNT(result_id)`), which is why "Not recorded" and the pass rate are correct. Grouped queries also name their starting table (`select_from`), so SQLAlchemy does not choose the wrong one.
3. **Words with special characters.** In SQL, `%` and `_` are wildcards inside `LIKE`. The search escapes them, so a user who types `100%` finds that text only.
4. **CSV files and spreadsheets.** A defect title such as `=SUM(1,1)` could run as a formula when the CSV is opened in a spreadsheet program. Values that start with `=`, `+`, `-`, or `@` are written with a leading apostrophe.
5. **Form classes named "Test...".** pytest tries to collect any class whose name starts with "Test", so `TestRunForm` is marked `__test__ = False`.

## 12. Dependencies

- **Report requirements:** the six reports follow `docs/reports/Sprint_3_Report_Requirements_and_Progress.md`, which is still marked Draft. If report fields or filters change when it is approved, only `app/services/reports.py` and `tests/test_reports.py` need updating.
- **Approved schema (issues #9 and #16, Syed Aziz):** the search and report queries use the Sprint 3 models. When the approved schema is added, run the tests; any differences appear in `tests/test_models_match_schema.py`. If the schema adds views or stored procedures for reports, the report functions can call them (Section 2.1).
- **GUI templates (issue #18, Zulaykha Malik):** the new pages in `app/templates/search/`, `app/templates/reports/`, and `app/templates/executions/record_run.html` can be replaced with the approved designs. The tests check page content such as messages, links, and table ids, so they will show if a replaced template leaves something out.
- **Sample data (issue #20, Abhishek Adile):** the reports and search work with any data. The larger the sample set, the more useful the reports are to try.
