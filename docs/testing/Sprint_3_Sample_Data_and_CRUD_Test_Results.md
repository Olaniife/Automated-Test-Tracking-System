# Sprint 3: Sample Data and CRUD Test Results

## Project Information

**Project:** Automated Test Tracking System
**Course:** CSCI 695: Advanced Database Systems
**Sprint:** Sprint 3: Database Implementation
**GitHub Issue:** #20: Populate database tables with sample data and test CRUD operations
**Owner:** Abhishek Adile
**Reviewer:** Syed Aziz
**Status:** Submitted for review
**Test date:** November 28, 2026
**Environment:** MySQL 8.0.46 (Docker `mysql:8.0`), Python 3.13 in Docker, Flask 3.1.3, Flask-SQLAlchemy 3.1.1, SQLAlchemy 2.1.6, dependencies installed with uv

## 1. Summary

- Every table now contains **realistic fictional sample data with valid relationships**: 11 tables, 11 users, 4 projects, 19 test cases, 40 executions, 39 results and 10 defects (Section 2).
- **93 database tests were run directly against MySQL: 85 passed and 8 failed.** The tests cover the sample data, Create, Read, Update and Delete, constraints, delete rules, and transaction rollback.
- Create, Read, Update and Delete work on all nine data tables. MySQL correctly rejects duplicates, missing values, bad foreign keys, bad severities, end dates before start dates, and every delete that would orphan history.
- The **8 failures are real design gaps**, recorded as **DEF-001 to DEF-004** in the [defect log](Defect_Log.md): MySQL accepts a status of the wrong kind, a defect on a non-failed execution, and contradictory defect dates, and the database has no views or stored procedures yet. None of them blocks creating, reading, updating or deleting records.
- A fix for DEF-001 and DEF-003 is proposed in [`database/proposed_integrity_fixes.sql`](../../database/proposed_integrity_fixes.sql). With it applied, the same tests pass 90 of 93; the three that still fail are DEF-002 (decision needed) and DEF-004 (not built yet).

## 2. The populated database

| Table | Rows | What the data shows |
|---|---|---|
| `roles` | 4 | The four roles (loaded by the schema script) |
| `priorities` | 4 | Low, Medium, High, Critical (schema script) |
| `statuses` | 17 | Project, test-case, result and defect statuses (schema script) |
| `users` | 11 | 1 Administrator, 2 Test Managers, 4 Testers, 4 Developers; 2 deactivated accounts |
| `test_environments` | 6 | Windows 11 (Chrome and Edge), macOS Safari, Ubuntu Firefox, Android Chrome, and one retired Windows 10 environment |
| `projects` | 4 | Campus Course Registration Portal (Active), Library Mobile App (Active), Online Bookstore Checkout (Completed), Alumni Donation Tracker (Planned) |
| `project_assignments` | 13 | Every project has a team; several people work on two projects with different responsibilities |
| `test_cases` | 19 | All priorities; Draft, Active and Inactive |
| `test_executions` | 40 | Runs on every environment between August and October 2026; several runs of the same case; one execution with no result yet |
| `test_results` | 39 | Passed, Failed, Blocked and Skipped; REG-005 and LIB-005 fail repeatedly; others fail and then pass after a fix |
| `defects` | 10 | All six statuses (Open, Assigned, In Progress, Resolved, Closed, Reopened) and all four severities |

**Load order** (keeps every foreign key valid): lookups, `users`, `test_environments`, `projects`, `project_assignments`, `test_cases`, `test_executions`, `test_results`, `defects`.

**Files saved in the repository**

| File | Purpose |
|---|---|
| [`database/sample_data.sql`](../../database/sample_data.sql) | The sample data. Load it after `draft_schema.sql`. Every demo password is `Sample#2026`. |
| [`scripts/generate_sample_data.py`](../../scripts/generate_sample_data.py) | Generates the SQL file (so it can be changed in one place). |
| [`qa/db_tests.py`](../../qa/db_tests.py) | The 93 database tests. |
| [`DB_Test_Results.csv`](DB_Test_Results.csv) | Steps, expected and actual results, and Pass/Fail of every test. |
| [`DB_Test_Results_with_proposed_fixes.csv`](DB_Test_Results_with_proposed_fixes.csv) | The same tests with the proposed fixes applied. |
| [Defect_Log.md](Defect_Log.md) | All defects. |

