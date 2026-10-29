# Sprint 3 Backend Foundation: Setup and Test Results

## Project Information

**Project:** Automated Test Tracking System  
**Course:** CSCI 695 – Advanced Database Systems  
**Sprint:** Sprint 3 – Database Implementation  
**GitHub Issue:** #17 – Build Flask models and establish the MySQL database connection  
**Owner:** Kendrick Kwiwongbaye  
**Reviewer:** Syed Aziz  
**Status:** Submitted for review  
**Builds on:** [Sprint 2 Flask Architecture and Database-Connection Plan](../design/Sprint_2_Flask_Architecture_and_Connection_Plan.md)

## 1. Summary

- The Flask application foundation has been built following the Sprint 2 architecture plan.
- Flask models exist for all 11 tables, with their relationships.
- The application connects to MySQL through the dedicated `att_app` account. Credentials are read from a private `.env` file that is never committed.
- 35 automated tests passed on MySQL 8.0.46. They cover the connection, the models matching the database tables, reading and writing sample data, and the database rules.
- The models follow the draft schema in `database/draft_schema.sql`, because the approved schema from issues #9 and #16 is not in the repository yet. When it is added, the tests in `tests/test_models_match_schema.py` will show any differences between the models and the approved tables (Section 8).

## 2. What Was Added

