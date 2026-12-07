"""Sample-data, CRUD and constraint tests run directly against MySQL (ticket #20).

Run: uv run python -m qa.db_tests
Rebuilds the database from database/draft_schema.sql + database/sample_data.sql first.
"""

import re
import sys

from qa import db
from qa.recorder import Recorder

rec = Recorder("Database sample data, CRUD and constraint tests", "DB")

TABLES = ["roles", "priorities", "statuses", "users", "projects", "project_assignments",
          "test_environments", "test_cases", "test_executions", "test_results", "defects"]


def err_code(text):
    match = re.search(r"MySQL error (\d+)", text)
    return int(match.group(1)) if match else None


def ok_sql(area, title, sql, args=None, expected="Statement succeeds", check=None):
    """Run a statement that must succeed (optionally followed by a verification query)."""
    def run():
        ok, info = db.execute(sql, args)
        if not ok:
            return False, info
        if check:
            good, detail = check()
            return good, f"{info}; {detail}"
        return True, info
    return rec.case(area, title, sql.strip().split("\n")[0][:150], expected, run)


def rejected(area, title, sql, args, code, why):
    """Run a statement that MySQL must reject with the given error code."""
    def run():
        ok, info = db.execute(sql, args)
        if ok:
            return False, f"Statement was ACCEPTED ({info}) but should have been rejected"
        codes = code if isinstance(code, tuple) else (code,)
        return err_code(info) in codes, info
    label = " or ".join(str(c) for c in (code if isinstance(code, tuple) else (code,)))
    return rec.case(area, title, sql.strip().split("\n")[0][:150],
                    f"MySQL rejects it with error {label} ({why})", run)


def check_count(sql, args, expected_value, label):
    def run():
        actual = db.scalar(sql, args)
        return actual == expected_value, f"{label}: expected {expected_value}, actual {actual}"
    return run


