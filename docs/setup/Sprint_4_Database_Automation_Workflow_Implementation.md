# Sprint 4: Database and Automation Workflow Implementation

**Project:** Automated Test Tracking System
**Sprint:** Sprint 4
**GitHub Issue:** #23
**Owner:** Syed Aziz
**Reviewer:** Kendrick Kwiwongbaye
**Status:** Submitted for review

## 1. Scope

This document records the database support and application integration completed for automated test execution tracking. The application does not execute test runners. It records executions and results produced outside the system.

## 2. Implemented Workflow

1. A project contains test cases.
2. A tester starts an execution for a test case and environment.
3. The application records the tester, execution date, configuration notes, and environment.
4. The application records one result for the execution.
5. Failed results can be linked to a defect.
6. Project, test-case, execution, result, and defect relationships remain consistent through MySQL foreign keys.
7. Dashboard totals and reports read the stored data from MySQL.

## 3. Database Functions

| Area | Implementation |
|---|---|
| Projects | `projects`, project assignments, and status relationships |
| Test cases | `test_cases` with project, priority, status, creator, and unique project case code |
| Executions | `test_executions` with test case, environment, tester, date, and notes |
| Results | `test_results` with one unique result per execution and a result status |
| Environments | `test_environments` with active-state tracking |
| Defects | `defects` with execution, severity, priority, status, reporter, assignee, and resolution dates |
| Relationships | Foreign keys prevent orphan records and block deletion of records with history |
| Transactions | Flask-SQLAlchemy commits related execution, result, and defect writes together |

## 4. Application Integration

- `app/routes/executions.py` creates executions and records results.
- `app/routes/defects.py` creates and updates defects from the testing workflow.
- `app/routes/dashboard.py` calculates execution and defect totals.
- `app/models/execution.py` and `app/models/defect.py` map the database relationships.
- `app/utils/saving.py` commits changes and converts database errors into clear application messages.
- `app/utils/permissions.py` restricts recording and management actions to authorized roles.

## 5. Verification

| Evidence | Result |
|---|---|
| Database model and constraint tests | Passed |
| Execution CRUD and result tests | Passed |
| Defect creation and update tests | Passed |
| Project, test-case, execution, and result relationships | Verified in MySQL |
| Invalid and blocked database writes | Rejected or handled without a partial state |
| Complete Sprint 4 suite | 262 automated tests passed on MySQL 8.0.46 |

Test evidence is maintained in:

- [Sprint 3 Backend Setup and Test Results](Sprint_3_Backend_Setup_and_Test_Results.md)
- [Sprint 4 Functional Test Results](../testing/Sprint_4_Functional_Test_Results.md)
- [Sprint 5 System Test Report](../testing/Sprint_5_System_Test_Report.md)

## 6. Workflow Notes

- Test executions are recorded manually through Flask after an external runner has completed.
- One execution has at most one result.
- A result status must use a `RESULT` status lookup.
- A defect is associated with an execution and can be assigned to a developer.
- Failed writes roll back the database transaction rather than leaving partial execution data.

## 7. Checklist

- [x] Reviewed the automation workflow and approved database schema.
- [x] Supported project, test-case, execution, result, environment, and defect database functions.
- [x] Implemented recording and tracking of automated execution results.
- [x] Verified database relationships and basic constraints.
- [x] Coordinated Flask routes, models, and MySQL connectivity.
- [x] Tested database functions with sample data.
- [x] Saved implementation and testing evidence in the repository.
- [ ] Kendrick Kwiwongbaye review and approval recorded on GitHub.