| Path | Purpose |
|---|---|
| `config.py` | Development, Testing, and Production settings. Reads private values from `.env`. |
| `run.py` | Starts the application with the configuration named in `APP_CONFIG`. |
| `requirements.txt` | Python packages with pinned versions. |
| `.env.example` | Template for the private `.env` file, with placeholder values. |
| `pytest.ini` | Settings for the automated tests. |
| `app/__init__.py` | The `create_app()` application factory. |
| `app/extensions.py` | Shared `db`, `login_manager`, and `csrf` objects. |
| `app/models/` | The 11 models: `Role`, `User`, `Priority`, `Status`, `Project`, `ProjectAssignment`, `TestEnvironment`, `TestCase`, `TestExecution`, `TestResult`, and `Defect`. |
| `app/routes/` | Registers route groups. A placeholder home page confirms the application is running; the real routes are added in Sprint 4 (issue #21). |
| `app/utils/cli.py` | `flask db-check` (tests the MySQL connection) and `flask create-admin` (creates the first Administrator). |
| `app/utils/errors.py` | Plain-text error responses until the error page templates are added in Sprint 4. |
| `database/draft_schema.sql` | The draft MySQL schema from Section 11 of the Sprint 2 plan. Used for local setup and testing until the approved schema is available. |
| `tests/` | 35 automated tests (Section 6). |

The `forms/`, `services/`, `templates/`, and `static/` folders from the Sprint 2 plan will be added in Sprints 4 and 5, when they have content.

## 3. Setup Instructions

These steps set up the backend on a team member's computer. Commands are shown for Windows; the macOS and Linux versions are noted where they differ.

**Required software:** Python 3.10 or newer, MySQL Community Server 8.0 or newer, MySQL Workbench, and Git. When installing Python on Windows, tick **Add python.exe to PATH**. Older Python versions, such as 3.8, are not supported by the pinned packages.

1. **Download the repository.**

   ```text
   git clone https://github.com/Olaniife/Automated-Test-Tracking-System.git
   cd Automated-Test-Tracking-System
   ```

2. **Create and activate a virtual environment** (a private copy of Python for this project).

   ```text
   python -m venv .venv
   .venv\Scripts\activate
   ```

   macOS and Linux: `source .venv/bin/activate`. If PowerShell blocks the activation script, run the same command in Command Prompt instead.

3. **Install the packages.**

   ```text
   pip install -r requirements.txt
   ```

4. **Create the database.** In MySQL Workbench, connect to your local server, open `database/draft_schema.sql`, and run the whole script (the lightning-bolt button). It creates the `automated_test_tracking` database, its 11 tables, and the lookup values. When the approved schema from the database team is available, run that script instead.

5. **Create the application's MySQL account.** In a Workbench SQL tab, run the following, using your own password:

   ```sql
   CREATE USER 'att_app'@'localhost' IDENTIFIED BY 'choose-a-local-password';
   GRANT SELECT, INSERT, UPDATE, DELETE, EXECUTE
       ON automated_test_tracking.* TO 'att_app'@'localhost';
   GRANT ALL PRIVILEGES
       ON automated_test_tracking_test.* TO 'att_app'@'localhost';
   ```

   The application only reads and writes records in the main database. The automated tests rebuild the separate test database each time they run, so the account has full access to that database only.

6. **Create the private settings file.** Copy `.env.example` to `.env` (Windows: `copy .env.example .env`; macOS and Linux: `cp .env.example .env`). Open `.env` and set `DB_PASSWORD` to the password from step 5. Set `SECRET_KEY` to a random value generated with:

   ```text
   python -c "import secrets; print(secrets.token_hex(32))"
   ```

7. **Check the connection.**

   ```text
   flask --app run db-check
   ```

   Expected result:

   ```text
   Connected to MySQL 8.0.xx
   Database: automated_test_tracking (11 tables)
   ```

8. **Run the automated tests.**

   ```text
   python -m pytest -v
   ```

   Expected result: `35 passed`.

9. **Create the first Administrator** (optional for now; needed in Sprint 4).

   ```text
   flask --app run create-admin
   ```

   The command asks for a username, email, name, and password. The password is hidden while typing and is stored only as a hash.

10. **Start the application.**

    ```text
    flask --app run run
    ```

    Open `http://127.0.0.1:5000`. The page shows "Automated Test Tracking System: backend is running."

### 3.1 Common problems

| Message | Cause | Fix |
|---|---|---|
| `'flask' is not recognized` or `No module named flask` | The virtual environment is not active | Run step 2's activate command again in the same window. |
| `Can't connect to MySQL server` | MySQL is not running | Start the MySQL service (on Windows, open **Services** and start **MySQL80**). |
| `Access denied for user 'att_app'` | Wrong password in `.env`, or the account was not created | Check `DB_PASSWORD`, then repeat step 5. If the message names `'att_app'@'127.0.0.1'`, create the account for host `'127.0.0.1'` as well. |
| `Unknown database 'automated_test_tracking'` | The schema has not been loaded | Repeat step 4. |
| `KeyError: 'SECRET_KEY'` (or another setting) | `.env` is missing or incomplete | Repeat step 6. |

## 4. Connection Configuration

### 4.1 Settings in `.env`

| Setting | Purpose | Example |
|---|---|---|
| `APP_CONFIG` | Which settings to use: `development`, `testing`, or `production` | `development` |
| `SECRET_KEY` | Signs sign-in sessions and form tokens | A 64-character random value |
| `DB_HOST` | MySQL server address | `localhost` |
| `DB_PORT` | MySQL server port | `3306` |
| `DB_NAME` | Main database | `automated_test_tracking` |
| `TEST_DB_NAME` | Database used by the automated tests. It must end in `_test`, or the tests refuse to run. | `automated_test_tracking_test` |
| `DB_USER` | MySQL account used by the application | `att_app` |
| `DB_PASSWORD` | Password for that account | Private |

### 4.2 How the connection is made

`config.py` builds the connection string from these settings:

```text
mysql+pymysql://<DB_USER>:<DB_PASSWORD>@<DB_HOST>:<DB_PORT>/<DB_NAME>?charset=utf8mb4
```

The password is encoded so that special characters work. Connections are checked before use (`pool_pre_ping`) and replaced every 280 seconds (`pool_recycle`), so the application recovers if MySQL closes an idle connection.

### 4.3 MySQL account permissions

| Database | Permissions for `att_app` | Reason |
|---|---|---|
| `automated_test_tracking` | `SELECT`, `INSERT`, `UPDATE`, `DELETE`, `EXECUTE` | Read and change records and call stored procedures. The application cannot create, change, or drop tables. |
| `automated_test_tracking_test` | All privileges | The tests drop and rebuild this database on every run. |

When MySQL runs inside Docker, as in the test environment in Section 5, connections arrive from the Docker network rather than from `localhost`. In that case, the account is created as `'att_app'@'%'` and `DB_HOST` is set to `127.0.0.1`.

### 4.4 Credential safety

- `.env` is listed in the repository's `.gitignore`. Git confirmed during testing that `.env` and the `.venv` folder are ignored.
- No password appears in any committed file. `.env.example` contains placeholders only.
- User passwords are stored only as Werkzeug hashes (`User.set_password()`).

## 5. Test Environment

| Item | Version |
|---|---|
| Platform | GitHub Codespaces (Linux) |
| Python | 3.14.2 |
| MySQL | 8.0.46 (official `mysql:8.0` Docker image) |
| Flask | 3.1.3 |
| Flask-SQLAlchemy | 3.1.1 |
| SQLAlchemy | 2.1.6 |
| PyMySQL | 1.2.3 |
| Flask-Login | 0.6.3 |
| Flask-WTF / WTForms | 1.3.0 / 3.3.1 |
| pytest | 9.2.0 |
| Test date | October 29, 2026 |

The setup followed Section 3, using the same draft schema, the same `att_app` permissions, and a `.env` file with generated values.

## 6. Test Results

### 6.1 Connection check

```text
$ flask --app run db-check
Connected to MySQL 8.0.46
Database: automated_test_tracking (11 tables)
```

### 6.2 Automated tests

**Result: 35 passed, 0 failed, in 4.10 seconds.**

| Test group | File | Tests | What the tests show | Result |
|---|---|---|---|---|
| Connection | `test_connection.py` | 4 | Flask connects to MySQL 8, the tests use the separate test database, `db-check` reports all 11 tables, and the home page responds. | Passed |
| Commands | `test_commands.py` | 1 | `create-admin` creates an Administrator with a hashed password and refuses a duplicate username. | Passed |
| Models match the schema | `test_models_match_schema.py` | 12 | Every table has a model. For each of the 11 tables, the columns, required columns, primary key, foreign keys, unique columns, and `CHECK` rules in the model match the database. | Passed |
| Lookup values | `test_lookup_values.py` | 3 | The four roles, the four result statuses (Passed, Failed, Blocked, Skipped), and the priority order match the requirements. | Passed |
| Read and write | `test_read_write.py` | 6 | A full record (user, project, member, environment, test case, execution, result, and defect) is saved and read back from MySQL through the relationships. Updates and deletes are saved, execution history is kept, passwords are hashed, and the sign-in loader finds users. | Passed |
| Database rules | `test_constraints.py` | 9 | MySQL rejects duplicate usernames, a project ending before it starts, an invalid severity, an invalid status category, a second result for one execution, and an execution in an environment that does not exist. Test cases and users with history cannot be deleted, and deleting a project removes its member assignments. | Passed |
| **Total** | | **35** | | **35 passed** |

### 6.3 Test output

```text
tests/test_commands.py::test_create_admin_command PASSED
tests/test_connection.py::test_connects_to_mysql PASSED
tests/test_connection.py::test_uses_the_test_database PASSED
tests/test_connection.py::test_db_check_command PASSED
tests/test_connection.py::test_home_page_responds PASSED
tests/test_constraints.py::test_duplicate_username_is_rejected PASSED
tests/test_constraints.py::test_project_cannot_end_before_it_starts PASSED
tests/test_constraints.py::test_invalid_severity_is_rejected PASSED
tests/test_constraints.py::test_invalid_status_category_is_rejected PASSED
tests/test_constraints.py::test_second_result_for_one_execution_is_rejected PASSED
tests/test_constraints.py::test_execution_needs_an_existing_environment PASSED
tests/test_constraints.py::test_test_case_with_executions_cannot_be_deleted PASSED
tests/test_constraints.py::test_user_with_history_cannot_be_deleted PASSED
tests/test_constraints.py::test_deleting_a_project_removes_its_member_assignments PASSED
tests/test_lookup_values.py::test_roles_match_the_requirements PASSED
tests/test_lookup_values.py::test_result_statuses_match_the_requirements PASSED
tests/test_lookup_values.py::test_priorities_are_in_order PASSED
tests/test_models_match_schema.py::test_every_table_has_a_model PASSED
tests/test_models_match_schema.py::test_model_matches_table[defects] PASSED
tests/test_models_match_schema.py::test_model_matches_table[priorities] PASSED
tests/test_models_match_schema.py::test_model_matches_table[project_assignments] PASSED
tests/test_models_match_schema.py::test_model_matches_table[projects] PASSED
tests/test_models_match_schema.py::test_model_matches_table[roles] PASSED
tests/test_models_match_schema.py::test_model_matches_table[statuses] PASSED
tests/test_models_match_schema.py::test_model_matches_table[test_cases] PASSED
tests/test_models_match_schema.py::test_model_matches_table[test_environments] PASSED
tests/test_models_match_schema.py::test_model_matches_table[test_executions] PASSED
tests/test_models_match_schema.py::test_model_matches_table[test_results] PASSED
tests/test_models_match_schema.py::test_model_matches_table[users] PASSED
tests/test_read_write.py::test_create_and_read_back_a_full_testing_record PASSED
tests/test_read_write.py::test_update_is_saved PASSED
tests/test_read_write.py::test_delete_is_saved PASSED
tests/test_read_write.py::test_execution_history_is_kept PASSED
tests/test_read_write.py::test_passwords_are_stored_as_hashes PASSED
tests/test_read_write.py::test_sign_in_loader_finds_the_user PASSED

============================== 35 passed in 4.10s ==============================
```

## 7. Findings

1. **The draft schema runs on MySQL 8.** The script from Section 11 of the Sprint 2 plan loaded on MySQL 8.0.46 without errors, and all of its keys and rules behaved as designed.
2. **Two kinds of database errors.** When a save breaks a `CHECK` rule (for example, an invalid severity), MySQL returns error 3819, which arrives in Flask as an `OperationalError`. Duplicate values, missing references, and blocked deletes arrive as an `IntegrityError`. The save logic in Sprint 4 must handle both, so that users see a clear message instead of an error page.
3. **SQLAlchemy 2.1 detail.** `URL.set(database=None)` keeps the existing database name instead of removing it. The test setup builds the server address explicitly instead. This matters to anyone writing scripts that connect to MySQL without choosing a database.

## 8. Dependencies

- **Approved schema (issues #9 and #16, Syed Aziz):** when the approved `database/schema.sql` is added, change `SCHEMA_FILE` in `tests/conftest.py` to point to it and run the tests. Any differences between the models and the approved tables will appear as failures in `tests/test_models_match_schema.py`, naming the table and column to update.
- **Sample data (issue #20, Abhishek Adile):** user passwords in sample data must be Werkzeug hashes. They can be created with `User.set_password()` or the `create-admin` command.
- **Templates (issue #18, Zulaykha Malik) and routes (issue #21):** build on this foundation in Sprint 4.
