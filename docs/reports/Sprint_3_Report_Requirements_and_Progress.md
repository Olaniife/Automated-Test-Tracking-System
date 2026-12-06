# Sprint 3 Report Requirements and Implementation Progress

Status: Draft

This document defines the proposed purpose, required fields, and filters for each report. Syed Aziz and Kendrick Kwiwongbaye will confirm that the database and application can provide the listed information.

## Proposed Database Reports

| Report | Purpose | Required fields | Proposed filters |
|---|---|---|---|
| Failed Test Executions | Show which test runs failed and what happened. | Project, case code, test case title, execution date, environment, tester, result status, actual result | Project, test case, environment, tester, date range. Results are limited to Failed. |
| Unresolved Defects | Show defects that still need investigation or follow-up. | Defect ID, title, project, case code, severity, priority, defect status, assigned developer, reported date | Project, severity, priority, status, assigned developer, reported date range |
| Repeated Test Failures | Find test cases that failed at least twice within the selected period. | Project, case code, test case title, failed execution count, most recent failure date | Project, environment, execution date range |
| Test Execution History | Show past runs of a test case, including runs with no recorded result yet. | Execution ID, project, case code, test case title, execution date, environment, tester, result status if recorded, actual result if recorded | Project, test case, environment, tester, result status, date range |
| Test Results by Environment | Compare recorded outcomes across testing environments. | Environment, total recorded results, counts of Passed, Failed, Blocked, and Skipped | Project, environment, execution date range |
| Overall Project Testing Status | Summarize test coverage, results, and outstanding defects for each project. | Project, total test cases, distinct test cases executed, total executions, result counts by status, unresolved defect count | Project, execution date range. Unresolved defect count reflects current status. |

## Sprint 3 Implementation Progress

Board snapshot — December 6, 2026

| Issue | Assignment | Board status |
|---|---|---|
| #15 | Define required database reports and track Sprint 3 implementation progress | In Progress |
| #16 | Implement MySQL tables, constraints, indexes, queries, and stored procedures | Completed |
| #17 | Build Flask models and establish the MySQL database connection | Review |
| #18 | Create initial HTML, CSS, and Bootstrap templates and forms | Ready / To Do |
| #19 | Document database tables, relationships, constraints, and supported operations | Review |
| #20 | Populate database tables with sample data and test CRUD operations | Completed |

Report fields and filters still need confirmation from Syed Aziz and Kendrick Kwiwongbaye. The board shows #17 and #19 awaiting review and #18 still in Ready / To Do.
