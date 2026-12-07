# Final Regression and Acceptance Test Report

**Project:** Automated Test Tracking System  |  **Course:** CSCI 695
**GitHub Issue:** #45  |  **Owner:** Abhishek Adile  |  **Reviewer:** Syed Aziz
**Sprint:** Sprint 6  |  **Test date:** December 6, 2026
**Build tested:** `main` after PR #47, plus the schema changes in the pull request that carries this report
**Environment:** Docker Compose stack: Flask app on http://localhost:5000, MySQL 8.0.46 (`mysql:8.0`), sample data from `scripts/generate_sample_data.py`

> Confirmation with Syed on the exact build and sample data is still open: this report used the Docker build and sample data in the repository. Syed's review is the last step before closing the issue.

## 1. Summary

| Suite | Tests | Pass | Fail | Not run |
|---|---|---|---|---|
| Functional (GUI over HTTP, checked in MySQL), `qa/functional_tests.py` | 141 | 141 | 0 | 0 |
| System: integration, transactions, reports, search, performance, `qa/system_tests.py` | 60 | 60 | 0 | 0 |
| Developers' pytest suite, run in Docker (image rebuilt from this build) | 417 | 417 | 0 | 0 |
| Database operations and constraints, `qa/db_tests.py` | 97 | 97 | 0 | 0 |

Regression result: every feature that passed in Sprint 4 and Sprint 5 still passes on the final build. The 417 pytest tests all pass. The final build adds four database views and applies the integrity triggers and checks, which fixes DEF-001, DEF-002, DEF-003 and DEF-004. Database tests DB-094 to DB-097 cover the defect-to-failed-execution rule. **No new defect was found and none is in the GUI or application code.**

## 2. Requirements acceptance

| Requirement | Evidence | Result |
|---|---|---|
| Sign in, role-based access (Administrator, Test Manager, Tester, Developer) | FT auth/permission tests, ST-034, screenshots 01-03, 19-21 | Pass |
| Manage projects, test cases, environments, users | FT CRUD and validation tests, DB-001 onward | Pass |
| **Record a test result** (execution with Pass/Fail, optional defect, all-or-nothing) | ST-001, ST-005 to ST-017 (transactions), screenshot 09 | Pass |
| **View execution history** with filters | ST-028 (combined filters), executions list, screenshot 08 | Pass |
| Defect lifecycle: create, assign, work, resolve, retest, close, reopen | ST-001 to ST-003, FT-100 to FT-114 | Pass |
| **Generate reports** (six reports, CSV export, filters, validation) | ST-018 to ST-034, screenshots 15-18; figures equal hand-written SQL | Pass |
| Search and filters | ST-035 to ST-053 (counts equal SQL) | Pass |
| Validation messages, 404 page, CSV formula-injection protection | FT-137 to FT-141, ST-031, ST-033 | Pass |
| Performance with 1,200+ executions | ST-059, ST-060 | Pass |
| Stored procedures and views | DB-091 (3 procedures), DB-092 (4 views) | Pass |
| Database enforces status category and date rules | DB-086 to DB-088, DB-090, DB-093 | Pass |
| Database refuses a defect on a non-failed execution, moving a defect to one, changing or deleting the result of an execution that has defects | DB-089, DB-094 to DB-097 | Pass |

## 3. Defects

Full details are in the [Defect Log](Defect_Log.md).

| ID | Tests | Severity | State on December 6 |
|---|---|---|---|
| DEF-001 wrong-category status accepted | DB-086 to DB-088 | Major | **Fixed and verified**: triggers in `database/proposed_integrity_fixes.sql` are loaded by Docker and by the test reset |
| DEF-003 contradictory defect dates | DB-090, DB-093 | Minor | **Fixed and verified** (CHECK constraints and triggers) |
| DEF-004 no views or procedures | DB-091, DB-092 | Major | **Fixed and verified**: 3 stored procedures and 4 views (`vw_execution_history`, `vw_failed_tests`, `vw_unresolved_defects`, `vw_project_status_summary`) |
| DEF-002 defect on a non-failed execution | DB-089 | Minor | **Fixed and verified**: triggers on `defects` and `test_results` enforce it. "Record test run" flushes the execution and result before the defect, so it stays one transaction that rolls back as a whole |
| DEF-005 documents still say Draft or Pending | n/a | Minor | Open: document owners |

## 4. Not run

Nothing was skipped. Manual cross-browser and accessibility checks were out of scope. Testing used an HTTP client and direct SQL, plus the 23 screenshots from Sprint 4.

## 5. Evidence

- Result files: [Functional](Functional_Test_Results.csv), [System](System_Test_Results.csv), [Database](DB_Test_Results.csv), [Database with proposed fixes](DB_Test_Results_with_proposed_fixes.csv)
- Earlier reports: [Sprint 4](Sprint_4_Functional_Test_Results.md), [Sprint 5](Sprint_5_System_Test_Report.md)
- Screenshots: [screenshots](screenshots/)
- Re-run: `uv run python -m qa.functional_tests`, `qa.system_tests`, `qa.db_tests`; pytest: `docker exec <app container> python -m pytest -q`

## 6. Sign-off

Prepared by Abhishek Adile, December 6, 2026. Reviewer: Syed Aziz (pending). Results for the final report are to be shared with Luma Fisher.
