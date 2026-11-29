# Sprint 1: Acceptance Criteria, Test Scenarios and Sample-Data Requirements

## Project Information

**Project:** Automated Test Tracking System  
**Course:** CSCI 695: Advanced Database Systems  
**Sprint:** Sprint 1: Requirements and Planning  
**GitHub Issue:** #6: Prepare acceptance criteria, test scenarios, and sample-data requirements  
**Owner:** Abhishek Adile  
**Reviewer:** Syed Aziz  
**Status:** Submitted for group review  
**Based on:** the [Project Proposal](../Project_Proposal.pdf) (functions I to X, objectives I to VIII, user roles), the [Sprint 1 Requirements Package](Sprint_1_Requirements_Package.md), and the permissions matrix in the [Sprint 1 Backend Setup Plan](Sprint_1_Backend_Setup_Plan.md)

The document was first due on September 18, 2026. It has since been checked against the system as built, so every criterion below carries the ID of the automated test that proves it (Section 7). Where a criterion is not met today, the trace shows it and links to the defect.

## 1. How the group decides that a function "works"

A function is **accepted** when all of these are true:

1. Every acceptance criterion (AC) for that function has at least one test scenario, and each scenario's **actual result matches its expected result**.
2. The result is visible both **on the screen** and **in MySQL** (the tester checks the database row, not just the page).
3. Invalid input and unauthorized actions are **rejected with a clear message** and **leave the database unchanged**.
4. No open defect of severity **Critical** or **Major** remains against the function. Minor and Trivial defects may remain if they are logged and agreed with the reviewer.
5. The reviewer has read the test evidence and approved it on the GitHub issue.

## 2. Acceptance criteria

Roles: **ADM** Administrator, **MGR** Test Manager, **TST** Tester, **DEV** Developer.

| ID | Function (proposal) | Acceptance criterion |
|---|---|---|
| AC-01 | Sign in | A user with a valid username or email and password signs in and reaches the dashboard. A wrong password, unknown user, or deactivated account is refused with a message that does not reveal which accounts exist. |
| AC-02 | Sign in | Every page except the sign-in page requires a signed-in user. Signing out ends the session. |
| AC-03 | Role-based access | Each role can perform only the actions the permissions matrix gives it. A blocked action shows a 403 page and changes nothing. Buttons for blocked actions are not shown. |
| AC-04 | I. User management | An ADM can create, view, edit, deactivate, reactivate users and assign roles. Usernames and emails are unique. Passwords are stored only as hashes. A deactivated user cannot sign in. Users are never deleted, so history is kept. |
| AC-05 | II. Project management | An ADM or MGR can create, view, edit and delete projects and manage team members. Name and start date are required, the end date cannot precede the start date, names are unique. A project with test cases cannot be deleted. |
| AC-06 | III. Test-case management | A TST or ADM can create, view, edit and remove test cases with description, expected result, priority, status and project. The test-case ID is unique within its project. A test case that has executions is marked Inactive instead of deleted. |
| AC-07 | IV. Test-environment management | An ADM can add, edit, deactivate and delete environments. Names are unique. An environment used by an execution cannot be deleted. Everyone can view environments. |
| AC-08 | V. Test-execution tracking | A TST or ADM can record an execution (test case, environment, date, notes). Only Active test cases and Active environments can be chosen. A future date is refused. The tester is recorded automatically. |
| AC-09 | VI. Test-result management | A result (Passed, Failed, Blocked, Skipped) with the actual outcome can be recorded for an execution. Earlier results are never overwritten: a second run is a new execution. |
| AC-10 | VII. Defect management | A defect can be created only from a Failed execution. A MGR or ADM assigns it to an active Developer. The assigned Developer (or ADM) moves it to In Progress or Resolved, and must give a corrective action to resolve it. Only the ADM closes or reopens it. A Closed defect cannot be reassigned. |
| AC-11 | VIII. Search and filtering | Search finds projects, test cases, executions and defects by words and by filters (project, test case, status, environment, assigned user, severity, date range). Results equal what a hand-written SQL query returns. |
| AC-12 | IX. Reporting | The six reports (Failed Test Executions, Unresolved Defects, Repeated Test Failures, Test Execution History, Test Results by Environment, Overall Project Testing Status) show figures that equal hand-written SQL. ADM and MGR can download CSV. |
| AC-13 | Predefined transactions | "Record test run", "Retest fix" and "Hand over defects" save all related records together or none at all. |
| AC-14 | Data integrity | The database itself (not only the forms) rejects duplicate keys, missing required values, invalid foreign keys, invalid severities, end dates before start dates, and deletes that would orphan history. |
| AC-15 | Data integrity | The database rejects a status of the wrong kind (for example, a Passed status on a project) and defects that contradict their own dates. |
| AC-16 | Normalization | The schema is in Third Normal Form. |
| AC-17 | Advanced database operations | The database provides joins, aggregate queries, **views and stored procedures**, and transactions (proposal, Technology section). |
| AC-18 | Sample data | Every table contains realistic fictional data with valid relationships, and the demonstration can show basic and advanced operations through the GUI (objective VIII). |
| AC-19 | Usability | Required fields, formats and rules are validated with a message next to the field. Success and error messages are shown after every action. Unknown pages show a friendly 404 page. |
| AC-20 | Security | Forms carry CSRF protection, user text is HTML-escaped, redirects stay on the site, exported spreadsheets cannot run formulas. |

