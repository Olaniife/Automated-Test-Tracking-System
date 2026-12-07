# Technical Demonstration Steps

**Project:** Automated Test Tracking System (CSCI 695). Covers issues #41 and #42.

## 1. Set up (about 3 minutes)

| Step | Command | Expected result |
|---|---|---|
| 1 | `docker compose up -d --build db app` | `db` shows healthy; the schema (tables, 3 procedures, 4 views, integrity triggers) is loaded automatically |
| 2 | `docker compose exec -T db sh -c 'mysql -uroot -p"$MYSQL_ROOT_PASSWORD" automated_test_tracking' < database/sample_data.sql` | Sample data loaded (4 projects, 19 test cases, 43 executions, 5 defects) |
| 3 | Open http://localhost:5000 | Sign-in page |

Every sample account has the password `Sample#2026`. Accounts: `nrahman` (Administrator), `mwebb` (Test Manager), `pnair` (Tester), `cwei` (Developer).

## 2. Main workflow: test case to recorded result to review

| # | Who | Action | Expected result |
|---|---|---|---|
| 1 | `pnair` | Sign in, open **Test Cases**, open any test case | Detail page shows steps, expected result, priority and past executions |
| 2 | `pnair` | Select **Record test run**, choose an environment, set the result **Failed**, enter the actual result, tick **create a defect**, fill the title and severity | One save creates the execution, the result and the defect, or none of them if anything is invalid |
| 3 | `pnair` | Submit an empty form | Red validation messages appear and nothing is saved |
| 4 | `mwebb` | Open the new defect, **Assign** it to `cwei` | Status becomes Assigned and the assigned date is stamped |
| 5 | `cwei` | Open the defect, set **In Progress**, then **Resolved** with a corrective action | Resolving without a corrective action is refused |
| 6 | `pnair` | Open the defect, **Retest** with result Passed | Defect becomes Closed; the retest execution is kept |
| 7 | any role | **Executions**: filter by project and result | Execution history lists the run with its result |
| 8 | any role | **Reports**, open **Failed tests**, then **Export CSV** | Report numbers match the database; CSV downloads as `failed-tests-<date>.csv` |
| 9 | any role | Search for `password` | Matches grouped by projects, test cases, executions, defects |
| 10 | `pnair` | Open `/users/` | Access refused (403), because only Administrators manage users |

## 3. Database talking points

- Run `SELECT * FROM vw_failed_tests;` and `CALL sp_get_project_summary(1);` in `mysql` to show the views and procedures.
- `INSERT INTO projects (project_name,start_date,status_id,created_by) VALUES ('x','2026-11-01',9,1);` is rejected by a trigger (a Failed status cannot be used on a project).
- A failed save leaves nothing behind (ST-058).

## 4. Known limitations to state

- A defect can only be linked to a Failed execution. The application enforces this (FT-101) and so does the database (DEF-002, triggers; DB-089 and DB-094 to DB-097).
- No sign-in lockout and no security headers (Sprint 4 observation).
- Tests used an HTTP client and SQL, not manual cross-browser checks.
