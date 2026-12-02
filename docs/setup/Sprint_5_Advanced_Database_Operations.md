# Sprint 5: Advanced Database Operations

**Project:** Automated Test Tracking System
**Sprint:** Sprint 5
**GitHub Issue:** #28
**Owner:** Syed Aziz
**Reviewer:** Abhishek Adile
**Status:** Submitted for review

## 1. Implemented Operations

The MySQL implementation includes:

- Indexes for project, test-case, execution, result, and defect lookup columns.
- Stored procedures for project summaries, failed executions, unresolved defects, and environment deactivation.
- Views for project execution summaries and failed executions.
- Application transactions for execution/result/defect recording, retesting, and defect handover.
- COMMIT and ROLLBACK behavior through SQLAlchemy and the application save helper.
- Database constraints and proposed integrity triggers for status categories and defect dates.

## 2. Stored Procedures and Views

| Object | Purpose |
|---|---|
| `sp_get_project_summary` | Returns project totals and result counts |
| `sp_get_failed_executions` | Lists failed executions for a project |
| `sp_get_unresolved_defects` | Lists unresolved defects with priority and assignment details |
| `sp_deactivate_environment` | Deactivates an environment |
| `vw_project_execution_summary` | Supplies project execution totals |
| `vw_failed_executions` | Supplies failed-execution details and defect counts |

## 3. Transactions

`app/services/transactions.py` keeps each predefined workflow in one SQLAlchemy transaction:

- Record test run: execution, result, and optional defect.
- Retest fix: execution, result, and defect status/dates.
- Hand over defects: assignee/status updates and optional account deactivation.

The route or service adds all changes to the database session. `commit_changes()` commits only when every change succeeds. A database rejection rolls the session back, leaving no partial execution, result, or defect.

## 4. Integrity Verification

- Foreign keys preserve relationships and prevent orphan or unsafe deletes.
- Unique constraints prevent duplicate emails, usernames, project names, case codes, and results.
- CHECK constraints reject invalid severity and project date values.
- The proposed integrity script in `database/proposed_integrity_fixes.sql` validates status categories and defect dates at the database level.
- The Docker database mounts the integrity script after the schema.
- The transaction tests confirm that a rejected defect severity saves no execution or result.

## 5. Test Evidence

Automated coverage includes:

- Successful and failed test runs.
- Passing and failing retests.
- Defect handover and account deactivation.
- Rollback after a MySQL constraint rejects part of a transaction.
- Stored procedures and views.
- Existing Sprint 5 system, search, report, and transaction test suites.

Run the database operations and transaction suites with Docker:

```text
docker compose run --rm tests pytest -q tests/test_database_operations.py tests/test_transactions.py
```
