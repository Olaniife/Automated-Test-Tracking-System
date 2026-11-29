# Sprint 5: System Test Report

## Project Information

**Project:** Automated Test Tracking System
**Course:** CSCI 695: Advanced Database Systems
**Sprint:** Sprint 5: Advanced Operations and Testing
**GitHub Issue:** #29: Conduct integration, regression and database-operation testing; track defects
**Role:** System testing lead
**Owner:** Abhishek Adile
**Reviewer:** Syed Aziz
**Status:** Submitted for review
**Test date:** November 28, 2026
**Environment:** MySQL 8.0.46 (Docker `mysql:8.0`), Python 3.13 in Docker, Flask 3.1.3, Flask-SQLAlchemy 3.1.1, SQLAlchemy 2.1.6, dependencies installed with uv

## 1. Summary

| Test type | Tests | Passed | Failed |
|---|---|---|---|
| **System tests** (integration, transactions, reports, search, database operations, volume) | 60 | 60 | 0 |
| **Regression**: Sprint 4 functional suite, re-run on the Sprint 5 build | 141 | 141 | 0 |
| **Regression**: the developers' pytest suite (Sprint 3 to 5), run in Docker | 404 | 404 | 0 |
| **Database operations**: CRUD, constraints, delete rules, transactions | 93 | 85 | 8 |

- **Integration:** the GUI, the Flask application and MySQL work together. Every action was driven through the web interface and its outcome was then checked independently in MySQL.
- **Searches, filters and reports:** the numbers on every one of the six reports, and every search filter, **equal the result of hand-written SQL**. The tests recompute the expected figures with their own queries instead of trusting the application.
- **Predefined transactions:** Record test run, Retest fix and Hand over defects all save everything or nothing.
- **Regression:** nothing that worked in Sprint 4 broke in Sprint 5.
- **Defects:** no defect in the application. Five defects in the database design and documents (DEF-001 to DEF-005) and five observations are in the [defect log](Defect_Log.md). **DEF-004 matters most for the final demonstration: the database has no views or stored procedures yet, but the proposal lists them as advanced operations.**

## 2. Test approach

| Type | What was done | Tool |
|---|---|---|
| Integration (GUI, Flask, MySQL) | Drove complete workflows over HTTP, for example record a failed run with a defect, assign, work, resolve, retest, close, using each role. After every step the MySQL rows were read directly. | `qa/system_tests.py` |
| Regression | Re-ran all 141 Sprint 4 functional tests and the 404 developer tests on the Sprint 5 build. | `qa/functional_tests.py`, pytest in Docker |
| Database operations | Direct SQL tests of insert, retrieve, update, delete, constraints, delete rules and rollback; plus the same operations through the GUI. | `qa/db_tests.py`, `qa/system_tests.py` |
| Searches and filters | Each filter alone and combined; the counts were compared with hand-written SQL `LIKE` and `JOIN` queries. | `qa/system_tests.py` |
| Reports | Each report exported as CSV; every row, order and summary number was compared with a hand-written SQL query. | `qa/system_tests.py` |
| Stored procedures | Checked whether any exist. None do (DEF-004). | `qa/db_tests.py` |
| Validation messages | Success and error messages checked after valid and invalid input in every form. | functional and system suites |
| Volume | Inserted 1,200 more failed executions and measured the report and search pages. | `qa/system_tests.py` |

## 3. Results by area

| Area | Tests | Passed | Failed | IDs |
|---|---|---|---|---|
| Integration | 4 | 4 | 0 | ST-001 to ST-004 |
| Transactions | 13 | 13 | 0 | ST-005 to ST-017 |
| Reports | 17 | 17 | 0 | ST-018 to ST-034 |
| Search | 19 | 19 | 0 | ST-035 to ST-053 |
| Database operations | 5 | 5 | 0 | ST-054 to ST-058 |
| Performance | 2 | 2 | 0 | ST-059 to ST-060 |
| **Total** | **60** | **60** | **0** | |

### Volume and speed

- Reports stay fast and announce truncation with 1,200+ failures: 1213 failed executions in DB; page HTTP 200 in 0.24s with truncation notice: True; CSV export of execution-history returned 1000 rows in 1.52s
- Search stays accurate and fast on 1,200+ executions: search over 1240 executions: 1200 found (SQL 1200) in 0.12s

## 4. Defects