## 3. How to reproduce

```
docker compose up -d db                 # MySQL 8 with the schema loaded
uv sync                                 # install dependencies with uv
uv run python scripts/generate_sample_data.py     # optional: regenerate the SQL
uv run python -m qa.db_tests            # rebuilds the database, loads the data, runs the tests
QA_APPLY_FIXES=1 uv run python -m qa.db_tests     # same, with the proposed fixes applied
```

## 4. Results by area

| Area | Tests | Passed | Failed | IDs |
|---|---|---|---|---|
| Sample data | 26 | 26 | 0 | DB-001 to DB-026 |
| CRUD Create | 9 | 9 | 0 | DB-027 to DB-035 |
| CRUD Read | 5 | 5 | 0 | DB-036 to DB-040 |
| CRUD Update | 7 | 7 | 0 | DB-041 to DB-047 |
| Constraints | 27 | 21 | 6 | DB-048 to DB-093 |
| Delete rules | 8 | 8 | 0 | DB-069 to DB-076 |
| CRUD Delete | 8 | 8 | 0 | DB-077 to DB-084 |
| Transactions | 1 | 1 | 0 | DB-085 to DB-085 |
| Advanced objects | 2 | 0 | 2 | DB-091 to DB-092 |
| **Total** | **93** | **85** | **8** | |

## 5. Failed tests and their defects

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

## 6. Completion criteria

| Criterion from issue #20 | Status |
|---|---|
| Every required table contains realistic fictional sample data with valid relationships | **Met.** Tests DB-001 to DB-026 (row counts, no orphans, variety, valid status categories, hashed passwords). |
| CRUD operations tested and documented | **Met.** Tests DB-027 to DB-047 and DB-077 to DB-084. |
| Constraint behavior tested and documented | **Met.** Tests DB-048 to DB-085. Five gaps found (DEF-001 to DEF-003). |
| Update and delete behavior follows the approved business rules | **Met** for the documented rules (RESTRICT, CASCADE on team assignments). The schema is not yet formally approved. |
| Blocking defects resolved and retested; remaining issues recorded | **No defect blocks CRUD.** DEF-001 to DEF-004 are recorded; fixes for DEF-001 and DEF-003 are proposed and retested but not applied to the main schema. |
| Scripts, results and defect log saved in the repository | **Met.** |
| Syed Aziz has reviewed and approved | **Pending.** Awaiting the reviewer. |

Coverage note: `priorities` and `statuses` are lookup tables loaded by the schema script. They are covered by the sample-data and constraint tests (duplicates, invalid category, delete while in use) but not by separate Create/Update/Delete scenarios, because users never change them.

## 7. Full results

