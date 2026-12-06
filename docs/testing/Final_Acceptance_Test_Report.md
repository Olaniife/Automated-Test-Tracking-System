# Final Regression and Acceptance Test Report

**Project:** Automated Test Tracking System  |  **Course:** CSCI 695
**GitHub Issue:** #45  |  **Owner:** Abhishek Adile  |  **Reviewer:** Syed Aziz
**Sprint:** Sprint 6  |  **Test date:** December 6, 2026
**Build tested:** branch `abhishek/testing-and-docs`, based on commit `c29fcef` (main line at the time of testing)
**Environment:** Docker Compose stack: Flask app on http://localhost:5000, MySQL 8.0.46 (`mysql:8.0`), sample data from `scripts/generate_sample_data.py`

> Confirmation with Syed on the exact build and sample data is still open: this report used the Docker build and sample data in the repository. Syed's review is the last step before closing the issue.

## 1. Summary

| Suite | Tests | Pass | Fail | Not run |
|---|---|---|---|---|
| Functional (GUI over HTTP, checked in MySQL), `qa/functional_tests.py` | 141 | 141 | 0 | 0 |
| System: integration, transactions, reports, search, performance, `qa/system_tests.py` | 60 | 60 | 0 | 0 |
| Developers' pytest suite, run in Docker | 407 | 407 | 0 | 0 |
| Database operations and constraints, `qa/db_tests.py` | 93 | 86 | 7 | 0 |

Regression result: every feature that passed in Sprint 4 and Sprint 5 still passes on the final build. The pytest suite grew from 404 to 407 tests, all passing. All 7 failures are database-design gaps already logged as DEF-001 to DEF-004. **No new defect was found and none is in the GUI or application code.**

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
| Stored procedures | DB-091 (3 found) | Pass |
| Database views | DB-092 (0 found) | **Fail** (DEF-004) |
| Database enforces status category, defect/execution and date rules | DB-086 to DB-090, DB-093 | **Fail** (DEF-001 to DEF-003) |

## 3. Unresolved defects

Full details are in the [Defect Log](Defect_Log.md).

| ID | Failing tests | Severity | Owner | State on December 6 |
|---|---|---|---|---|
| DEF-001 wrong-category status accepted | DB-086, DB-087, DB-088 | Major | Syed Aziz, Faheel | Open. Fix verified in `DB_Test_Results_with_proposed_fixes.csv` (these now pass), not yet applied |
| DEF-002 defect on a non-failed execution | DB-089 | Minor | Syed Aziz, Kendrick | Open. Decision needed. The application already refuses it (FT-101) |
| DEF-003 contradictory defect dates | DB-090, DB-093 | Minor | Syed Aziz, Faheel | Open. Fix verified, not yet applied |
| DEF-004 no views | DB-092 | Major | Faheel | Partly resolved. 3 stored procedures now exist (DB-091 passes). Views are still missing |

None of these makes the application unusable. The GUI blocks each invalid case, and a database-level guard is missing only for direct SQL access. Retest of the proposed fixes: DB-086 to DB-088, DB-090 and DB-093 pass with them applied. DB-089 and DB-092 still fail with them applied.

## 4. Not run

Nothing was skipped. Manual cross-browser and accessibility checks were out of scope. Testing used an HTTP client and direct SQL, plus the 23 screenshots from Sprint 4.

## 5. Evidence

- Result files: [Functional](Functional_Test_Results.csv), [System](System_Test_Results.csv), [Database](DB_Test_Results.csv), [Database with proposed fixes](DB_Test_Results_with_proposed_fixes.csv)
- Earlier reports: [Sprint 4](Sprint_4_Functional_Test_Results.md), [Sprint 5](Sprint_5_System_Test_Report.md)
- Screenshots: [screenshots](screenshots/)
- Re-run: `uv run python -m qa.functional_tests`, `qa.system_tests`, `qa.db_tests`; pytest: `docker exec <app container> python -m pytest -q`

## 6. Sign-off

Prepared by Abhishek Adile, December 6, 2026. Reviewer: Syed Aziz (pending). Results for the final report are to be shared with Luma Fisher.