| ID | Test | Actual result | Defect |
|---|---|---|---|
| DB-086 | Project with a status from another category | Statement was ACCEPTED (1 row(s) affected) but should have been rejected | DEF-001 |
| DB-087 | Test case with a result status | Statement was ACCEPTED (1 row(s) affected) but should have been rejected | DEF-001 |
| DB-088 | Result using a defect status | Statement was ACCEPTED (1 row(s) affected) but should have been rejected | DEF-001 |
| DB-089 | Defect on a passed execution | Statement was ACCEPTED (1 row(s) affected) but should have been rejected | DEF-002 |
| DB-090 | Defect resolved before it was reported | Statement was ACCEPTED (1 row(s) affected) but should have been rejected | DEF-003 |
| DB-091 | Stored procedures exist (proposal requirement) | stored procedures found: 0 | DEF-004 |
| DB-092 | Views exist (proposal: 'views, stored procedures, transactions') | views found: 0 | DEF-004 |
| DB-093 | A Closed defect without a closed date is rejected | ACCEPTED: a Closed defect with NULL closed_date was stored | DEF-003 |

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
uv run python -m qa.system_tests        # 60 tests; rewrites System_Test_Results.csv
uv run python -m qa.functional_tests    # regression: 141 tests
docker compose run --rm tests pytest -q # regression: 404 developer tests
uv run python -m qa.db_tests            # database operations
uv run python scripts/build_test_reports.py   # rebuild these reports from the CSV files
```

## 7. Full results

| ID | Area | Test | Steps | Expected result | Actual result | Status |
|---|---|---|---|---|---|---|
| ST-001 | Integration | End-to-end defect lifecycle across all roles | record-run (Failed + defect) -> assign -> In Progress -> Resolved -> retest Passed | Defect ends Closed; every step saved in MySQL; original run kept | 1 tester records failed run + defect: HTTP 302 -> /executions/41, rows +1/+1/+1: True; 2 manager assigns -> Assigned; 3 developer works and resolves -> Resolved; 4 tester retests (Passed) -> Closed, retest execution recorded: True; 5 defect page shows Closed + corrective action | **Pass** |
| ST-002 | Integration | Failed retest reopens the defect | POST /defects/<resolved>/retest with result Failed | Status Reopened, resolved date cleared, new execution kept | HTTP 302 -> /defects/8; status Reopened; resolved_date cleared: True; new execution recorded | **Pass** |
| ST-003 | Integration | Only a Resolved defect can be retested | POST retest on an Open defect (#9) | Refused, nothing saved | HTTP 302 -> /defects/9; message: Only a Resolved defect can be retested. | **Pass** |
| ST-004 | Integration | Dashboard numbers equal MySQL counts after the workflows | Compare dashboard with SELECT COUNT(*) | All numbers appear | DB counts [4, 19, 43, 5]; present on dashboard: [True, True, True, True] | **Pass** |
| ST-005 | Transactions | Record run (Passed) saves execution + result only | POST /executions/record-run status Passed | +1 execution, +1 result, +0 defects | HTTP 302 -> /executions/44; (executions, results, defects) (43, 42, 11) -> (44, 43, 11) | **Pass** |
| ST-006 | Transactions | Record run (Failed, no defect box) saves no defect | POST status Failed without create_defect | +1/+1/+0 | HTTP 302 -> /executions/45; (44, 43, 11) -> (45, 44, 11) | **Pass** |
| ST-007 | Transactions | Failed run with an incomplete defect saves nothing | POST create_defect=y with blank defect fields | All-or-nothing: nothing saved | HTTP 200; This field is required when creating a defect. \| This field is required when creating a defect. \| This field is required when creating a defect. \| This field is required when creating a defect.; totals unchanged: True | **Pass** |
| ST-008 | Transactions | A defect cannot be created with a Passed result | POST Passed + create_defect=y | No defect created | HTTP 200; defects 11 -> 11; A defect can only be created when the result is Failed. | **Pass** |
| ST-009 | Transactions | Future execution date is refused | POST execution_date +3 days | Error, nothing saved | HTTP 200; The date and time cannot be in the future. | **Pass** |
| ST-010 | Transactions | Inactive test case or environment is refused | POST record-run with test case 14 / environment 6 | Nothing saved | inactive test case: HTTP 200; retired environment: HTTP 200; totals unchanged: True | **Pass** |
| ST-011 | Transactions | Blocked and Skipped runs are recorded | POST record-run with Blocked, then Skipped | +2 executions, +2 results | HTTP 302 -> /executions/46, HTTP 302 -> /executions/47; (45, 44, 11) -> (47, 46, 11) | **Pass** |
| ST-012 | Transactions | A defect status cannot be posted as a result | POST record-run status_id=12 | Rejected | HTTP 200; Not a valid choice. | **Pass** |
| ST-013 | Transactions | Developer cannot record a run | POST /executions/record-run as Developer | 403 | HTTP 403 | **Pass** |
| ST-014 | Transactions | Hand over a Developer's defects and deactivate the account | POST /users/8/handover to_user=9, deactivate=y | All unresolved defects move (Assigned); account deactivated; closed defects stay | HTTP 302 -> /users/8; unresolved before 3, after 0; now with smarino as Assigned: 4; cwei active=0; resolved/closed history kept with cwei: 3 | **Pass** |
| ST-015 | Transactions | Defects cannot be handed to a non-Developer | POST handover to_user=4 (Tester) | Rejected, no defect reassigned | HTTP 200; Not a valid choice. | **Pass** |
| ST-016 | Transactions | Defects cannot be handed to a deactivated Developer | POST handover to_user=8 (deactivated) | Rejected | HTTP 200; Not a valid choice. | **Pass** |
| ST-017 | Transactions | Only the Administrator can use Hand over defects | GET /users/8/handover as Tester | 403 | Tester opens handover page: HTTP 403 | **Pass** |
| ST-018 | Reports | Failed Test Executions matches SQL | Export CSV, compare ids/summary with SELECT on test_results | Same execution ids and summary numbers | report rows 13 vs SQL 13; same execution ids: True; summary {'Failed executions': '13', 'Test cases affected': '8', 'Failures without a defect': '3'}; SQL no-defect 3, cases 8 | **Pass** |
| ST-019 | Reports | Unresolved Defects matches SQL, ordered by severity/priority/age | Export CSV; compare ids and order with ORDER BY query | Same ids in same order | report order [3, 5, 9, 10]; SQL order (severity, priority, oldest) [3, 5, 9, 10] | **Pass** |
| ST-020 | Reports | Repeated Test Failures matches SQL (>= 2 failures) | Export CSV; compare with GROUP BY ... HAVING query | Same test cases with same failure/run counts | report {'REG-005': (3, 3), 'LIB-005': (2, 3), 'REG-002': (2, 3), 'BKS-005': (2, 2)}; SQL {'REG-002': (2, 3), 'REG-005': (3, 3), 'LIB-005': (2, 3), 'BKS-005': (2, 2)} | **Pass** |
| ST-021 | Reports | Test Execution History matches SQL | Export CSV; compare row count, pending runs, ordering | Every execution listed, newest first | rows 40 vs 40; 'Not recorded' 1 vs SQL 1; newest first: True | **Pass** |
| ST-022 | Reports | Test Results by Environment matches SQL | Export CSV; compare per-environment counts | All counts equal | 5 environments in report vs 5 with runs; mismatches: none | **Pass** |
| ST-023 | Reports | Pass-rate arithmetic is correct | Recompute pass rate from the exported counts | Equals Passed / (runs with a result), 1 decimal | pass-rate recomputed as Passed / runs-with-result; mismatches: none | **Pass** |
| ST-024 | Reports | Overall Project Testing Status matches SQL | Export CSV; compare 6 figures per project with correlated sub-queries | All figures equal | 4 projects; mismatches: none | **Pass** |
| ST-025 | Reports | 'Active test cases never run' matches SQL | Compare column with NOT EXISTS query | Same counts | report {}; SQL {} | **Pass** |
| ST-026 | Reports | Project filter limits a report | Export failed-tests?project_id=1 | Only project 1 failures, count equals SQL | filtered rows 6 vs SQL 6 | **Pass** |
| ST-027 | Reports | Date range filter (To date inclusive) | Export execution-history 5-6 Oct 2026 | Count equals SQL for [5 Oct, 7 Oct) | date-filtered rows 7 vs SQL 7 (To date includes the whole day) | **Pass** |
| ST-028 | Reports | Combined environment + result filters | Export execution-history?environment_id=5&result_status_id=9 | Count equals SQL | combined filters rows 3 vs SQL 3 | **Pass** |
| ST-029 | Reports | Minimum-failures filter | Export repeated-failures?min_failures=3 | Count equals SQL | min_failures=3 -> 1 rows vs SQL 1 | **Pass** |
| ST-030 | Reports | Invalid filters show a message and block the download | date_to before date_from on page and export | Warning on page, HTTP 400 on CSV | page: HTTP 200 with warning; export: HTTP 400 | **Pass** |
| ST-031 | Reports | Unknown report gives 404 | GET /reports/does-not-exist | 404 | HTTP 404 | **Pass** |
| ST-032 | Reports | CSV download has correct content type and filename | Inspect response headers | text/csv attachment named <report>-<date>.csv | text/csv; charset=utf-8; attachment; filename="failed-tests-2026-11-29.csv" | **Pass** |
| ST-033 | Reports | CSV formula injection is neutralised | Create a project named =HYPERLINK(...), export project-status | Cell starts with an apostrophe | cell exported as ['\'=HYPERLINK("http://evil.example")'] | **Pass** |
| ST-034 | Reports | All roles can view reports | GET /reports/execution-history as each role | 200 for all | view access by role: {'nrahman': 200, 'mwebb': 200, 'pnair': 200, 'cwei': 200} | **Pass** |
| ST-035 | Search | Keyword 'password' finds the same records as SQL LIKE | GET /search/?q=password; compare 4 section counts with hand-written SQL | Equal counts for projects, test cases, executions, defects | GUI counts {'projects': 0, 'test_cases': 2, 'executions': 3, 'defects': 1} vs SQL {'projects': 0, 'test_cases': 2, 'executions': 3, 'defects': 1} | **Pass** |
| ST-036 | Search | Keyword 'waitlist' finds the same records as SQL LIKE | GET /search/?q=waitlist; compare 4 section counts with hand-written SQL | Equal counts for projects, test cases, executions, defects | GUI counts {'projects': 1, 'test_cases': 2, 'executions': 5, 'defects': 2} vs SQL {'projects': 1, 'test_cases': 2, 'executions': 5, 'defects': 2} | **Pass** |
| ST-037 | Search | Keyword 'build' finds the same records as SQL LIKE | GET /search/?q=build; compare 4 section counts with hand-written SQL | Equal counts for projects, test cases, executions, defects | GUI counts {'projects': 0, 'test_cases': 0, 'executions': 40, 'defects': 1} vs SQL {'projects': 0, 'test_cases': 0, 'executions': 40, 'defects': 1} | **Pass** |
| ST-038 | Search | Keyword 'discount' finds the same records as SQL LIKE | GET /search/?q=discount; compare 4 section counts with hand-written SQL | Equal counts for projects, test cases, executions, defects | GUI counts {'projects': 0, 'test_cases': 1, 'executions': 2, 'defects': 1} vs SQL {'projects': 0, 'test_cases': 1, 'executions': 2, 'defects': 1} | **Pass** |
| ST-039 | Search | Keyword 'mobile' finds the same records as SQL LIKE | GET /search/?q=mobile; compare 4 section counts with hand-written SQL | Equal counts for projects, test cases, executions, defects | GUI counts {'projects': 1, 'test_cases': 0, 'executions': 1, 'defects': 0} vs SQL {'projects': 1, 'test_cases': 0, 'executions': 1, 'defects': 0} | **Pass** |
| ST-040 | Search | Keyword 'Fix' finds the same records as SQL LIKE | GET /search/?q=Fix; compare 4 section counts with hand-written SQL | Equal counts for projects, test cases, executions, defects | GUI counts {'projects': 0, 'test_cases': 0, 'executions': 8, 'defects': 2} vs SQL {'projects': 0, 'test_cases': 0, 'executions': 8, 'defects': 2} | **Pass** |
| ST-041 | Search | Search ignores upper/lower case | q=WAITLIST vs q=waitlist | Same results | upper-case {'projects': 1, 'test_cases': 2, 'executions': 5, 'defects': 2} vs lower-case {'projects': 1, 'test_cases': 2, 'executions': 5, 'defects': 2} | **Pass** |
| ST-042 | Search | Result-status filter finds executions only | GET /search/?status_id=9 | Executions = number of Failed results; other record types omitted | Failed-result filter: {'projects': None, 'test_cases': None, 'executions': 13, 'defects': None}; SQL executions 13 | **Pass** |
| ST-043 | Search | Severity filter | GET /search/?severity=Major | Defect count equals SQL | severity=Major -> {'projects': None, 'test_cases': None, 'executions': None, 'defects': 4}; SQL 4 | **Pass** |
| ST-044 | Search | Environment filter | GET /search/?environment_id=5 | Executions and defects counts equal SQL | environment filter {'projects': None, 'test_cases': None, 'executions': 8, 'defects': 2}; SQL executions 8, defects 2 | **Pass** |
| ST-045 | Search | Assigned-user filter | GET /search/?assigned_to=8 | Defects assigned to the user equal SQL | user filter {'projects': 2, 'test_cases': None, 'executions': 0, 'defects': 5}; SQL defects 5, executions run by this user 0 | **Pass** |
| ST-046 | Search | Project filter | GET /search/?project_id=2 | Counts equal SQL | project filter {'projects': 1, 'test_cases': 6, 'executions': 10, 'defects': 2}; SQL (6, 10, 2) | **Pass** |
| ST-047 | Search | Date range of one day includes the whole day | GET /search/?date_from=...&date_to=<same day> | Count equals SQL | single-day range {'projects': None, 'test_cases': None, 'executions': 4, 'defects': None}; SQL 4 | **Pass** |
| ST-048 | Search | Keyword combined with project and record type | GET /search/?q=password&project_id=1&record_type=defects | Count equals SQL | keyword+project+type {'projects': None, 'test_cases': None, 'executions': None, 'defects': 1}; SQL 1 | **Pass** |
| ST-049 | Search | Empty search shows guidance | GET /search/?q= | 'Enter a word or choose at least one filter.' | HTTP 200 | **Pass** |
| ST-050 | Search | A word that matches nothing returns no records | GET /search/?q=zzzxxyyqq | 0 in each section, no error | no-match search {'projects': 0, 'test_cases': 0, 'executions': 0, 'defects': 0} | **Pass** |
| ST-051 | Search | End date before start date is rejected | GET /search/ with reversed dates | Validation message | HTTP 200 | **Pass** |
| ST-052 | Search | Contradictory filters explain why nothing is shown | GET /search/?status_id=9&severity=Major | 'No record type matches all of the chosen filters' | HTTP 200 | **Pass** |
| ST-053 | Search | A literal % is searched as text, not as a wildcard | GET /search/?q=% | Only records that contain a literal '%' (the 2 discount/tax cases), not every record | '%' search found 2 test cases; rows containing a literal % in SQL: 2 | **Pass** |
| ST-054 | Database operations | Insert, retrieve, update and delete through the GUI | environment: POST new -> GET list -> POST edit -> POST delete | Each GUI step is reflected in MySQL and on the page | insert HTTP 302 -> /environments/ id=7; update verified in MySQL; retrieve: new name listed; delete verified in MySQL, and the environment is no longer listed | **Pass** |
| ST-055 | Database operations | Users cannot be deleted through the GUI (history protected) | POST /users/4/delete | 404/405; user kept | HTTP 404 (no delete route for users; history preserved) | **Pass** |
| ST-056 | Database operations | Database UNIQUE rule is surfaced as a friendly GUI message | POST an existing environment name | No duplicate row; no server error | duplicate environment name blocked, row count unchanged | **Pass** |
| ST-057 | Database operations | MySQL stamps updated_at after a GUI edit | POST /test-cases/2/edit; read updated_at | updated_at set and different from created_at | updated_at stamped by MySQL ON UPDATE after GUI edit | **Pass** |
| ST-058 | Database operations | Failed 3-table transaction leaves no partial data | INSERT execution; INSERT result; INSERT defect (invalid severity); rollback | Counts unchanged | after a CHECK violation on the 3rd insert, (executions, results, defects) (40, 39, 10) -> (40, 39, 10) | **Pass** |
| ST-059 | Performance | Reports stay fast and announce truncation with 1,200+ failures | Insert 1,200 failed executions; open report; export CSV | Page < 5 s, truncation notice shown, export < 10 s | 1213 failed executions in DB; page HTTP 200 in 0.24s with truncation notice: True; CSV export of execution-history returned 1000 rows in 1.52s | **Pass** |
| ST-060 | Performance | Search stays accurate and fast on 1,200+ executions | GET /search/?q=bulk | Count equals SQL; < 5 s | search over 1240 executions: 1200 found (SQL 1200) in 0.12s | **Pass** |