| ID | Area | Test | Steps | Expected result | Actual result | Status |
|---|---|---|---|---|---|---|
| DB-001 | Sample data | Table roles is populated | SELECT COUNT(*) FROM roles | 4 rows | row count: expected 4, actual 4 | **Pass** |
| DB-002 | Sample data | Table priorities is populated | SELECT COUNT(*) FROM priorities | 4 rows | row count: expected 4, actual 4 | **Pass** |
| DB-003 | Sample data | Table statuses is populated | SELECT COUNT(*) FROM statuses | 17 rows | row count: expected 17, actual 17 | **Pass** |
| DB-004 | Sample data | Table users is populated | SELECT COUNT(*) FROM users | 11 rows | row count: expected 11, actual 11 | **Pass** |
| DB-005 | Sample data | Table projects is populated | SELECT COUNT(*) FROM projects | 4 rows | row count: expected 4, actual 4 | **Pass** |
| DB-006 | Sample data | Table project_assignments is populated | SELECT COUNT(*) FROM project_assignments | 13 rows | row count: expected 13, actual 13 | **Pass** |
| DB-007 | Sample data | Table test_environments is populated | SELECT COUNT(*) FROM test_environments | 6 rows | row count: expected 6, actual 6 | **Pass** |
| DB-008 | Sample data | Table test_cases is populated | SELECT COUNT(*) FROM test_cases | 19 rows | row count: expected 19, actual 19 | **Pass** |
| DB-009 | Sample data | Table test_executions is populated | SELECT COUNT(*) FROM test_executions | 40 rows | row count: expected 40, actual 40 | **Pass** |
| DB-010 | Sample data | Table test_results is populated | SELECT COUNT(*) FROM test_results | 39 rows | row count: expected 39, actual 39 | **Pass** |
| DB-011 | Sample data | Table defects is populated | SELECT COUNT(*) FROM defects | 10 rows | row count: expected 10, actual 10 | **Pass** |
| DB-012 | Sample data | Valid relationships: no test_cases without project | SELECT COUNT(*) FROM test_cases t LEFT JOIN projects p USING(project_id) WHERE p.project_id IS NULL | 0 orphan rows | test_cases without project: 0 orphan row(s) | **Pass** |
| DB-013 | Sample data | Valid relationships: no executions without test case | SELECT COUNT(*) FROM test_executions e LEFT JOIN test_cases t USING(test_case_id) WHERE t.test_case_id IS NULL | 0 orphan rows | executions without test case: 0 orphan row(s) | **Pass** |
| DB-014 | Sample data | Valid relationships: no results without execution | SELECT COUNT(*) FROM test_results r LEFT JOIN test_executions e USING(execution_id) WHERE e.execution_id IS NULL | 0 orphan rows | results without execution: 0 orphan row(s) | **Pass** |
| DB-015 | Sample data | Valid relationships: no defects without execution | SELECT COUNT(*) FROM defects d LEFT JOIN test_executions e USING(execution_id) WHERE e.execution_id IS NULL | 0 orphan rows | defects without execution: 0 orphan row(s) | **Pass** |
| DB-016 | Sample data | Valid relationships: no assignments without user | SELECT COUNT(*) FROM project_assignments a LEFT JOIN users u USING(user_id) WHERE u.user_id IS NULL | 0 orphan rows | assignments without user: 0 orphan row(s) | **Pass** |
| DB-017 | Sample data | All four result statuses are represented | COUNT(DISTINCT status_id) FROM test_results | 4 distinct result statuses | distinct result statuses: 4 (need >= 4) | **Pass** |
| DB-018 | Sample data | All six defect statuses are represented | COUNT(DISTINCT status_id) FROM defects | 6 distinct defect statuses | distinct defect statuses: 6 (need >= 6) | **Pass** |
| DB-019 | Sample data | Executions span several environments | COUNT(DISTINCT environment_id) FROM test_executions | at least 5 environments used | environments used: 5 (need >= 5) | **Pass** |
| DB-020 | Sample data | A test case has repeated failures | GROUP BY test_case HAVING failures >= 2 | at least 2 test cases that failed 2+ times | repeat-failure test cases: 4 (need >= 2) | **Pass** |
| DB-021 | Sample data | An execution exists without a result yet | executions LEFT JOIN test_results WHERE result IS NULL | exactly 1 pending execution | pending executions: expected 1, actual 1 | **Pass** |
| DB-022 | Sample data | Every defect belongs to a Failed execution (business rule) | defects JOIN test_results WHERE status != Failed | 0 defects on non-failed executions | defects on non-failed runs: expected 0, actual 0 | **Pass** |
| DB-023 | Sample data | Status categories match the columns that use them | join statuses on each FK, compare category | 0 mismatches | category mismatches: expected 0, actual 0 | **Pass** |
| DB-024 | Sample data | Defect dates are in a logical order | reported <= assigned <= resolved <= closed | 0 defects with out-of-order dates | out-of-order defects: expected 0, actual 0 | **Pass** |
| DB-025 | Sample data | Passwords are stored as hashes | SELECT COUNT(*) FROM users WHERE password_hash NOT LIKE 'scrypt:%' | 0 plain-text passwords | unhashed passwords: expected 0, actual 0 | **Pass** |
| DB-026 | Sample data | Joined read across the whole chain | defects JOIN executions JOIN test_cases JOIN projects | 10 rows (one per defect) | joined defect rows: expected 10, actual 10 | **Pass** |
| DB-027 | CRUD Create | Create a role | INSERT INTO roles (role_name, description) VALUES ('QA Auditor', 'Read-only audit role') | Statement succeeds | 1 row(s) affected; row read back | **Pass** |
| DB-028 | CRUD Create | Create a user | INSERT INTO users (role_id, first_name, last_name, username, email, password_hash) | Statement succeeds | 1 row(s) affected; is_active defaulted to TRUE; created_at default set: 1 | **Pass** |
| DB-029 | CRUD Create | Create a project | INSERT INTO projects (project_name, description, start_date, status_id, created_by) | Statement succeeds | 1 row(s) affected; row read back | **Pass** |
| DB-030 | CRUD Create | Assign a user to a project | INSERT INTO project_assignments (project_id, user_id, responsibility) | Statement succeeds | 1 row(s) affected; assignment read back | **Pass** |
| DB-031 | CRUD Create | Create a test environment | INSERT INTO test_environments (environment_name, operating_system, browser) | Statement succeeds | 1 row(s) affected; is_active defaulted to TRUE | **Pass** |
| DB-032 | CRUD Create | Create a test case | INSERT INTO test_cases (project_id, case_code, title, description, expected_result, priority_id, status_id, created_by) | Statement succeeds | 1 row(s) affected; row read back | **Pass** |
| DB-033 | CRUD Create | Create a test execution | INSERT INTO test_executions (test_case_id, environment_id, executed_by, execution_date) | Statement succeeds | 1 row(s) affected; row read back | **Pass** |
| DB-034 | CRUD Create | Create a test result | INSERT INTO test_results (execution_id, status_id, actual_result) | Statement succeeds | 1 row(s) affected; row read back | **Pass** |
| DB-035 | CRUD Create | Create a defect | INSERT INTO defects (execution_id, title, description, severity, priority_id, status_id, reported_by) | Statement succeeds | 1 row(s) affected; row read back | **Pass** |
| DB-036 | CRUD Read | Read one user by username | SELECT ... FROM users WHERE username='pnair' | 1 row: Priya Nair, role Tester | [{'first_name': 'Priya', 'role_name': 'Tester'}] | **Pass** |
| DB-037 | CRUD Read | Read all test cases of one project | SELECT ... FROM test_cases WHERE project_id=1 | 8 test cases (REG-001..REG-008) | REG test cases: expected 8, actual 8 | **Pass** |
| DB-038 | CRUD Read | Read execution history of one test case | REG-005 executions joined with results | 3 executions, all Failed | ['Failed', 'Failed', 'Failed'] | **Pass** |
| DB-039 | CRUD Read | Read team members of a project | project_assignments JOIN users for project 1 | 5 members | team members: expected 5, actual 5 | **Pass** |
| DB-040 | CRUD Read | Read unresolved defects | defects WHERE status NOT IN (Resolved, Closed) | 5 unresolved defects (4 sample + 1 sandbox defect) | unresolved defects (incl. sandbox defect): expected 5, actual 5 | **Pass** |
| DB-041 | CRUD Update | Update a user's email | UPDATE users SET email='zoe.harper@scsu-demo.example' WHERE username='zharper' | Statement succeeds | 1 row(s) affected; new value read back | **Pass** |
| DB-042 | CRUD Update | users.updated_at changes automatically on update | UPDATE users SET last_name='Harper-Lee' WHERE username='zharper' | Statement succeeds | 1 row(s) affected; updated_at is now set | **Pass** |
| DB-043 | CRUD Update | Update project status | UPDATE projects SET status_id=3 WHERE project_name='QA Sandbox Project' | Statement succeeds | 1 row(s) affected; status is On Hold | **Pass** |
| DB-044 | CRUD Update | Update test case priority | UPDATE test_cases SET priority_id=4 WHERE case_code='SBX-001' | Statement succeeds | 1 row(s) affected; priority is Critical | **Pass** |
| DB-045 | CRUD Update | Deactivate an environment | UPDATE test_environments SET is_active=FALSE WHERE environment_name='QA Sandbox Env' | Statement succeeds | 1 row(s) affected; is_active is FALSE | **Pass** |
| DB-046 | CRUD Update | Move a defect through its lifecycle | UPDATE defects SET status_id=15, assigned_to=(SELECT user_id FROM users WHERE username='cwei'), | Statement succeeds | 1 row(s) affected; status is Resolved | **Pass** |
| DB-047 | CRUD Update | Correct a recorded result's notes | UPDATE test_results SET notes='Reviewed' WHERE actual_result='Sandbox failure' | Statement succeeds | 1 row(s) affected; notes updated | **Pass** |
| DB-048 | Constraints | Duplicate role name | INSERT INTO roles (role_name) VALUES ('Tester') | MySQL rejects it with error 1062 (UNIQUE role_name) | MySQL error 1062: Duplicate entry 'Tester' for key 'roles.uq_roles_role_name' | **Pass** |
| DB-049 | Constraints | Duplicate username | INSERT INTO users (role_id,first_name,last_name,username,email,password_hash) VALUES (3,'A','B','pnair','new1@x.example','h') | MySQL rejects it with error 1062 (UNIQUE username) | MySQL error 1062: Duplicate entry 'pnair' for key 'users.uq_users_username' | **Pass** |
| DB-050 | Constraints | Duplicate email | INSERT INTO users (role_id,first_name,last_name,username,email,password_hash) VALUES (3,'A','B','newuser','pnair@scsu-demo.example','h') | MySQL rejects it with error 1062 (UNIQUE email) | MySQL error 1062: Duplicate entry 'pnair@scsu-demo.example' for key 'users.uq_users_email' | **Pass** |
| DB-051 | Constraints | User with unknown role | INSERT INTO users (role_id,first_name,last_name,username,email,password_hash) VALUES (99,'A','B','ghost','ghost@x.example','h') | MySQL rejects it with error 1452 (FK role_id) | MySQL error 1452: Cannot add or update a child row: a foreign key constraint fails (`automated_test_tracking`.`users`, CONSTRAINT `fk_users_role` FOREIGN KEY (`role_id`) REFERENCES `roles` (`role_id`) ON DELETE RESTRICT) | **Pass** |
| DB-052 | Constraints | User with NULL first name | INSERT INTO users (role_id,first_name,last_name,username,email,password_hash) VALUES (3,NULL,'B','nofirst','nf@x.example','h') | MySQL rejects it with error 1048 (NOT NULL first_name) | MySQL error 1048: Column 'first_name' cannot be null | **Pass** |
| DB-053 | Constraints | Duplicate project name | INSERT INTO projects (project_name,start_date,status_id,created_by) VALUES ('Library Mobile App','2026-11-01',2,1) | MySQL rejects it with error 1062 (UNIQUE project_name) | MySQL error 1062: Duplicate entry 'Library Mobile App' for key 'projects.uq_projects_project_name' | **Pass** |
| DB-054 | Constraints | Project end date before start date | INSERT INTO projects (project_name,start_date,end_date,status_id,created_by) VALUES ('Bad Dates','2026-11-10','2026-11-01',2,1) | MySQL rejects it with error 3819 (CHECK end_date >= start_date) | MySQL error 3819: Check constraint 'ck_projects_dates' is violated. | **Pass** |
| DB-055 | Constraints | Status with invalid category | INSERT INTO statuses (category,status_name) VALUES ('BOGUS','X') | MySQL rejects it with error 3819 (CHECK category list) | MySQL error 3819: Check constraint 'ck_statuses_category' is violated. | **Pass** |
| DB-056 | Constraints | Duplicate status within a category | INSERT INTO statuses (category,status_name) VALUES ('RESULT','Passed') | MySQL rejects it with error 1062 (UNIQUE (category, status_name)) | MySQL error 1062: Duplicate entry 'RESULT-Passed' for key 'statuses.uq_statuses_category_name' | **Pass** |
| DB-057 | Constraints | Duplicate team assignment | INSERT INTO project_assignments (project_id,user_id) VALUES (1,2) | MySQL rejects it with error 1062 (PK (project_id,user_id)) | MySQL error 1062: Duplicate entry '1-2' for key 'project_assignments.PRIMARY' | **Pass** |
| DB-058 | Constraints | Assignment to an unknown project | INSERT INTO project_assignments (project_id,user_id) VALUES (999,2) | MySQL rejects it with error 1452 (FK project_id) | MySQL error 1452: Cannot add or update a child row: a foreign key constraint fails (`automated_test_tracking`.`project_assignments`, CONSTRAINT `fk_assignments_project` FOREIGN KEY (`project_id`) REFERENCES `projects` (`project_id`) ON DELETE CASCADE) | **Pass** |
| DB-059 | Constraints | Duplicate environment name | INSERT INTO test_environments (environment_name,operating_system) VALUES ('Windows 11 / Chrome 130','Windows 11') | MySQL rejects it with error 1062 (UNIQUE environment_name) | MySQL error 1062: Duplicate entry 'Windows 11 / Chrome 130' for key 'test_environments.uq_test_environments_name' | **Pass** |
| DB-060 | Constraints | Duplicate test case code in the same project | INSERT INTO test_cases (project_id,case_code,title,description,expected_result,priority_id,status_id,created_by) VALUES (1,'REG-001','Dup','d','e',2,6 | MySQL rejects it with error 1062 (UNIQUE (project_id, case_code)) | MySQL error 1062: Duplicate entry '1-REG-001' for key 'test_cases.uq_test_cases_project_code' | **Pass** |
| DB-061 | Constraints | Same test case code is allowed in a different project | INSERT INTO test_cases (project_id,case_code,title,description,expected_result,priority_id,status_id,created_by) VALUES (4,'REG-001','Same code, other | Statement succeeds (uniqueness is per project) | 1 row(s) affected | **Pass** |
| DB-062 | Constraints | Test case with unknown priority | INSERT INTO test_cases (project_id,case_code,title,description,expected_result,priority_id,status_id,created_by) VALUES (1,'REG-099','x','d','e',99,6, | MySQL rejects it with error 1452 (FK priority_id) | MySQL error 1452: Cannot add or update a child row: a foreign key constraint fails (`automated_test_tracking`.`test_cases`, CONSTRAINT `fk_test_cases_priority` FOREIGN KEY (`priority_id`) REFERENCES `priorities` (`priority_id`) ON DELETE RESTRICT) | **Pass** |
| DB-063 | Constraints | Execution of a non-existent test case | INSERT INTO test_executions (test_case_id,environment_id,executed_by,execution_date) VALUES (999,1,1,'2026-11-02 10:00:00') | MySQL rejects it with error 1452 (FK test_case_id) | MySQL error 1452: Cannot add or update a child row: a foreign key constraint fails (`automated_test_tracking`.`test_executions`, CONSTRAINT `fk_executions_test_case` FOREIGN KEY (`test_case_id`) REFERENCES `test_cases` (`test_case_id`) ON DELETE RESTRICT) | **Pass** |
| DB-064 | Constraints | Execution without an environment | INSERT INTO test_executions (test_case_id,executed_by,execution_date) VALUES (1,1,'2026-11-02 10:00:00') | MySQL rejects it with error 1364 (environment_id has no default / NOT NULL) | MySQL error 1364: Field 'environment_id' doesn't have a default value | **Pass** |
| DB-065 | Constraints | Second result for the same execution | INSERT INTO test_results (execution_id,status_id,actual_result) VALUES (1,8,'again') | MySQL rejects it with error 1062 (UNIQUE execution_id (1:1)) | MySQL error 1062: Duplicate entry '1' for key 'test_results.uq_test_results_execution' | **Pass** |
| DB-066 | Constraints | Defect with invalid severity | INSERT INTO defects (execution_id,title,description,severity,priority_id,status_id,reported_by) VALUES (4,'t','d','Catastrophic',2,12,1) | MySQL rejects it with error 3819 (CHECK severity list) | MySQL error 3819: Check constraint 'ck_defects_severity' is violated. | **Pass** |
| DB-067 | Constraints | Defect with unknown reporter | INSERT INTO defects (execution_id,title,description,severity,priority_id,status_id,reported_by) VALUES (4,'t','d','Minor',2,12,999) | MySQL rejects it with error 1452 (FK reported_by) | MySQL error 1452: Cannot add or update a child row: a foreign key constraint fails (`automated_test_tracking`.`defects`, CONSTRAINT `fk_defects_reported_by` FOREIGN KEY (`reported_by`) REFERENCES `users` (`user_id`) ON DELETE RESTRICT) | **Pass** |
| DB-068 | Constraints | Over-long project name (101 chars) | INSERT INTO projects (project_name,start_date,status_id,created_by) VALUES (REPEAT('x',101),'2026-11-01',2,1) | MySQL rejects it with error 1406 (VARCHAR(100) in strict mode) | MySQL error 1406: Data too long for column 'project_name' at row 1 | **Pass** |
| DB-069 | Delete rules | Delete a role that has users | DELETE FROM roles WHERE role_name='Tester' | MySQL rejects it with error 1451 (ON DELETE RESTRICT) | MySQL error 1451: Cannot delete or update a parent row: a foreign key constraint fails (`automated_test_tracking`.`users`, CONSTRAINT `fk_users_role` FOREIGN KEY (`role_id`) REFERENCES `roles` (`role_id`) ON DELETE RESTRICT) | **Pass** |
| DB-070 | Delete rules | Delete a user who created projects | DELETE FROM users WHERE username='mwebb' | MySQL rejects it with error 1451 (ON DELETE RESTRICT) | MySQL error 1451: Cannot delete or update a parent row: a foreign key constraint fails (`automated_test_tracking`.`project_assignments`, CONSTRAINT `fk_assignments_user` FOREIGN KEY (`user_id`) REFERENCES `users` (`user_id`) ON DELETE RESTRICT) | **Pass** |
| DB-071 | Delete rules | Delete a project that has test cases | DELETE FROM projects WHERE project_id=1 | MySQL rejects it with error 1451 (ON DELETE RESTRICT) | MySQL error 1451: Cannot delete or update a parent row: a foreign key constraint fails (`automated_test_tracking`.`test_cases`, CONSTRAINT `fk_test_cases_project` FOREIGN KEY (`project_id`) REFERENCES `projects` (`project_id`) ON DELETE RESTRICT) | **Pass** |
| DB-072 | Delete rules | Delete a test case that has executions | DELETE FROM test_cases WHERE case_code='REG-001' AND project_id=1 | MySQL rejects it with error 1451 (ON DELETE RESTRICT) | MySQL error 1451: Cannot delete or update a parent row: a foreign key constraint fails (`automated_test_tracking`.`test_executions`, CONSTRAINT `fk_executions_test_case` FOREIGN KEY (`test_case_id`) REFERENCES `test_cases` (`test_case_id`) ON DELETE RESTRICT) | **Pass** |
| DB-073 | Delete rules | Delete an environment used by executions | DELETE FROM test_environments WHERE environment_id=1 | MySQL rejects it with error 1451 (ON DELETE RESTRICT) | MySQL error 1451: Cannot delete or update a parent row: a foreign key constraint fails (`automated_test_tracking`.`test_executions`, CONSTRAINT `fk_executions_environment` FOREIGN KEY (`environment_id`) REFERENCES `test_environments` (`environment_id`) ON DELETE RESTRICT) | **Pass** |
| DB-074 | Delete rules | Delete an execution that has a result | DELETE FROM test_executions WHERE execution_id=1 | MySQL rejects it with error 1451 (ON DELETE RESTRICT) | MySQL error 1451: Cannot delete or update a parent row: a foreign key constraint fails (`automated_test_tracking`.`test_results`, CONSTRAINT `fk_results_execution` FOREIGN KEY (`execution_id`) REFERENCES `test_executions` (`execution_id`) ON DELETE RESTRICT) | **Pass** |
| DB-075 | Delete rules | Delete a status that is in use | DELETE FROM statuses WHERE status_id=9 | MySQL rejects it with error 1451 (ON DELETE RESTRICT) | MySQL error 1451: Cannot delete or update a parent row: a foreign key constraint fails (`automated_test_tracking`.`test_results`, CONSTRAINT `fk_results_status` FOREIGN KEY (`status_id`) REFERENCES `statuses` (`status_id`) ON DELETE RESTRICT) | **Pass** |
| DB-076 | Delete rules | Deleting a project removes its team assignments | DELETE FROM projects WHERE project_id=4 | assignments are deleted with the project (ON DELETE CASCADE) | assignments before delete: 1, after delete: 0 | **Pass** |
| DB-077 | CRUD Delete | Delete a defect | DELETE FROM defects WHERE title='Sandbox defect' | Statement succeeds | 1 row(s) affected; row is gone | **Pass** |
| DB-078 | CRUD Delete | Delete a test result | DELETE FROM test_results WHERE actual_result='Sandbox failure' | Statement succeeds | 1 row(s) affected; row is gone | **Pass** |
| DB-079 | CRUD Delete | Delete a test execution | DELETE FROM test_executions WHERE test_case_id=(SELECT test_case_id FROM test_cases WHERE case_code='SBX-001') | Statement succeeds | 1 row(s) affected; row is gone | **Pass** |
| DB-080 | CRUD Delete | Delete a test case | DELETE FROM test_cases WHERE case_code='SBX-001' | Statement succeeds | 1 row(s) affected; row is gone | **Pass** |
| DB-081 | CRUD Delete | Delete a test environment | DELETE FROM test_environments WHERE environment_name='QA Sandbox Env' | Statement succeeds | 1 row(s) affected; row is gone | **Pass** |
| DB-082 | CRUD Delete | Delete a project (assignments cascade) | DELETE FROM projects WHERE project_name='QA Sandbox Project' | Statement succeeds | 1 row(s) affected; project and its assignment are gone | **Pass** |
| DB-083 | CRUD Delete | Delete a user | DELETE FROM users WHERE username='zharper' | Statement succeeds | 1 row(s) affected; row is gone | **Pass** |
| DB-084 | CRUD Delete | Delete a role | DELETE FROM roles WHERE role_name='QA Auditor' | Statement succeeds | 1 row(s) affected; row is gone | **Pass** |
| DB-085 | Transactions | A failed statement rolls back the whole transaction | INSERT env; INSERT same env (duplicate); ROLLBACK | 0 rows remain (all or nothing) | rows left after failed 2-statement transaction: 0 | **Pass** |
| DB-086 | Constraints | Project with a status from another category | INSERT INTO projects (project_name,start_date,status_id,created_by) VALUES ('Wrong Category','2026-11-01',9,1) | MySQL rejects it with error 3819 or 1644 (status must be a PROJECT status (business rule)) | Statement was ACCEPTED (1 row(s) affected) but should have been rejected | **Fail** |
| DB-087 | Constraints | Test case with a result status | INSERT INTO test_cases (project_id,case_code,title,description,expected_result,priority_id,status_id,created_by) VALUES (1,'REG-098','x','d','e',2,9,1 | MySQL rejects it with error 3819 or 1644 (status must be a TEST_CASE status (business rule)) | Statement was ACCEPTED (1 row(s) affected) but should have been rejected | **Fail** |
| DB-088 | Constraints | Result using a defect status | INSERT INTO test_results (execution_id,status_id,actual_result) VALUES (40,12,'wrong category') | MySQL rejects it with error 3819 or 1644 (status must be a RESULT status (business rule)) | Statement was ACCEPTED (1 row(s) affected) but should have been rejected | **Fail** |
| DB-089 | Constraints | Defect on a passed execution | INSERT INTO defects (execution_id,title,description,severity,priority_id,status_id,reported_by) VALUES (1,'t','d','Minor',2,12,1) | MySQL rejects it with error 3819 or 1644 (defect only for Failed result (business rule)) | Statement was ACCEPTED (1 row(s) affected) but should have been rejected | **Fail** |
| DB-090 | Constraints | Defect resolved before it was reported | INSERT INTO defects (execution_id,title,description,severity,priority_id,status_id,reported_by,reported_date,resolved_date) VALUES (4,'t','d','Minor', | MySQL rejects it with error 3819 or 1644 (date order (business rule)) | Statement was ACCEPTED (1 row(s) affected) but should have been rejected | **Fail** |
| DB-091 | Advanced objects | Stored procedures exist (proposal requirement) | information_schema.routines WHERE routine_type='PROCEDURE' | at least 1 stored procedure | stored procedures found: 0 | **Fail** |
| DB-092 | Advanced objects | Views exist (proposal: 'views, stored procedures, transactions') | information_schema.views | at least 1 view | views found: 0 | **Fail** |
| DB-093 | Constraints | A Closed defect without a closed date is rejected | INSERT defects status Closed with closed_date NULL | MySQL rejects it (a Closed defect must record when it was closed) | ACCEPTED: a Closed defect with NULL closed_date was stored | **Fail** |
