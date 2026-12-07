# Defect Log

**Project:** Automated Test Tracking System  |  **Maintained by:** Abhishek Adile (testing)  |  **Last updated:** December 6, 2026 (final acceptance test: [report](Final_Acceptance_Test_Report.md); DEF-001, DEF-003 and DEF-004 fixed and verified, DEF-002 closed by decision, DEF-005 open)

Severity: **Critical** data loss, security hole or unusable system; **Major** a required function fails or invalid data is saved with no workaround; **Minor** wrong behavior with a workaround or a rule gap; **Trivial** cosmetic. Format defined in the [Sprint 1 acceptance criteria](../requirements/Sprint_1_Acceptance_Criteria_Test_Scenarios_and_Sample_Data.md#7-defect-recording-format).

## Summary

| ID | Title | Severity | Owner | Status |
|---|---|---|---|---|
| DEF-001 | The database accepts a status of the wrong kind (for example a Failed status on a project) | Major | Syed Aziz (schema, issue #9) with Faheel (issue #16) | Fixed and verified December 6, 2026 (triggers and CHECK constraints now loaded by Docker and the test reset) |
| DEF-002 | The database accepts a defect linked to an execution that did not fail | Minor | Syed Aziz (schema) and Kendrick Kwiwongbaye (application) | Fixed and verified December 7, 2026: triggers on defects and test_results enforce the rule (DB-089, DB-094 to DB-097); Record test run flushes the execution and result first and stays one transaction |
| DEF-003 | Defect dates and status can contradict each other | Minor | Syed Aziz (schema) with Faheel | Fixed and verified December 6, 2026 (triggers and CHECK constraints now loaded by Docker and the test reset) |
| DEF-004 | No views or stored procedures exist, although the proposal lists them (Sprint 3 deliverables and advanced operations) | Major | Faheel (issues #16 and #28) | Fixed and verified December 6, 2026: 3 stored procedures and 4 views |
| DEF-005 | Project documents and the schema file still say Draft or Pending | Minor | Ahmed Adekoya (issues #10 and #15) and Syed Aziz (issue #9) | Open |

No **Critical** defect was found. No defect was found in the Sprint 4 functions or the search, report and transaction features: all 141 functional and 60 system tests of those features passed. The defects are in the **database design** and in **project documents**.

## Details

### DEF-001: The database accepts a status of the wrong kind (for example a Failed status on a project)

| Field | Detail |
|---|---|
| Found in | Sprint 3 (#20) |
| Test IDs | DB-086, DB-087, DB-088 |
| Severity | Major |
| Responsible owner | Syed Aziz (schema, issue #9) with Faheel (issue #16) |
| Status | Fixed and verified December 6, 2026 (triggers and CHECK constraints now loaded by Docker and the test reset) |
| Steps to reproduce | 1. Load the schema. 2. Run `INSERT INTO projects (project_name,start_date,status_id,created_by) VALUES ('Wrong Category','2026-11-01',9,1)` (status 9 = Result: Failed). Repeat with a test case using status 9, and a test result using status 12 (Defect: Open). |
| Expected result | MySQL rejects the row (AC-15): a project must have a PROJECT status, a test case a TEST_CASE status, a result a RESULT status. |
| Actual result | MySQL accepted all three rows. `statuses.category` is not enforced by the four foreign keys that point at `statuses`. The application's forms stop it, but the database does not. |
| Retest | With `database/proposed_integrity_fixes.sql` applied, DB-086, DB-087 and DB-088 pass (error 1644 from the new triggers). Functional (141) and system (60) suites still pass 100%. Main schema not changed. |

### DEF-002: The database accepts a defect linked to an execution that did not fail

| Field | Detail |
|---|---|
| Found in | Sprint 3 (#20) |
| Test IDs | DB-089 |
| Severity | Minor |
| Responsible owner | Syed Aziz (schema) and Kendrick Kwiwongbaye (application) |
| Status | Fixed and verified December 7, 2026: triggers on defects and test_results enforce the rule (DB-089, DB-094 to DB-097); Record test run flushes the execution and result first and stays one transaction |
| Steps to reproduce | 1. Run `INSERT INTO defects (execution_id,title,description,severity,priority_id,status_id,reported_by) VALUES (1,'t','d','Minor',2,12,1)` (execution 1 is Passed). |
| Expected result | Rejected: the proposal connects defects to *failed* executions (objective IV). |
| Actual result | Originally accepted (only the application refused it, FT-101). After the fix, MySQL rejects it with error 1644 'A defect can only belong to an execution with a Failed result'. |
| Retest | Not fixed by the proposed script on purpose: a trigger would break the `Record test run` transaction, because SQLAlchemy may insert the defect before the result in the same commit. Recommend keeping this as an application rule and documenting it. |

### DEF-003: Defect dates and status can contradict each other

| Field | Detail |
|---|---|
| Found in | Sprint 3 (#20) |
| Test IDs | DB-090, DB-093 |
| Severity | Minor |
| Responsible owner | Syed Aziz (schema) with Faheel |
| Status | Fixed and verified December 6, 2026 (triggers and CHECK constraints now loaded by Docker and the test reset) |
| Steps to reproduce | 1. `INSERT INTO defects (...,status_id,reported_date,resolved_date) VALUES (...,15,'2026-11-10','2026-11-01')` (resolved before reported). 2. `INSERT INTO defects (...,status_id) VALUES (...,16)` with no closed date (status Closed). |
| Expected result | Both rejected: dates must be in order and a Closed defect must have a closed date. |
| Actual result | Both accepted. |
| Retest | With the proposed script applied, DB-090 passes (CHECK constraint, error 3819) and DB-093 passes (trigger, error 1644). All other suites still pass. |

### DEF-004: No views or stored procedures exist, although the proposal lists them (Sprint 3 deliverables and advanced operations)

| Field | Detail |
|---|---|
| Found in | Sprint 3 (#20), confirmed in Sprint 5 (#29) |
| Test IDs | DB-091, DB-092 |
| Severity | Major |
| Responsible owner | Faheel (issues #16 and #28) |
| Status | Fixed and verified December 6, 2026: views vw_execution_history, vw_failed_tests, vw_unresolved_defects, vw_project_status_summary added (DB-092 passes) |
| Steps to reproduce | 1. Query `information_schema.routines` (type PROCEDURE) and `information_schema.views` for `automated_test_tracking`. |
| Expected result | At least one stored procedure and one view (AC-17). The proposal's Sprint 3 activities include 'stored procedures', and its Technology section lists 'joins, aggregate queries, views, stored procedures, transactions'. |
| Actual result | 0 stored procedures, 0 views. The six reports are built with SQLAlchemy queries instead; the Sprint 5 notes say they will call views/procedures if the database team adds them. |
| Retest | Cannot be retested until the objects exist. Suggested first candidates: a view for each of the six reports and a procedure for `Record test run`. `tests/test_reports.py` already compares report numbers, so it will show whether results stay the same. |

### DEF-005: Project documents and the schema file still say Draft or Pending

| Field | Detail |
|---|---|
| Found in | Sprint 5 (#29) |
| Test IDs | Document review |
| Severity | Minor |
| Responsible owner | Ahmed Adekoya (issues #10 and #15) and Syed Aziz (issue #9) |
| Status | Open |
| Steps to reproduce | 1. Open `database/draft_schema.sql` header, `docs/reports/Sprint_3_Report_Requirements_and_Progress.md` and the approval table in `docs/design/Sprint_2_Design_Package.md`. |
| Expected result | After Sprint 5 the schema is approved, the report requirements are final (the six reports are built) and approvals are recorded. |
| Actual result | The schema header says 'Draft... Not the approved schema', the report requirements say 'Status: Draft', and every design approval is 'Pending'. GitHub issues #1 to #32 (except #5) are still open although work is committed. |
| Retest | Open until the owners update them. |

## Observations (not defects)

Things found while testing that no requirement asks for, recorded so the team can decide.

| ID | Observation | Detail | Suggested owner |
|---|---|---|---|
| OBS-1 | No sign-in lockout or rate limit | 15 wrong passwords in a row for one account, then the correct password still signs in immediately. Not required by the proposal; recommended for production. | Kendrick Kwiwongbaye |
| OBS-2 | No browser security headers | The pages send no `X-Frame-Options`, `Content-Security-Policy`, `X-Content-Type-Options` or `Referrer-Policy`, and the `Server` header names the Werkzeug and Python versions. This is the Flask development server; set the headers and use a production server before any online deployment. | Kendrick Kwiwongbaye |
| OBS-3 | Testers are not limited to the projects they belong to | A Tester who is not on a project's team (talvarez on project 3) can still see and run that project's test cases. The proposal limits actions by *role*, so this matches it; decide whether team membership should also limit access. | Ahmed Adekoya and Syed Aziz |
| OBS-4 | Only the current defect status is kept | A reopened defect loses its earlier resolved date, so the history of status changes cannot be reported. Optional `defect_history` table (see the normalization review, R4). | Syed Aziz |
| OBS-5 | Password rules are length only | Passwords need 8 characters but no mix of character types. Acceptable for a course project. | Kendrick Kwiwongbaye |
