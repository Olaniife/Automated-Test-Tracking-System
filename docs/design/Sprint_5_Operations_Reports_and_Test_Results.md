# Sprint 5 — Operations, Reports and Test Results

**Project:** Automated Test Tracking System  
**GitHub issue:** #31  
**Owner:** Luma Fisher  
**Reviewer:** Ahmed Adekoya  
**Status:** Draft for technical review

## 1. Purpose and scope

This document extends the Sprint 4 user guide to cover the implemented search, reporting, database operations and predefined transactions. It uses the Sprint 1 requirements, the available Sprint 4 guide, the application source in the supplied repository, and the team’s November 28, 2026 test report. The application records testing activity; it does not execute automated tests. The results below are reported by the testing team, not independently rerun for this document. Final-build confirmation and approval remain pending.

## 2. Access and navigation

Sign in with an active account at the application address provided by the team (local deployment: http://localhost:5000). Use the navigation menu to open Search, Reports, Projects, Test cases, Executions, Defects or Environments. Administrators also have access to Users. Select a record name or ID to open its details; use breadcrumbs or the menu to return.

| Operation | Authorized roles |
|---|---|
| Search records; view reports | All four roles |
| Export reports as CSV | Administrator, Test Manager |
| Record test run; retest fix | Administrator, Tester |
| Assign defects | Administrator, Test Manager |
| Update defect resolution | Administrator; Developer for assigned defects |
| Hand over defects and manage accounts | Administrator |

## 3. Search and filtering (FR-12)

1. Select Search in the navigation menu.
2. Enter a keyword (name, ID, title, description or notes) or select at least one filter.
3. Choose the record type, project, test case, status, environment, assigned user, severity and date range as needed. Select Search.
4. Review the results grouped by projects, test cases, executions and defects. Click a linked record to inspect its details. Select Clear to reset the criteria.

Each filter applies only to compatible record types: severity applies to defects, result status to executions, and environment to executions and defects. The assigned-user filter matches project membership, execution tester or defect assignee as appropriate. Combined filters must all match. Keyword matching is case-insensitive in the tested database and treats literal wildcard characters as text. The end date includes the entire day. The interface displays the total count and at most 50 records per type. An empty search requests criteria; a no-match search returns empty results; incompatible filters display guidance to remove a filter. A reversed date range is rejected.

![Figure 1. Search results from the repository test evidence.](../testing/screenshots/14_search_results.png)

## 4. Reports (FR-13)

Open Reports and select one of the six report cards. Choose the filters available for that report, then select Run report. Review the summary cards and result table. Select Clear to reset filters. Administrators and Test Managers can select Download CSV to export the filtered rows; Testers and Developers can view reports but cannot export them. Invalid filters show a warning and prevent export. The report service limits output to 1,000 rows; narrow the filters if a truncation notice appears. CSV text that could be interpreted as a spreadsheet formula is escaped.

![Figure 2. Available reports.](../testing/screenshots/15_reports_menu.png)

### 4.1 Failed Test Executions

Purpose: identify failed runs and their related defects, newest first. Filters: project, test case, environment, from/to dates. Output: execution ID, date, project, test case, environment, tester, actual result and defect count. Use the execution link to investigate a failure.

![Figure 3. Failed Test Executions report.](../testing/screenshots/16_report_failed_tests.png)

### 4.2 Unresolved Defects

Purpose: prioritize defects that are neither Resolved nor Closed. Filters: project, environment, severity, assigned developer, reported from/to dates. Output: defect ID, title, project, severity, priority, status, assignee, reported date and days open. Results are ordered by severity and priority, then reported date. Open the defect link to review the record.

### 4.3 Repeated Test Failures

Purpose: identify cases with repeated failures. Filters: project, environment, from/to dates, minimum failures (default 2; allowed range 2–100). Output: project, test case, failures, runs, failure rate, last failure and latest result within the selected scope. Failure rate uses failed results divided by recorded results, not all executions.

![Figure 4. Repeated Test Failures report.](../testing/screenshots/18_report_repeated_failures.png)

### 4.4 Test Execution History

Purpose: preserve and review previous runs, newest first, including executions with no recorded result. Filters: project, test case, environment, result, tester, from/to dates. Output: execution ID, date, project, test case, environment, tester, result and defect count. A missing result appears as Not recorded.

### 4.5 Test Results by Environment

Purpose: compare testing outcomes across environments with executions in the selected scope. Filters: project, test case, from/to dates. Output: environment, operating system, browser, runs, passed, failed, blocked, skipped, not recorded and pass rate. Pass rate is passed results divided by runs with a recorded result; rates are rounded to one decimal and unavailable when the denominator is zero.

### 4.6 Overall Project Testing Status

Purpose: summarize project-level testing and unresolved defects. Filters: project and project status. Output: project, status, team size, test cases, active cases, active cases never run, runs, passed, failed, pass rate, unresolved defects, critical unresolved defects and last run. Select a project link to inspect the underlying records.

![Figure 5. Overall Project Testing Status report.](../testing/screenshots/17_report_project_status.png)

## 5. Predefined transactions

The transactions below update related records together through Flask-SQLAlchemy. The service prepares the changes and the route commits them once. If a database error occurs, the session rolls back the entire operation. Users do not need to enter SQL.

### 5.1 Record test run

1. As an Administrator or Tester, open Executions and select Record test run.
2. Select an active test case and active environment. Enter execution date and time (not in the future), optional configuration notes, result (Passed, Failed, Blocked or Skipped), actual result and optional notes.
3. For a Failed result, optionally select Create a defect for this failure and enter defect title, description, severity and priority.
4. Select Save test run. The execution detail opens after a successful save.

Successful operation: one new execution and one result are created; an optional defect is created with Open status and linked to the failed execution. A non-failed result cannot create a defect. Missing required fields or invalid selections prevent saving. The previous execution history is retained.

![Figure 6. Record a test run form.](../testing/screenshots/09_record_test_run_form.png)

### 5.2 Retest fix

1. As an Administrator or Tester, open Defects and select a Resolved defect linked to an active test case.
2. Select Retest fix. Choose an active environment, enter date and time, configuration notes if applicable, result (Passed or Failed) and actual result.
3. Save the form and review the updated defect detail.

A Passed retest creates a new execution and result and changes the defect to Closed. A Failed retest creates a new execution and result and changes the defect to Reopened, clearing resolved and closed dates. The original failure remains recorded; the retest is described in resolution notes. An Open or otherwise non-Resolved defect cannot be retested; Blocked and Skipped are not valid retest results. These changes commit together or roll back together.

![Figure 7. Defect detail screen (repository evidence; not a separate retest result capture).](../testing/screenshots/11_defect_detail.png)

### 5.3 Hand over defects

1. As an Administrator, open Users and select a Developer with unresolved defects.
2. Select Hand over to another Developer.
3. Choose a different active Developer. Optionally select Also deactivate this account.
4. Save and check the confirmation and updated assignments.

Open, Assigned, In Progress and Reopened defects are moved to the new Developer with Assigned status and an updated assigned date. If selected, account deactivation is saved in the same transaction. Resolved and Closed defects are not moved. The system refuses an invalid recipient, the same Developer, or a handover with no unresolved defects. A user cannot deactivate their own account through the operation. A dedicated handover screenshot was not included in the supplied repository; obtain one from the final build if needed.

## 6. Database operations and technical implementation

| Operation | User workflow | Database behavior |
|---|---|---|
| Create | New project, test case, environment or user; record run | INSERT into corresponding tables; keys and validation apply |
| Retrieve | Lists, details, Search and Reports | SELECT with filters, joins and ordering |
| Update | Edit permitted record; assign or resolve defect | UPDATE permitted fields; dates and foreign keys maintained |
| Delete | Authorized Delete control where available | DELETE subject to dependencies; users are deactivated instead of deleted |

The SQLAlchemy services generate SQL for MySQL. Advanced operations include INNER JOIN and LEFT OUTER JOIN to connect projects, cases, executions, environments, results and defects; COUNT, SUM and conditional CASE expressions to summarize results; GROUP BY and HAVING to find repeated failures; MAX to find latest dates; and NOT EXISTS to identify active cases never run. Filters use WHERE conditions, date bounds and escaped LIKE matching; ordering and row limits control output. Primary keys, foreign keys, unique constraints and check constraints support data integrity. The predefined transactions use one commit and rollback on rejection; they are application-level transactions, not MySQL stored procedures.

Stored procedures and SQL views are not present in the supplied base schema, as confirmed by DB-091 and DB-092. This is an outstanding proposal requirement (DEF-004), not an implemented feature. The team should confirm whether these objects have been added in a later build or formally disposition the gap.

## 7. Successful and unsuccessful operations

| Scenario | System response |
|---|---|
| Valid record or transaction | Confirmation message; saved record or updated detail/list |
| Missing or invalid form values | Field validation messages; no save |
| Duplicate unique value | Duplicate-record message; no duplicate row |
| Delete referenced record | Dependency warning; record retained |
| Invalid result/defect combination | Defect creation refused unless result is Failed |
| Retest of non-Resolved defect | Only a Resolved defect can be retested |
| Invalid report dates | Correct-filter warning; CSV request rejected (HTTP 400) |
| Unauthorized protected action | HTTP 403; no permitted change |
| Database constraint failure | Transaction rolled back; message indicates nothing was saved |

![Figure 8. Example form validation messages.](../testing/screenshots/05_project_form_validation_errors.png)

## 8. Integration, regression and database testing

The following results are from the team's Sprint 5 System Test Report (November 28, 2026), submitted for review by Abhishek Adile. The environment was MySQL 8.0.46 and Flask 3.1.3 in Docker. Tests were not independently executed for this documentation.

| Test suite | Executed | Passed | Failed |
|---|---:|---:|---:|
| System / integration | 60 | 60 | 0 |
| Sprint 4 functional regression | 141 | 141 | 0 |
| Developer pytest regression | 404 | 404 | 0 |
| Direct database operations (base schema) | 93 | 85 | 8 |
| Direct database operations (proposed fixes, separate retest) | 93 | 90 | 3 |

The 60 system tests comprised integration (4), transactions (13), reports (17), search (19), database operations (5) and performance (2). All passed. The suites overlap in scope; counts are not combined into a single acceptance rate.

| Evidence ID | Verified outcome reported by QA |
|---|---|
| ST-001–003 | Failed run through assignment, resolution and retest; invalid retest refused |
| ST-005–017 | Predefined transactions save together or are refused without partial changes |
| ST-018–034 | Six report outputs compared with independent SQL; filters, CSV and access checks |
| ST-035–053 | Search counts compared with SQL; combined filters and invalid criteria handled |
| ST-054–058 | GUI CRUD, history protection, uniqueness, timestamps and rollback verified |
| ST-059–060 | Report truncation and search accuracy checked with over 1,200 additional executions |

In the reported volume test, 1,213 failed executions produced a report page in 0.24 seconds; a 1,000-row CSV export took 1.52 seconds. Search over 1,240 executions returned 1,200 matches in 0.12 seconds, matching SQL. These are test-environment observations, not production guarantees.

## 9. Known limitations and outstanding confirmations

| Reference | Finding |
|---|---|
| DEF-001 | Direct SQL accepts status values from an incorrect category. |
| DEF-002 | Direct SQL can link a defect to a non-failed execution; application validation rejects it. |
| DEF-003 | Direct SQL permits inconsistent defect dates or Closed defects without a closed date. |
| DEF-004 | SQL views and stored procedures absent in the supplied base schema. |
| DEF-005 | Design documents retain draft/pending approval labels. |

The proposed integrity fixes improved direct database results from 85/93 to 90/93 in a separate retest; the report states that they had not been applied to the main schema. DEF-002 and DEF-004 remained after that retest. Functional and system suites still passed with the proposed fixes; the 404 developer tests were not rerun against the fixes. Project-level access restrictions beyond the role checks remain a clarification item. Final screenshots, technical accuracy and any subsequent fixes should be confirmed with the team before final submission.

## 10. References

- Sprint 1 Requirements Specification (FR-01–FR-14); Sprint 4 User Guide and Functions Documentation (issue #25).
- `app/routes/reports.py`, `app/routes/search.py`, `app/routes/executions.py`, `app/routes/defects.py`, `app/routes/users.py`.
- `app/services/reports.py`, `app/services/search.py`, `app/services/transactions.py`, `app/utils/permissions.py`, `app/utils/saving.py`, `app/forms/transaction_forms.py`, `app/forms/report_forms.py`.
- `database/draft_schema.sql`, `database/proposed_integrity_fixes.sql`, `database/sample_data.sql`.
- `docs/testing/Sprint_5_System_Test_Report.md`, `System_Test_Results.csv`, `DB_Test_Results.csv`, `DB_Test_Results_with_proposed_fixes.csv`, `Defect_Log.md` (within docs/testing).
- `docs/testing/screenshots/` — original repository screenshots, not newly generated images.