## 3. Test scenarios: create, view, update, delete (CRUD)

Each scenario is repeated for the entities named. **Expected result** is what must be true on the screen *and* in MySQL.

| ID | Scenario | Steps | Expected result |
|---|---|---|---|
| TS-C1 | Create (valid) | Sign in as the permitted role. Open "New …". Fill every required field with valid data. Save. | Redirected to the new record. One new row exists with the entered values, the creator set automatically, and defaults applied (`is_active = TRUE`, `created_at` set). |
| TS-C2 | Create (missing required field) | Leave a required field blank. Save. | The form is shown again with "This field is required." beside the field. No row is added. |
| TS-C3 | Create (duplicate) | Use a name/code/username/email that already exists. Save. | A clear "already exists" message. No second row. |
| TS-C4 | Create (invalid value) | Too long text, bad date, end before start, non-existent choice, bad email. | Validation message. No row added. |
| TS-C5 | Create (not permitted) | Try the same action as a role without permission. | 403. No row added. |
| TS-R1 | View a record | Open the list, then the detail page. | Fields shown equal the database row. Related records (for example a test case's executions) are listed. |
| TS-R2 | Filter and search | Apply each filter, alone and combined. | Every row shown matches every filter. The count equals the SQL count. |
| TS-R3 | View unknown record | Open an id that does not exist. | Friendly 404 page, no error trace. |
| TS-U1 | Update (valid) | Edit a record. Change fields. Save. | Redirect. The row has the new values. `updated_at` changes where the table has it. |
| TS-U2 | Update (invalid) | Enter an invalid or duplicate value. | Message shown. The row is unchanged. |
| TS-U3 | Update a locked record | Try to edit an execution that already has a result. | Refused with an explanation. The row is unchanged (history is protected). |
| TS-D1 | Delete (allowed) | Delete a record nothing refers to. | The row (and any cascade-owned rows, such as team assignments) is gone. |
| TS-D2 | Delete (blocked by history) | Delete a record that others refer to (a project with test cases, an environment used by executions, an execution with a defect). | Refused with a message. All rows remain. |
| TS-D3 | Delete a record with history that must be kept | Delete a test case that has executions. | It becomes Inactive. Its executions remain. |
| TS-T1 | Transaction succeeds | Record a failed run with a defect. | Execution, result and defect are all saved, linked, and reported by the right user. |
| TS-T2 | Transaction fails part-way | Submit a run whose defect part is invalid. | Nothing is saved: not the execution, not the result. |
| TS-L1 | Defect life cycle | Create, assign, work, resolve, retest, close. | Status, assignee and dates follow the rules in AC-10 at every step. |
| TS-P1 | Permissions | Open every protected page as every role. | 200 for permitted roles, 403 for the others. |

## 4. Entity-specific scenarios

| Entity | Extra scenarios to run |
|---|---|
| User | Sign in by email; deactivated user refused; cannot deactivate yourself; cannot remove your own Administrator role; password confirmation must match; password at least 8 characters. |
| Project | Add and remove team members; the same member cannot be added twice; a deactivated user cannot be added. |
| Test case | The same ID may be used in two different projects; ID allows only letters, numbers, dot, dash, underscore. |
| Execution | An Inactive test case or retired environment is refused; a pending execution can receive its result later. |
| Defect | Cannot be created from a Passed execution; cannot be assigned to a Tester or a deactivated Developer; resolving needs a corrective action; a Developer cannot close. |
| Reports | Each report with no filter, each filter, combined filters, invalid dates, CSV download, more than 1,000 rows. |

## 5. Expected results for important system operations

| Operation | Expected result |
|---|---|
| Sign in with correct data | Redirect to dashboard, welcome message. |
| Sign in with wrong data | Same generic message for wrong password and unknown user. |
| Save a valid form | Redirect plus a green success message naming the record. |
| Save an invalid form | Same page, red message beside each bad field, nothing saved. |
| Blocked action | 403 page, nothing changed. |
| Record test run (Passed) | +1 execution, +1 result, no defect. |
| Record test run (Failed with defect) | +1 execution, +1 result, +1 Open defect, all saved together. |
| Retest passes | New execution and result; defect becomes Closed with a closed date. |
| Retest fails | New execution and result; defect becomes Reopened and its resolved date is cleared. |
| Hand over defects | All unresolved defects of the Developer become Assigned to the new Developer; resolved and closed ones stay. |
| Report | Figures equal SQL; pass rate = Passed / runs that have a result, one decimal. |
| Search | Counts equal SQL; each filter applies only to the record types it describes. |
| Database rejects bad data | A MySQL error is turned into a readable message; no partial data is left. |

## 6. Sample-data requirements for every table

Use **fictional** names only. Load in this order so foreign keys are valid: lookups, `users`, `test_environments`, `projects`, `project_assignments`, `test_cases`, `test_executions`, `test_results`, `defects`. The script is `database/sample_data.sql` (generated by `scripts/generate_sample_data.py`); every account's demo password is `Sample#2026`.

| Table | Rows needed (minimum) | Variety that must be present | Rows in the delivered sample data |
|---|---|---|---|
| `roles` | 4 | Administrator, Test Manager, Tester, Developer | 4 (loaded by the schema script) |
| `priorities` | 4 | Low, Medium, High, Critical | 4 (schema script) |
| `statuses` | 17 | 4 project, 3 test-case, 4 result, 6 defect | 17 (schema script) |
| `users` | 8 | At least 1 Administrator, 2 Test Managers, 3 Testers, 3 Developers; at least 1 **deactivated** Tester and 1 deactivated Developer | 11 |
| `test_environments` | 5 | Windows, macOS, Linux, Android; several browsers; at least 1 **retired** environment | 6 |
| `projects` | 3 | Statuses Active, Completed and Planned; one with an end date | 4 |
| `project_assignments` | 10 | Every project has a team; some users are in two projects with different responsibilities | 13 |
| `test_cases` | 15 | Every priority; Draft, Active and Inactive; two projects sharing no codes, so one code in two projects can be tested | 19 |
| `test_executions` | 30 | Every environment used; several runs of the same case; runs on different days; at least 1 **without a result yet** | 40 |
| `test_results` | 25 | All four results; a test case that failed 3 times; a case that failed and then passed after a fix | 39 |
| `defects` | 8 | All six defect statuses; all four severities; assigned and unassigned; reopened; some with and some without corrective action | 10 |

## 7. Defect-recording format

Every defect is recorded in the [defect log](../testing/Defect_Log.md) with these fields.

| Field | Meaning |
|---|---|
| Defect ID | `DEF-001`, `DEF-002`, … |
| Title | One-line summary. |
| Found in | Sprint, build or commit, and the test case ID that found it. |
| Severity | Critical (data loss, security hole, system unusable) / Major (a required function fails or wrong data is saved, no workaround) / Minor (wrong behavior with a workaround, or a cosmetic or rule gap) / Trivial. |
| Steps to reproduce | Numbered steps that anyone can repeat. |
| Expected result | What should happen (cite the acceptance criterion). |
| Actual result | What did happen (error text, row counts). |
| Evidence | Test ID, CSV row, or screenshot file. |
| Responsible owner | The team member who owns the failing part. |
| Status | Open → Assigned → In Progress → Resolved → (Retest) → Closed, or Reopened. |
| Retest | Date and outcome after the fix. |

Test-result format (used in every test report): **Test ID, Area, Title, Steps, Expected result, Actual result, Status (Pass/Fail)**.

## 8. Traceability: which test proves each criterion today

The suites are in [`docs/testing/`](../testing/). "FT" functional tests, "ST" system tests, "DB" database tests, "PT" the existing 404 pytest tests.

| Criterion | Evidence | Result |
|---|---|---|
| AC-01, AC-02 | FT-001 to FT-018 | Pass |
| AC-03 | FT-019 to FT-051 | Pass |
| AC-04 | FT-116 to FT-131 | Pass |
| AC-05 | FT-052 to FT-067 | Pass |
| AC-06 | FT-068 to FT-078 | Pass |
| AC-07 | FT-079 to FT-085 | Pass |
| AC-08, AC-09 | FT-086 to FT-099 | Pass |
| AC-10 | FT-100 to FT-115; ST-001 to ST-004 | Pass |
| AC-11 | ST-035 to ST-053 | Pass |
| AC-12 | ST-018 to ST-034 | Pass |
| AC-13 | ST-005 to ST-017 | Pass |
| AC-14 | DB-048 to DB-085 | Pass |
| AC-15 | DB-086, DB-087, DB-088, DB-090, DB-093 | **Fail**: DEF-001 and DEF-003 |
| AC-16 | [Normalization review](../design/Sprint_2_Data_Dictionary_and_Normalization_Review.md) | Pass |
| AC-17 | DB-091, DB-092 | **Fail**: DEF-004 (no stored procedures or views yet; owner Faheel, issues #16 and #28) |
| AC-18 | DB-001 to DB-026 | Pass |
| AC-19 | Validation tests FT-052 to FT-131, robustness FT-132 to FT-141 | Pass |
| AC-20 | FT-013, FT-016, FT-017, FT-059, ST-033 | Pass |

The ID ranges are the ones in the saved result files. See the [Sprint 3](../testing/Sprint_3_Sample_Data_and_CRUD_Test_Results.md), [Sprint 4](../testing/Sprint_4_Functional_Test_Results.md) and [Sprint 5](../testing/Sprint_5_System_Test_Report.md) reports.