def main():
    print("Rebuilding database from schema + sample data ...")
    db.reset_database(with_sample_data=True)

    # ---------------------------------------------------------------- A. sample data loaded
    expected_rows = {"roles": 4, "priorities": 4, "statuses": 17, "users": 11, "projects": 4,
                     "project_assignments": 13, "test_environments": 6, "test_cases": 19,
                     "test_executions": 40, "test_results": 39, "defects": 10}
    for table, n in expected_rows.items():
        rec.case("Sample data", f"Table {table} is populated",
                 f"SELECT COUNT(*) FROM {table}", f"{n} rows",
                 check_count(f"SELECT COUNT(*) FROM {table}", None, n, "row count"))

    def orphans(label, sql):
        return lambda: (db.scalar(sql) == 0, f"{label}: {db.scalar(sql)} orphan row(s)")

    for label, sql in [
        ("test_cases without project", "SELECT COUNT(*) FROM test_cases t LEFT JOIN projects p USING(project_id) WHERE p.project_id IS NULL"),
        ("executions without test case", "SELECT COUNT(*) FROM test_executions e LEFT JOIN test_cases t USING(test_case_id) WHERE t.test_case_id IS NULL"),
        ("results without execution", "SELECT COUNT(*) FROM test_results r LEFT JOIN test_executions e USING(execution_id) WHERE e.execution_id IS NULL"),
        ("defects without execution", "SELECT COUNT(*) FROM defects d LEFT JOIN test_executions e USING(execution_id) WHERE e.execution_id IS NULL"),
        ("assignments without user", "SELECT COUNT(*) FROM project_assignments a LEFT JOIN users u USING(user_id) WHERE u.user_id IS NULL"),
    ]:
        rec.case("Sample data", f"Valid relationships: no {label}", sql[:150], "0 orphan rows", orphans(label, sql))

    def variety(sql, minimum, label):
        return lambda: (db.scalar(sql) >= minimum, f"{label}: {db.scalar(sql)} (need >= {minimum})")

    rec.case("Sample data", "All four result statuses are represented", "COUNT(DISTINCT status_id) FROM test_results",
             "4 distinct result statuses", variety("SELECT COUNT(DISTINCT status_id) FROM test_results", 4, "distinct result statuses"))
    rec.case("Sample data", "All six defect statuses are represented", "COUNT(DISTINCT status_id) FROM defects",
             "6 distinct defect statuses", variety("SELECT COUNT(DISTINCT status_id) FROM defects", 6, "distinct defect statuses"))
    rec.case("Sample data", "Executions span several environments", "COUNT(DISTINCT environment_id) FROM test_executions",
             "at least 5 environments used", variety("SELECT COUNT(DISTINCT environment_id) FROM test_executions", 5, "environments used"))
    rec.case("Sample data", "A test case has repeated failures", "GROUP BY test_case HAVING failures >= 2",
             "at least 2 test cases that failed 2+ times",
             variety("SELECT COUNT(*) FROM (SELECT e.test_case_id FROM test_executions e JOIN test_results r USING(execution_id) WHERE r.status_id=9 GROUP BY e.test_case_id HAVING COUNT(*)>=2) x", 2, "repeat-failure test cases"))
    rec.case("Sample data", "An execution exists without a result yet", "executions LEFT JOIN test_results WHERE result IS NULL",
             "exactly 1 pending execution",
             check_count("SELECT COUNT(*) FROM test_executions e LEFT JOIN test_results r USING(execution_id) WHERE r.result_id IS NULL", None, 1, "pending executions"))
    rec.case("Sample data", "Every defect belongs to a Failed execution (business rule)", "defects JOIN test_results WHERE status != Failed",
             "0 defects on non-failed executions",
             check_count("SELECT COUNT(*) FROM defects d JOIN test_results r USING(execution_id) WHERE r.status_id <> 9", None, 0, "defects on non-failed runs"))
    rec.case("Sample data", "Status categories match the columns that use them", "join statuses on each FK, compare category",
             "0 mismatches",
             check_count("""SELECT
                (SELECT COUNT(*) FROM projects p JOIN statuses s USING(status_id) WHERE s.category<>'PROJECT') +
                (SELECT COUNT(*) FROM test_cases p JOIN statuses s USING(status_id) WHERE s.category<>'TEST_CASE') +
                (SELECT COUNT(*) FROM test_results p JOIN statuses s USING(status_id) WHERE s.category<>'RESULT') +
                (SELECT COUNT(*) FROM defects p JOIN statuses s USING(status_id) WHERE s.category<>'DEFECT')""",
                         None, 0, "category mismatches"))
    rec.case("Sample data", "Defect dates are in a logical order", "reported <= assigned <= resolved <= closed",
             "0 defects with out-of-order dates",
             check_count("""SELECT COUNT(*) FROM defects WHERE
                (assigned_date IS NOT NULL AND assigned_date < reported_date) OR
                (resolved_date IS NOT NULL AND resolved_date < reported_date) OR
                (closed_date IS NOT NULL AND closed_date < COALESCE(resolved_date, reported_date))""", None, 0, "out-of-order defects"))
    rec.case("Sample data", "Passwords are stored as hashes", "SELECT COUNT(*) FROM users WHERE password_hash NOT LIKE 'scrypt:%'",
             "0 plain-text passwords",
             check_count("SELECT COUNT(*) FROM users WHERE password_hash NOT LIKE 'scrypt:%' AND password_hash NOT LIKE 'pbkdf2:%'", None, 0, "unhashed passwords"))
    rec.case("Sample data", "Joined read across the whole chain", "defects JOIN executions JOIN test_cases JOIN projects",
             "10 rows (one per defect)",
             check_count("""SELECT COUNT(*) FROM defects d JOIN test_executions e USING(execution_id)
                JOIN test_cases t USING(test_case_id) JOIN projects p USING(project_id)""", None, 10, "joined defect rows"))

    # ---------------------------------------------------------------- B. CRUD - create
    ok_sql("CRUD Create", "Create a role", "INSERT INTO roles (role_name, description) VALUES ('QA Auditor', 'Read-only audit role')",
           check=lambda: (db.scalar("SELECT COUNT(*) FROM roles WHERE role_name='QA Auditor'") == 1, "row read back"))
    ok_sql("CRUD Create", "Create a user", """INSERT INTO users (role_id, first_name, last_name, username, email, password_hash)
           VALUES ((SELECT role_id FROM roles WHERE role_name='Tester'), 'Zoe', 'Harper', 'zharper', 'zharper@scsu-demo.example', 'scrypt:x')""",
           check=lambda: (db.scalar("SELECT is_active FROM users WHERE username='zharper'") == 1, "is_active defaulted to TRUE; created_at default set: "
                          + str(db.scalar("SELECT created_at IS NOT NULL FROM users WHERE username='zharper'"))))
    ok_sql("CRUD Create", "Create a project", """INSERT INTO projects (project_name, description, start_date, status_id, created_by)
           VALUES ('QA Sandbox Project', 'Temporary project for CRUD tests', '2026-11-01', 2, (SELECT user_id FROM users WHERE username='mwebb'))""",
           check=lambda: (db.scalar("SELECT COUNT(*) FROM projects WHERE project_name='QA Sandbox Project'") == 1, "row read back"))
    ok_sql("CRUD Create", "Assign a user to a project", """INSERT INTO project_assignments (project_id, user_id, responsibility)
           VALUES ((SELECT project_id FROM projects WHERE project_name='QA Sandbox Project'), (SELECT user_id FROM users WHERE username='zharper'), 'Tester')""",
           check=lambda: (db.scalar("SELECT COUNT(*) FROM project_assignments a JOIN users u USING(user_id) WHERE u.username='zharper'") == 1, "assignment read back"))
    ok_sql("CRUD Create", "Create a test environment", """INSERT INTO test_environments (environment_name, operating_system, browser)
           VALUES ('QA Sandbox Env', 'Debian 12', 'Chromium')""",
           check=lambda: (db.scalar("SELECT is_active FROM test_environments WHERE environment_name='QA Sandbox Env'") == 1, "is_active defaulted to TRUE"))
    ok_sql("CRUD Create", "Create a test case", """INSERT INTO test_cases (project_id, case_code, title, description, expected_result, priority_id, status_id, created_by)
           VALUES ((SELECT project_id FROM projects WHERE project_name='QA Sandbox Project'), 'SBX-001', 'Sandbox case', 'Steps', 'Result', 2, 6, (SELECT user_id FROM users WHERE username='zharper'))""",
           check=lambda: (db.scalar("SELECT COUNT(*) FROM test_cases WHERE case_code='SBX-001'") == 1, "row read back"))
    ok_sql("CRUD Create", "Create a test execution", """INSERT INTO test_executions (test_case_id, environment_id, executed_by, execution_date)
           VALUES ((SELECT test_case_id FROM test_cases WHERE case_code='SBX-001'), (SELECT environment_id FROM test_environments WHERE environment_name='QA Sandbox Env'),
                   (SELECT user_id FROM users WHERE username='zharper'), '2026-11-02 10:00:00')""",
           check=lambda: (db.scalar("SELECT COUNT(*) FROM test_executions e JOIN test_cases t USING(test_case_id) WHERE t.case_code='SBX-001'") == 1, "row read back"))
    ok_sql("CRUD Create", "Create a test result", """INSERT INTO test_results (execution_id, status_id, actual_result)
           VALUES ((SELECT e.execution_id FROM test_executions e JOIN test_cases t USING(test_case_id) WHERE t.case_code='SBX-001'), 9, 'Sandbox failure')""",
           check=lambda: (db.scalar("SELECT COUNT(*) FROM test_results WHERE actual_result='Sandbox failure'") == 1, "row read back"))
    ok_sql("CRUD Create", "Create a defect", """INSERT INTO defects (execution_id, title, description, severity, priority_id, status_id, reported_by)
           VALUES ((SELECT e.execution_id FROM test_executions e JOIN test_cases t USING(test_case_id) WHERE t.case_code='SBX-001'), 'Sandbox defect', 'Desc', 'Minor', 2, 12,
                   (SELECT user_id FROM users WHERE username='zharper'))""",
           check=lambda: (db.scalar("SELECT COUNT(*) FROM defects WHERE title='Sandbox defect'") == 1, "row read back"))

    # ---------------------------------------------------------------- C. CRUD - read
    rec.case("CRUD Read", "Read one user by username", "SELECT ... FROM users WHERE username='pnair'", "1 row: Priya Nair, role Tester",
             lambda: (lambda r: (len(r) == 1 and r[0]["first_name"] == "Priya" and r[0]["role_name"] == "Tester", str(r)))(
                 db.query("SELECT u.first_name, r.role_name FROM users u JOIN roles r USING(role_id) WHERE u.username='pnair'")))
    rec.case("CRUD Read", "Read all test cases of one project", "SELECT ... FROM test_cases WHERE project_id=1", "8 test cases (REG-001..REG-008)",
             check_count("SELECT COUNT(*) FROM test_cases WHERE project_id=1", None, 8, "REG test cases"))
    rec.case("CRUD Read", "Read execution history of one test case", "REG-005 executions joined with results", "3 executions, all Failed",
             lambda: (lambda r: (len(r) == 3 and all(x["status_name"] == "Failed" for x in r), str([x["status_name"] for x in r])))(
                 db.query("""SELECT s.status_name FROM test_executions e JOIN test_cases t USING(test_case_id)
                             JOIN test_results r USING(execution_id) JOIN statuses s ON s.status_id=r.status_id WHERE t.case_code='REG-005'""")))
    rec.case("CRUD Read", "Read team members of a project", "project_assignments JOIN users for project 1", "5 members",
             check_count("SELECT COUNT(*) FROM project_assignments WHERE project_id=1", None, 5, "team members"))
    rec.case("CRUD Read", "Read unresolved defects", "defects WHERE status NOT IN (Resolved, Closed)", "5 unresolved defects (4 sample + 1 sandbox defect)",
             check_count("SELECT COUNT(*) FROM defects WHERE status_id NOT IN (15,16)", None, 5, "unresolved defects (incl. sandbox defect)"))

    # ---------------------------------------------------------------- D. CRUD - update
    ok_sql("CRUD Update", "Update a user's email", "UPDATE users SET email='zoe.harper@scsu-demo.example' WHERE username='zharper'",
           check=lambda: (db.scalar("SELECT email FROM users WHERE username='zharper'") == "zoe.harper@scsu-demo.example", "new value read back"))
    ok_sql("CRUD Update", "users.updated_at changes automatically on update", "UPDATE users SET last_name='Harper-Lee' WHERE username='zharper'",
           check=lambda: (db.scalar("SELECT updated_at IS NOT NULL FROM users WHERE username='zharper'") == 1, "updated_at is now set"))
    ok_sql("CRUD Update", "Update project status", "UPDATE projects SET status_id=3 WHERE project_name='QA Sandbox Project'",
           check=lambda: (db.scalar("SELECT status_id FROM projects WHERE project_name='QA Sandbox Project'") == 3, "status is On Hold"))
    ok_sql("CRUD Update", "Update test case priority", "UPDATE test_cases SET priority_id=4 WHERE case_code='SBX-001'",
           check=lambda: (db.scalar("SELECT priority_id FROM test_cases WHERE case_code='SBX-001'") == 4, "priority is Critical"))
    ok_sql("CRUD Update", "Deactivate an environment", "UPDATE test_environments SET is_active=FALSE WHERE environment_name='QA Sandbox Env'",
           check=lambda: (db.scalar("SELECT is_active FROM test_environments WHERE environment_name='QA Sandbox Env'") == 0, "is_active is FALSE"))
    ok_sql("CRUD Update", "Move a defect through its lifecycle", """UPDATE defects SET status_id=15, assigned_to=(SELECT user_id FROM users WHERE username='cwei'),
           corrective_action='Fixed', resolved_date=NOW() WHERE title='Sandbox defect'""",
           check=lambda: (db.scalar("SELECT s.status_name FROM defects d JOIN statuses s USING(status_id) WHERE d.title='Sandbox defect'") == "Resolved", "status is Resolved"))
    ok_sql("CRUD Update", "Correct a recorded result's notes", "UPDATE test_results SET notes='Reviewed' WHERE actual_result='Sandbox failure'",
           check=lambda: (db.scalar("SELECT notes FROM test_results WHERE actual_result='Sandbox failure'") == "Reviewed", "notes updated"))

    # ---------------------------------------------------------------- E. constraints
    rejected("Constraints", "Duplicate role name", "INSERT INTO roles (role_name) VALUES ('Tester')", None, 1062, "UNIQUE role_name")
    rejected("Constraints", "Duplicate username", "INSERT INTO users (role_id,first_name,last_name,username,email,password_hash) VALUES (3,'A','B','pnair','new1@x.example','h')", None, 1062, "UNIQUE username")
    rejected("Constraints", "Duplicate email", "INSERT INTO users (role_id,first_name,last_name,username,email,password_hash) VALUES (3,'A','B','newuser','pnair@scsu-demo.example','h')", None, 1062, "UNIQUE email")
    rejected("Constraints", "User with unknown role", "INSERT INTO users (role_id,first_name,last_name,username,email,password_hash) VALUES (99,'A','B','ghost','ghost@x.example','h')", None, 1452, "FK role_id")
    rejected("Constraints", "User with NULL first name", "INSERT INTO users (role_id,first_name,last_name,username,email,password_hash) VALUES (3,NULL,'B','nofirst','nf@x.example','h')", None, 1048, "NOT NULL first_name")
    rejected("Constraints", "Duplicate project name", "INSERT INTO projects (project_name,start_date,status_id,created_by) VALUES ('Library Mobile App','2026-11-01',2,1)", None, 1062, "UNIQUE project_name")
    rejected("Constraints", "Project end date before start date", "INSERT INTO projects (project_name,start_date,end_date,status_id,created_by) VALUES ('Bad Dates','2026-11-10','2026-11-01',2,1)", None, 3819, "CHECK end_date >= start_date")
    rejected("Constraints", "Status with invalid category", "INSERT INTO statuses (category,status_name) VALUES ('BOGUS','X')", None, 3819, "CHECK category list")
    rejected("Constraints", "Duplicate status within a category", "INSERT INTO statuses (category,status_name) VALUES ('RESULT','Passed')", None, 1062, "UNIQUE (category, status_name)")
    rejected("Constraints", "Duplicate team assignment", "INSERT INTO project_assignments (project_id,user_id) VALUES (1,2)", None, 1062, "PK (project_id,user_id)")
    rejected("Constraints", "Assignment to an unknown project", "INSERT INTO project_assignments (project_id,user_id) VALUES (999,2)", None, 1452, "FK project_id")
    rejected("Constraints", "Duplicate environment name", "INSERT INTO test_environments (environment_name,operating_system) VALUES ('Windows 11 / Chrome 130','Windows 11')", None, 1062, "UNIQUE environment_name")
    rejected("Constraints", "Duplicate test case code in the same project", "INSERT INTO test_cases (project_id,case_code,title,description,expected_result,priority_id,status_id,created_by) VALUES (1,'REG-001','Dup','d','e',2,6,1)", None, 1062, "UNIQUE (project_id, case_code)")
    ok_sql("Constraints", "Same test case code is allowed in a different project", "INSERT INTO test_cases (project_id,case_code,title,description,expected_result,priority_id,status_id,created_by) VALUES (4,'REG-001','Same code, other project','d','e',2,6,1)",
           expected="Statement succeeds (uniqueness is per project)")
    rejected("Constraints", "Test case with unknown priority", "INSERT INTO test_cases (project_id,case_code,title,description,expected_result,priority_id,status_id,created_by) VALUES (1,'REG-099','x','d','e',99,6,1)", None, 1452, "FK priority_id")
    rejected("Constraints", "Execution of a non-existent test case", "INSERT INTO test_executions (test_case_id,environment_id,executed_by,execution_date) VALUES (999,1,1,'2026-11-02 10:00:00')", None, 1452, "FK test_case_id")
    rejected("Constraints", "Execution without an environment", "INSERT INTO test_executions (test_case_id,executed_by,execution_date) VALUES (1,1,'2026-11-02 10:00:00')", None, 1364, "environment_id has no default / NOT NULL")
    rejected("Constraints", "Second result for the same execution", "INSERT INTO test_results (execution_id,status_id,actual_result) VALUES (1,8,'again')", None, 1062, "UNIQUE execution_id (1:1)")
    rejected("Constraints", "Defect with invalid severity", "INSERT INTO defects (execution_id,title,description,severity,priority_id,status_id,reported_by) VALUES (4,'t','d','Catastrophic',2,12,1)", None, 3819, "CHECK severity list")
    rejected("Constraints", "Defect with unknown reporter", "INSERT INTO defects (execution_id,title,description,severity,priority_id,status_id,reported_by) VALUES (4,'t','d','Minor',2,12,999)", None, 1452, "FK reported_by")
    rejected("Constraints", "Over-long project name (101 chars)", "INSERT INTO projects (project_name,start_date,status_id,created_by) VALUES (REPEAT('x',101),'2026-11-01',2,1)", None, 1406, "VARCHAR(100) in strict mode")

    # ---------------------------------------------------------------- F. referential integrity on delete
    rejected("Delete rules", "Delete a role that has users", "DELETE FROM roles WHERE role_name='Tester'", None, 1451, "ON DELETE RESTRICT")
    rejected("Delete rules", "Delete a user who created projects", "DELETE FROM users WHERE username='mwebb'", None, 1451, "ON DELETE RESTRICT")
    rejected("Delete rules", "Delete a project that has test cases", "DELETE FROM projects WHERE project_id=1", None, 1451, "ON DELETE RESTRICT")
    rejected("Delete rules", "Delete a test case that has executions", "DELETE FROM test_cases WHERE case_code='REG-001' AND project_id=1", None, 1451, "ON DELETE RESTRICT")
    rejected("Delete rules", "Delete an environment used by executions", "DELETE FROM test_environments WHERE environment_id=1", None, 1451, "ON DELETE RESTRICT")
    rejected("Delete rules", "Delete an execution that has a result", "DELETE FROM test_executions WHERE execution_id=1", None, 1451, "ON DELETE RESTRICT")
    rejected("Delete rules", "Delete a status that is in use", "DELETE FROM statuses WHERE status_id=9", None, 1451, "ON DELETE RESTRICT")

    def cascade():
        before = db.scalar("SELECT COUNT(*) FROM project_assignments WHERE project_id=4")
        ok, info = db.execute("DELETE FROM projects WHERE project_id=4")
        if not ok:
            return False, f"{info} (project 4 has a test case from the earlier same-code test)"
        after = db.scalar("SELECT COUNT(*) FROM project_assignments WHERE project_id=4")
        return before == 1 and after == 0, f"assignments before delete: {before}, after delete: {after}"
    # project 4 got a test case in the 'same code' test; remove it so the cascade rule is what is tested
    db.execute("DELETE FROM test_cases WHERE project_id=4")
    rec.case("Delete rules", "Deleting a project removes its team assignments", "DELETE FROM projects WHERE project_id=4",
             "assignments are deleted with the project (ON DELETE CASCADE)", cascade)

    # ---------------------------------------------------------------- G. CRUD - delete (reverse FK order)
    ok_sql("CRUD Delete", "Delete a defect", "DELETE FROM defects WHERE title='Sandbox defect'",
           check=lambda: (db.scalar("SELECT COUNT(*) FROM defects WHERE title='Sandbox defect'") == 0, "row is gone"))
    ok_sql("CRUD Delete", "Delete a test result", "DELETE FROM test_results WHERE actual_result='Sandbox failure'",
           check=lambda: (db.scalar("SELECT COUNT(*) FROM test_results WHERE actual_result='Sandbox failure'") == 0, "row is gone"))
    ok_sql("CRUD Delete", "Delete a test execution", "DELETE FROM test_executions WHERE test_case_id=(SELECT test_case_id FROM test_cases WHERE case_code='SBX-001')",
           check=lambda: (db.scalar("SELECT COUNT(*) FROM test_executions WHERE test_case_id=(SELECT test_case_id FROM test_cases WHERE case_code='SBX-001')") == 0, "row is gone"))
    ok_sql("CRUD Delete", "Delete a test case", "DELETE FROM test_cases WHERE case_code='SBX-001'",
           check=lambda: (db.scalar("SELECT COUNT(*) FROM test_cases WHERE case_code='SBX-001'") == 0, "row is gone"))
    ok_sql("CRUD Delete", "Delete a test environment", "DELETE FROM test_environments WHERE environment_name='QA Sandbox Env'",
           check=lambda: (db.scalar("SELECT COUNT(*) FROM test_environments WHERE environment_name='QA Sandbox Env'") == 0, "row is gone"))
    ok_sql("CRUD Delete", "Delete a project (assignments cascade)", "DELETE FROM projects WHERE project_name='QA Sandbox Project'",
           check=lambda: (db.scalar("SELECT COUNT(*) FROM project_assignments a JOIN users u USING(user_id) WHERE u.username='zharper'") == 0, "project and its assignment are gone"))
    ok_sql("CRUD Delete", "Delete a user", "DELETE FROM users WHERE username='zharper'",
           check=lambda: (db.scalar("SELECT COUNT(*) FROM users WHERE username='zharper'") == 0, "row is gone"))
    ok_sql("CRUD Delete", "Delete a role", "DELETE FROM roles WHERE role_name='QA Auditor'",
           check=lambda: (db.scalar("SELECT COUNT(*) FROM roles WHERE role_name='QA Auditor'") == 0, "row is gone"))

    # ---------------------------------------------------------------- H. transaction behaviour
    def rollback_test():
        conn = db.connect("automated_test_tracking", autocommit=False)
        try:
            with conn.cursor() as cur:
                cur.execute("INSERT INTO test_environments (environment_name, operating_system) VALUES ('Rollback Env','X')")
                cur.execute("INSERT INTO test_environments (environment_name, operating_system) VALUES ('Rollback Env','X')")
        except Exception:
            conn.rollback()
        finally:
            conn.close()
        left = db.scalar("SELECT COUNT(*) FROM test_environments WHERE environment_name='Rollback Env'")
        return left == 0, f"rows left after failed 2-statement transaction: {left}"
    rec.case("Transactions", "A failed statement rolls back the whole transaction", "INSERT env; INSERT same env (duplicate); ROLLBACK",
             "0 rows remain (all or nothing)", rollback_test)

    # ---------------------------------------------------------------- I. cross-table business rules (run last: failures here leave rows behind)
    rejected("Constraints", "Project with a status from another category", "INSERT INTO projects (project_name,start_date,status_id,created_by) VALUES ('Wrong Category','2026-11-01',9,1)", None, (3819, 1644),
             "status must be a PROJECT status (business rule)")
    rejected("Constraints", "Test case with a result status", "INSERT INTO test_cases (project_id,case_code,title,description,expected_result,priority_id,status_id,created_by) VALUES (1,'REG-098','x','d','e',2,9,1)", None, (3819, 1644),
             "status must be a TEST_CASE status (business rule)")
    rejected("Constraints", "Result using a defect status", "INSERT INTO test_results (execution_id,status_id,actual_result) VALUES (40,12,'wrong category')", None, (3819, 1644), "status must be a RESULT status (business rule)")
    rejected("Constraints", "Defect on a passed execution", "INSERT INTO defects (execution_id,title,description,severity,priority_id,status_id,reported_by) VALUES (1,'t','d','Minor',2,12,1)", None, (3819, 1644), "defect only for Failed result (business rule)")
    rejected("Constraints", "Defect resolved before it was reported", "INSERT INTO defects (execution_id,title,description,severity,priority_id,status_id,reported_by,reported_date,resolved_date) VALUES (4,'t','d','Minor',2,15,1,'2026-11-10','2026-11-01')", None, (3819, 1644), "date order (business rule)")

    stored = db.scalar("SELECT COUNT(*) FROM information_schema.routines WHERE routine_schema='automated_test_tracking' AND routine_type='PROCEDURE'")
    rec.case("Advanced objects", "Stored procedures exist (proposal requirement)", "information_schema.routines WHERE routine_type='PROCEDURE'",
             "at least 1 stored procedure", lambda: (stored >= 1, f"stored procedures found: {stored}"))
    views = db.scalar("SELECT COUNT(*) FROM information_schema.views WHERE table_schema='automated_test_tracking'")
    rec.case("Advanced objects", "Views exist (proposal: 'views, stored procedures, transactions')", "information_schema.views",
             "at least 1 view", lambda: (views >= 1, f"views found: {views}"))
    rec.case("Constraints", "A Closed defect without a closed date is rejected", "INSERT defects status Closed with closed_date NULL",
             "MySQL rejects it (a Closed defect must record when it was closed)",
             lambda: (lambda r: (not r[0], "ACCEPTED: a Closed defect with NULL closed_date was stored" if r[0] else r[1]))(
                 db.execute("INSERT INTO defects (execution_id,title,description,severity,priority_id,status_id,reported_by) VALUES (4,'closed no date','d','Minor',2,16,1)")))

    def must_be_rejected(area, title, sql, expected):
        rec.case(area, title, sql, expected,
                 lambda: (lambda r: (not r[0], "ACCEPTED: the statement changed the data" if r[0] else r[1]))(db.execute(sql)))

    # DEF-002 follow-up checks: the rule that a defect belongs to an execution with a Failed result,
    # for inserts (DB-089), moves, and changes to the result itself. Appended last so earlier test IDs keep their numbers.
    must_be_rejected("Constraints", "Moving a defect to an execution that did not fail",
                     "UPDATE defects SET execution_id = 1 WHERE defect_id = 1",
                     "MySQL rejects it (a defect needs a Failed execution)")
    must_be_rejected("Constraints", "Changing the result of an execution that has defects to Passed",
                     "UPDATE test_results SET status_id = (SELECT status_id FROM statuses WHERE category='RESULT' AND status_name='Passed') "
                     "WHERE execution_id = (SELECT execution_id FROM defects WHERE defect_id = 1)",
                     "MySQL rejects it (the result must stay Failed while defects exist)")
    must_be_rejected("Constraints", "Deleting the result of an execution that has defects",
                     "DELETE FROM test_results WHERE execution_id = (SELECT execution_id FROM defects WHERE defect_id = 1)",
                     "MySQL rejects it (a result with defects cannot be deleted)")
    must_be_rejected("Constraints", "Defect on an execution that has no result yet",
                     "INSERT INTO defects (execution_id,title,description,severity,priority_id,status_id,reported_by) VALUES (40,'t','d','Minor',2,12,1)",
                     "MySQL rejects it (an execution without a result is not a Failed execution)")

    db.reset_database(with_sample_data=True)  # leave the database in its clean sample state

    print()
    print(rec.summary())
    rec.write("DB_Test_Results")
    (db.ROOT / "docs" / "testing" / "_db_table.md").write_text(rec.markdown_table(), encoding="utf-8")
    return 0 if rec.failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
