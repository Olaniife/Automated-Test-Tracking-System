# Sprint 2 Flask Architecture and Database-Connection Plan

## Project Information

**Project:** Automated Test Tracking System  
**Course:** CSCI 695 – Advanced Database Systems  
**Sprint:** Sprint 2 – System and Database Design  
**GitHub Issue:** #11 – Design the Flask architecture and database-connection approach  
**Owner:** Kendrick Kwiwongbaye  
**Reviewer:** Syed Aziz  
**Status:** Submitted for review  
**Builds on:** [Sprint 1 Backend Setup Plan](../requirements/Sprint_1_Backend_Setup_Plan.md)

## 1. Purpose and Scope

The Sprint 1 Backend Setup Plan identified the backend requirements, the routes, and an initial folder structure. This document turns that plan into the application architecture that will be implemented in Sprint 3 (issue #17, Flask models and MySQL connection) and Sprint 4 (issue #21, authentication, routes, validation, and CRUD logic).

It defines:

1. The Flask application structure and required folders (Sections 2 and 3).
2. The files needed for configuration, routes, models, templates, and static resources (Section 4).
3. How Flask-SQLAlchemy connects the application to MySQL (Section 5).
4. How credentials and settings are stored without placing passwords in the source code (Section 6).
5. The required Python packages and the initial dependency list (Section 7).
6. How the proposed database entities map to Flask models (Section 8).
7. How authentication, role-based access, and input validation fit into the architecture (Section 9).
8. The points that must be confirmed against the approved relational schema (Section 10).
9. A draft MySQL schema script for the database team to reference (Section 11).

**Sources:** Project Proposal, Sprint 1 Requirements Specification and User Requirements workbook, use-case diagrams, GUI Requirements and Required Application Screens, Sprint 2 Design Package, and the Sprint 1 Backend Setup Plan.

**Dependency on the database design:** The [EER Model and Relational Schema](Sprint_2_EER_Model_and_Relational_Schema.md) (#9) and the [Data Dictionary and Normalization Review](Sprint_2_Data_Dictionary_and_Normalization_Review.md) (#14) are available in the repository. Section 8 records the original draft model mapping. Section 10 lists the design points to compare against those documents.

## 2. Architecture Overview

The proposal describes a database-driven web application with three main parts: a relational database, application logic, and a graphical user interface. Flask provides the application logic and connects the other two.

```mermaid
flowchart TB
    subgraph Browser["Web browser"]
        UI["HTML, CSS and Bootstrap pages"]
    end
    subgraph App["Flask application (Python)"]
        R["Routes (blueprints)"]
        SEC["Security: sign-in, permission checks, CSRF"]
        F["Forms and validation"]
        SV["Services: reports and predefined transactions"]
        M["Models (Flask-SQLAlchemy)"]
        T["Templates (Jinja2)"]
    end
    subgraph DB["MySQL Server"]
        TB["Tables, keys and constraints"]
        SP["Views and stored procedures"]
    end
    UI -->|"HTTP GET / POST"| R
    R --> SEC
    R --> F
    R --> SV
    R --> M
    SV --> M
    M -->|"PyMySQL driver"| TB
    SV -->|"CALL procedure"| SP
    R --> T
    T -->|"HTML page"| UI
```

| Layer | Parts | Responsibility |
|---|---|---|
| Presentation | Jinja2 templates, Bootstrap, CSS, JavaScript | Displays forms, tables, dashboards, and messages. Built with the GUI team (issues #12, #18, #22). |
| Routes | Flask blueprints | Receive each request, call the security checks and forms, read or change data, and choose the page to show. |
| Security | Flask-Login, permission decorator, Flask-WTF CSRF protection | Confirm the user is signed in, the user's role allows the action, and the form came from the application. |
| Forms and validation | Flask-WTF / WTForms | Check every submitted value on the server before anything is saved. |
| Services | Python functions in `app/services/` | Report queries, search, and predefined transactions that involve several tables or stored procedures (Sprint 5). |
| Data access | Flask-SQLAlchemy models and session | Represent each table as a Python class and send SQL to MySQL. |
| Database | MySQL Server | Stores all records and enforces keys, constraints, views, and stored procedures (issues #9 and #16). |

### 2.1 Request lifecycle example: recording a test result

1. A Tester opens `/executions/42/result`.
2. Flask-Login confirms the Tester is signed in. If not, the Tester is sent to the sign-in page.
3. The permission decorator confirms the Tester's role may record executions and results. If not, a 403 page is shown.
4. The route shows the result form. The status list offers only Passed, Failed, Blocked, and Skipped.
5. The Tester submits the form. Flask-WTF checks the CSRF token, then validates every field.
6. The route checks the business rules (for example, that execution 42 exists and does not already have a result).
7. The model objects are added to the database session and committed. If MySQL rejects the change, the session is rolled back and an error message is shown.
8. A success message is stored with `flash()`, and the browser is redirected to `/executions/42`. Redirecting after a successful form submission prevents the same result from being saved twice if the page is refreshed.
9. The execution details page is rendered. If the result is Failed, users who may create defects see a **Create defect** button.

## 3. Flask Application Structure and Folders

The structure follows the Sprint 1 plan, with three changes:

- `utils/permissions.py` keeps the whole permissions matrix in one place. Its `@permission_required` decorator replaces the `@role_required` decorator and `utils/decorators.py` file proposed in Sprint 1 (see Section 9.2).
- `utils/cli.py` adds setup commands.
- `templates/partials/` holds shared page pieces.

```text
Automated-Test-Tracking-System/
├── app/
│   ├── __init__.py              # create_app(): loads settings, starts extensions, registers routes
│   ├── extensions.py            # shared db, login_manager and csrf objects
│   ├── models/
│   │   ├── __init__.py          # imports every model so relationships resolve
│   │   ├── user.py              # Role, User
│   │   ├── lookup.py            # Priority, Status
│   │   ├── project.py           # Project, ProjectAssignment
│   │   ├── environment.py       # TestEnvironment
│   │   ├── test_case.py         # TestCase
│   │   ├── execution.py         # TestExecution, TestResult
│   │   └── defect.py            # Defect
│   ├── routes/
│   │   ├── __init__.py          # register_blueprints(app)
│   │   ├── auth.py
│   │   ├── dashboard.py
│   │   ├── users.py
│   │   ├── environments.py
│   │   ├── projects.py
│   │   ├── test_cases.py
│   │   ├── executions.py
│   │   ├── defects.py
│   │   ├── search.py            # Sprint 5
│   │   └── reports.py           # Sprint 5
│   ├── forms/
│   │   ├── auth_forms.py
│   │   ├── user_forms.py
│   │   ├── environment_forms.py
│   │   ├── project_forms.py
│   │   ├── test_case_forms.py
│   │   ├── execution_forms.py
│   │   └── defect_forms.py
│   ├── services/
│   │   ├── transactions.py      # multi-step predefined transactions (Sprint 5)
│   │   └── reports.py           # report queries (Sprint 5)
│   ├── utils/
│   │   ├── permissions.py       # permissions matrix and permission_required decorator
│   │   ├── errors.py            # 400 / 403 / 404 / 500 handlers
│   │   └── cli.py               # flask db-check, flask create-admin
│   ├── templates/
│   │   ├── base.html
│   │   ├── partials/            # _nav.html, _flash.html, _pagination.html
│   │   ├── auth/
│   │   ├── dashboard/
│   │   ├── users/
│   │   ├── environments/
│   │   ├── projects/
│   │   ├── test_cases/
│   │   ├── executions/
│   │   ├── defects/
│   │   ├── reports/
│   │   └── errors/
│   └── static/
│       ├── css/
│       ├── js/
│       └── img/
├── database/                    # SQL scripts from the database team (issue #16)
│   ├── schema.sql
│   ├── procedures.sql
│   └── sample_data.sql
├── tests/
├── docs/
├── config.py
├── run.py
├── requirements.txt
├── .env.example
├── .gitignore                   # already excludes .env, venv/ and instance/
└── README.md
```

## 4. Files for Configuration, Routes, Models, Templates, and Static Resources

### 4.1 Configuration and start-up files

| File | Purpose |
|---|---|
| `config.py` | Defines the Development, Testing, and Production settings. Reads private values from `.env`. |
| `.env` | Private settings on each member's computer (database password, secret key). Never committed. |
| `.env.example` | Committed template that shows which settings are needed, with placeholder values. |
| `run.py` | Entry point. Creates the application with the configuration named in `APP_CONFIG`. |
| `requirements.txt` | Python packages the application needs (Section 7). |
| `app/__init__.py` | The `create_app()` application factory. |
| `app/extensions.py` | Creates the shared `db`, `login_manager`, and `csrf` objects. |
| `app/utils/cli.py` | Command-line tools: `flask db-check` (tests the MySQL connection) and `flask create-admin` (creates the first Administrator). |

### 4.2 Route files (blueprints)

| Blueprint | File | URL prefix | Main pages |
|---|---|---|---|
| `auth` | `routes/auth.py` | — | Sign in, sign out |
| `dashboard` | `routes/dashboard.py` | — | Dashboard |
| `users` | `routes/users.py` | `/users` | User accounts and roles |
| `environments` | `routes/environments.py` | `/environments` | Test environments |
| `projects` | `routes/projects.py` | `/projects` | Projects and member assignments |
| `test_cases` | `routes/test_cases.py` | `/test-cases` | Test cases and execution history |
| `executions` | `routes/executions.py` | `/executions` | Executions and results |
| `defects` | `routes/defects.py` | `/defects` | Defects, assignment, and resolution |
| `search` | `routes/search.py` | `/search` | Search and filters (Sprint 5) |
| `reports` | `routes/reports.py` | `/reports` | The six approved reports (Sprint 5) |

The full list of routes and the roles allowed to use them is in Section 6 of the Sprint 1 Backend Setup Plan.

### 4.3 Model and form files

Each model file holds the classes for one area of the database (Section 8). Each form file holds the WTForms classes for the matching route file, so the validation rules for a page are kept next to each other.

### 4.4 Templates

| Template | Purpose |
|---|---|
| `base.html` | Shared layout: header, navigation menu, flash messages, and Bootstrap files. Defines the blocks `title`, `content`, and `scripts`. |
| `partials/_nav.html` | Navigation menu. Shows only the links the signed-in user's role may use. |
| `partials/_flash.html` | Success, warning, and error messages. |
| `partials/_pagination.html` | Page numbers for long tables. |
| `<area>/list.html` | Searchable table of records (for example, `projects/list.html`). |
| `<area>/detail.html` | One record with its related records. |
| `<area>/form.html` | Shared add and edit form. |
| `auth/login.html`, `dashboard/index.html` | Sign-in page and dashboard. |
| `errors/403.html`, `errors/404.html`, `errors/500.html` | Error pages. |

Every page template extends `base.html`. The GUI team's templates (issue #18) will use the same block names and file names so that the routes can render them without changes.

### 4.5 Static resources

| Folder | Contents |
|---|---|
| `static/css/` | `style.css` for project styles on top of Bootstrap. |
| `static/js/` | `main.js` for small page behaviours such as delete confirmations. |
| `static/img/` | Logo and icons. |

Bootstrap is loaded in `base.html`. All other styles and scripts live in these folders.

## 5. Connecting Flask to MySQL with Flask-SQLAlchemy

### 5.1 Connection process

1. `run.py` calls `create_app()`.
2. `create_app()` loads the chosen configuration from `config.py`, which reads the database settings from `.env` and builds the connection string:
   `mysql+pymysql://<user>:<password>@<host>:<port>/<database>?charset=utf8mb4`
3. `db.init_app(app)` attaches Flask-SQLAlchemy to the application.
4. The first time a page reads or writes data, SQLAlchemy opens a connection to MySQL through the PyMySQL driver and keeps it in a connection pool for reuse.
5. During each request, routes use `db.session` to read and change records. Flask-SQLAlchemy closes the session automatically when the request ends.

### 5.2 Application factory and extensions

`app/extensions.py`:

```python
from flask_login import LoginManager
from flask_sqlalchemy import SQLAlchemy
from flask_wtf import CSRFProtect

db = SQLAlchemy()
login_manager = LoginManager()
login_manager.login_view = "auth.login"
csrf = CSRFProtect()
```

`app/__init__.py`:

```python
from flask import Flask

from config import config_by_name
from app.extensions import csrf, db, login_manager


def create_app(config_name="development"):
    app = Flask(__name__)
    app.config.from_object(config_by_name[config_name])

    db.init_app(app)
    login_manager.init_app(app)
    csrf.init_app(app)

    from app import models  # noqa: F401  (registers every model)
    from app.routes import register_blueprints
    from app.utils.cli import register_commands
    from app.utils.errors import register_error_handlers

    register_blueprints(app)
    register_error_handlers(app)
    register_commands(app)
    return app
```

`run.py`:

```python
import os

from app import create_app

app = create_app(os.getenv("APP_CONFIG", "development"))
```

### 5.3 Sessions and transactions

- **Single changes:** a route adds or changes model objects, then calls `db.session.commit()`.
- **Errors:** if MySQL rejects a change (for example, a duplicate value or a missing foreign key), the route calls `db.session.rollback()`, keeps the user on the form, and shows a clear message. Nothing is partly saved.
- **Predefined transactions:** actions that change several tables (for example, recording a failed execution, its result, and a new defect) are saved with one `commit()`, so either all of the changes are saved or none of them are.
- **Stored procedures and views:** report and transaction procedures from the database team are called through the same connection:

```python
from sqlalchemy import text

db.session.execute(text("CALL procedure_name(:project_id)"), {"project_id": 3})
```

### 5.4 Connection pool settings

| Setting | Value | Reason |
|---|---|---|
| `pool_pre_ping` | `True` | Tests each pooled connection before use and reconnects if MySQL has closed it. |
| `pool_recycle` | `280` seconds | Replaces connections regularly so the application never uses one that MySQL has timed out. |
| Pool size | SQLAlchemy default (5 connections, up to 10 extra when busy) | More than enough for a class project and demonstration. |

### 5.5 Verifying the connection

`app/utils/cli.py` will provide a connection check that every member can run after setup:

```python
import click
from sqlalchemy import text

from app.extensions import db


def register_commands(app):
    @app.cli.command("db-check")
    def db_check():
        """Confirm that Flask can reach MySQL."""
        version = db.session.execute(text("SELECT VERSION()")).scalar()
        click.echo(f"Connected to MySQL {version}")
```

Run it with `flask --app run db-check`. Sprint 3 will also confirm that each model can read sample data and that insert, update, and delete operations work.

### 5.6 Handling connection problems

| Problem | What the user sees | What the team sees |
|---|---|---|
| MySQL is not running or the password is wrong | A friendly 500 error page | The full error in the terminal running Flask |
| A setting is missing from `.env` | The application does not start | An error naming the missing setting |
| A save breaks a database rule (duplicate, missing reference, invalid value) | The form again, with a clear message | The rolled-back error in the log |

## 6. Storing Credentials and Configuration Securely

### 6.1 What is kept private

| Setting | Private? | Where it lives |
|---|---|---|
| `SECRET_KEY` (signs sign-in sessions and CSRF tokens) | Yes | `.env` |
| `DB_PASSWORD` | Yes | `.env` |
| `DB_USER`, `DB_HOST`, `DB_PORT`, `DB_NAME`, `TEST_DB_NAME`, `APP_CONFIG` | No, but set per computer | `.env` |
| Settings that never change between computers | No | `config.py` |

### 6.2 `.env.example` (committed)

```text
APP_CONFIG=development
SECRET_KEY=replace-with-a-long-random-value
DB_HOST=localhost
DB_PORT=3306
DB_NAME=automated_test_tracking
TEST_DB_NAME=automated_test_tracking_test
DB_USER=att_app
DB_PASSWORD=replace-with-your-local-password
```

Each member copies this file to `.env` and enters their own values. The repository's `.gitignore` already excludes `.env`.

A secret key can be generated with:

```text
python -c "import secrets; print(secrets.token_hex(32))"
```

### 6.3 `config.py`

```python
import os
from urllib.parse import quote_plus

from dotenv import load_dotenv

load_dotenv()  # reads the private .env file


def database_uri(database_name):
    user = os.environ["DB_USER"]
    password = quote_plus(os.environ["DB_PASSWORD"])
    host = os.getenv("DB_HOST", "localhost")
    port = os.getenv("DB_PORT", "3306")
    return f"mysql+pymysql://{user}:{password}@{host}:{port}/{database_name}?charset=utf8mb4"


class Config:
    SECRET_KEY = os.environ["SECRET_KEY"]
    SQLALCHEMY_DATABASE_URI = database_uri(os.environ["DB_NAME"])
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {"pool_pre_ping": True, "pool_recycle": 280}
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"


class DevelopmentConfig(Config):
    DEBUG = True


class TestingConfig(Config):
    TESTING = True
    SQLALCHEMY_DATABASE_URI = database_uri(
        os.getenv("TEST_DB_NAME", "automated_test_tracking_test")
    )
    WTF_CSRF_ENABLED = False  # lets automated tests submit forms


class ProductionConfig(Config):
    DEBUG = False
    SESSION_COOKIE_SECURE = True  # only send the session cookie over HTTPS


config_by_name = {
    "development": DevelopmentConfig,
    "testing": TestingConfig,
    "production": ProductionConfig,
}
```

`quote_plus()` makes passwords that contain characters such as `@` or `#` work in the connection string. If `SECRET_KEY` or a database setting is missing, the application stops at start-up with an error naming the missing setting instead of running with an empty value.

### 6.4 Rules for the team

1. Never type a real password into a Python file, SQL script, issue, commit message, or screenshot.
2. Use the dedicated `att_app` MySQL account described in the Sprint 1 plan, not `root`. The same account is granted access to the test database.
3. Use a different `SECRET_KEY` on every computer and in any online deployment.
4. If a password is ever committed by mistake, change that password immediately. Deleting the file afterwards does not remove it from the repository history.
5. Sample data must not contain real passwords. User passwords in sample data are stored only as hashes (Section 9.1).
6. If the application is deployed online, the same settings are entered in the hosting service's environment settings instead of a `.env` file.

## 7. Python Packages and Initial Dependency List

| Package | Purpose | Used from |
|---|---|---|
| Flask | Web framework: routes, templates, sessions, command-line tools | Sprint 3 |
| Flask-SQLAlchemy | Connects Flask to MySQL and maps tables to Python models | Sprint 3 |
| PyMySQL | MySQL driver used by SQLAlchemy | Sprint 3 |
| cryptography | Required by PyMySQL for MySQL 8's default password authentication | Sprint 3 |
| python-dotenv | Loads private settings from `.env` | Sprint 3 |
| Flask-Login | Sign-in sessions and protected pages | Sprint 4 |
| Flask-WTF | Server-side form validation and CSRF protection (installs WTForms) | Sprint 4 |
| email-validator | Checks email addresses in user forms | Sprint 4 |
| pytest | Automated tests for routes and models | Sprint 4 |

Werkzeug (password hashing), Jinja2 (templates), Click (command-line tools), and SQLAlchemy are installed automatically with the packages above.

Initial dependency list for `requirements.txt`:

```text
Flask>=3.0
Flask-SQLAlchemy>=3.1
PyMySQL>=1.1
cryptography
python-dotenv>=1.0
Flask-Login>=0.6.3
Flask-WTF>=1.2
email-validator>=2.0
pytest>=8.0
```

Exact versions will be pinned in Sprint 3 (issue #17), after the installation has been tested on members' computers.

## 8. Mapping the Database Entities to Flask Models

### 8.1 Proposed entities and relationships

```mermaid
erDiagram
    ROLES ||--o{ USERS : "is given to"
    USERS ||--o{ PROJECT_ASSIGNMENTS : "is assigned through"
    PROJECTS ||--o{ PROJECT_ASSIGNMENTS : "has members through"
    USERS ||--o{ PROJECTS : creates
    PROJECTS ||--o{ TEST_CASES : contains
    USERS ||--o{ TEST_CASES : creates
    TEST_CASES ||--o{ TEST_EXECUTIONS : "is run in"
    TEST_ENVIRONMENTS ||--o{ TEST_EXECUTIONS : "is used by"
    USERS ||--o{ TEST_EXECUTIONS : performs
    TEST_EXECUTIONS ||--o| TEST_RESULTS : produces
    TEST_EXECUTIONS ||--o{ DEFECTS : exposes
    USERS ||--o{ DEFECTS : "reports or is assigned"
    PRIORITIES ||--o{ TEST_CASES : ranks
    PRIORITIES ||--o{ DEFECTS : ranks
    STATUSES ||--o{ PROJECTS : describes
    STATUSES ||--o{ TEST_CASES : describes
    STATUSES ||--o{ TEST_RESULTS : classifies
    STATUSES ||--o{ DEFECTS : tracks
```

### 8.2 Entity-to-model map

| Entity (proposal) | MySQL table | Flask model | File | Main relationships |
|---|---|---|---|---|
| User roles | `roles` | `Role` | `models/user.py` | One role is given to many users |
| Users | `users` | `User` | `models/user.py` | Belongs to one role; assigned to many projects; performs executions; reports and is assigned defects |
| Priorities | `priorities` | `Priority` | `models/lookup.py` | Used by test cases and defects |
| Statuses | `statuses` | `Status` | `models/lookup.py` | Used by projects, test cases, test results, and defects |
| Projects | `projects` | `Project` | `models/project.py` | Has many test cases and many members |
| Project assignments | `project_assignments` | `ProjectAssignment` | `models/project.py` | Links users and projects (many-to-many) |
| Test environments | `test_environments` | `TestEnvironment` | `models/environment.py` | Used by many executions |
| Test cases | `test_cases` | `TestCase` | `models/test_case.py` | Belongs to one project; has many executions |
| Test executions | `test_executions` | `TestExecution` | `models/execution.py` | One test case, one environment, one tester; has one result and any number of defects |
| Test results | `test_results` | `TestResult` | `models/execution.py` | Belongs to one execution |
| Defects | `defects` | `Defect` | `models/defect.py` | Comes from one failed execution; reported by one user; assigned to one developer |

### 8.3 Proposed columns

The column lists below come from the fields named in the proposal, the functional requirements, and the GUI screen list. They will be replaced by the names and types in the approved schema where they differ. Every table uses an auto-increment integer primary key unless noted.

**`roles`** — `role_id` (PK); `role_name` VARCHAR(50), required, unique (Administrator, Test Manager, Tester, Developer); `description` VARCHAR(255).

**`users`** — `user_id` (PK); `role_id` (FK → roles), required; `first_name`, `last_name` VARCHAR(50), required; `username` VARCHAR(50), required, unique; `email` VARCHAR(255), required, unique; `password_hash` VARCHAR(255), required; `is_active` BOOLEAN, default true (account status); `created_at`, `updated_at` DATETIME.

**`priorities`** — `priority_id` (PK); `priority_name` VARCHAR(20), required, unique (Low, Medium, High, Critical); `sort_order` TINYINT, required.

**`statuses`** — `status_id` (PK); `category` VARCHAR(20), required (PROJECT, TEST_CASE, RESULT, DEFECT); `status_name` VARCHAR(30), required; unique together (`category`, `status_name`). Result statuses: Passed, Failed, Blocked, Skipped. Example project statuses: Planned, Active, On Hold, Completed. Example test case statuses: Draft, Active, Inactive. Example defect statuses: Open, Assigned, In Progress, Resolved, Closed, Reopened.

**`projects`** — `project_id` (PK); `project_name` VARCHAR(100), required, unique; `description` TEXT; `start_date` DATE, required; `end_date` DATE; `status_id` (FK → statuses), required; `created_by` (FK → users), required; `created_at` DATETIME.

**`project_assignments`** — `project_id` (FK → projects) and `user_id` (FK → users) together form the primary key; `responsibility` VARCHAR(100) (for example, "Lead tester"); `assigned_at` DATETIME.

**`test_environments`** — `environment_id` (PK); `environment_name` VARCHAR(100), required, unique; `operating_system` VARCHAR(50), required; `browser` VARCHAR(50); `software_version` VARCHAR(50); `configuration` TEXT; `is_active` BOOLEAN, default true.

**`test_cases`** — `test_case_id` (PK); `project_id` (FK → projects), required; `case_code` VARCHAR(20), required (for example, TC-001), unique within a project; `title` VARCHAR(150), required; `description` TEXT, required; `expected_result` TEXT, required; `priority_id` (FK → priorities), required; `status_id` (FK → statuses), required; `created_by` (FK → users), required; `created_at`, `updated_at` DATETIME.

**`test_executions`** — `execution_id` (PK); `test_case_id` (FK → test_cases), required; `environment_id` (FK → test_environments), required; `executed_by` (FK → users), required; `execution_date` DATETIME, required; `configuration_notes` TEXT; `created_at` DATETIME.

**`test_results`** — `result_id` (PK); `execution_id` (FK → test_executions), required, unique (one result per execution); `status_id` (FK → statuses), required; `actual_result` TEXT, required; `notes` TEXT; `recorded_at` DATETIME.

**`defects`** — `defect_id` (PK); `execution_id` (FK → test_executions), required; `title` VARCHAR(150), required; `description` TEXT, required; `severity` VARCHAR(20), required, limited to Critical, Major, Minor, or Trivial; `priority_id` (FK → priorities), required; `status_id` (FK → statuses), required; `reported_by` (FK → users), required; `assigned_to` (FK → users); `corrective_action` TEXT; `resolution_notes` TEXT; `reported_date` DATETIME, required; `assigned_date`, `resolved_date`, `closed_date` DATETIME.

Foreign keys are proposed with `ON DELETE RESTRICT`, so a record that other records depend on (for example, a test case with executions) cannot be deleted by accident. The application shows a clear message instead and offers to mark the record inactive. The one exception is `project_assignments.project_id`, which uses `ON DELETE CASCADE`: when a project with no test cases is deleted, its member assignments are removed with it.

Section 11 contains these tables as a MySQL script.

### 8.4 Example models

The models describe tables that the database team's SQL scripts create. They do not create or change tables themselves.

```python
from app.extensions import db


class TestExecution(db.Model):
    __tablename__ = "test_executions"
    __test__ = False  # stops pytest from mistaking this model for a test class

    execution_id = db.Column(db.Integer, primary_key=True)
    test_case_id = db.Column(
        db.Integer, db.ForeignKey("test_cases.test_case_id"), nullable=False
    )
    environment_id = db.Column(
        db.Integer, db.ForeignKey("test_environments.environment_id"), nullable=False
    )
    executed_by = db.Column(db.Integer, db.ForeignKey("users.user_id"), nullable=False)
    execution_date = db.Column(db.DateTime, nullable=False)
    configuration_notes = db.Column(db.Text)
    created_at = db.Column(db.DateTime, nullable=False, server_default=db.func.now())

    test_case = db.relationship("TestCase", back_populates="executions")
    environment = db.relationship("TestEnvironment", back_populates="executions")
    tester = db.relationship("User", back_populates="executions")
    result = db.relationship("TestResult", back_populates="execution", uselist=False)
    defects = db.relationship("Defect", back_populates="execution")


class TestResult(db.Model):
    __tablename__ = "test_results"
    __test__ = False

    result_id = db.Column(db.Integer, primary_key=True)
    execution_id = db.Column(
        db.Integer,
        db.ForeignKey("test_executions.execution_id"),
        nullable=False,
        unique=True,
    )
    status_id = db.Column(db.Integer, db.ForeignKey("statuses.status_id"), nullable=False)
    actual_result = db.Column(db.Text, nullable=False)
    notes = db.Column(db.Text)
    recorded_at = db.Column(db.DateTime, nullable=False, server_default=db.func.now())

    execution = db.relationship("TestExecution", back_populates="result")
    status = db.relationship("Status")
```

Model conventions:

- `__tablename__` and column names match the approved schema exactly.
- Each relationship is defined on both sides with `back_populates`, so related records can be reached in either direction (for example, `test_case.executions` and `execution.test_case`).
- `Defect` has two links to `User` (`reported_by` and `assigned_to`), so each relationship names its foreign key explicitly.
- Models whose names start with `Test` include `__test__ = False` so the automated test tool does not try to run them.

### 8.5 Business rules enforced by the application

| Rule | Requirement |
|---|---|
| A result status must be Passed, Failed, Blocked, or Skipped. | FR-09 |
| Each execution has at most one result. Running a test again creates a new execution, so earlier results are kept. | FR-08 |
| A defect can be created only from an execution whose result is Failed. | FR-10 |
| Only users with the Developer role can be assigned to a defect. | FR-10, FR-11 |
| A Developer can update resolution details only on defects assigned to them. | FR-11 |
| New executions can use only active test cases and active environments. Inactive ones remain visible in history. | FR-07, FR-08 |
| Deactivated users cannot sign in, but their past records remain. | FR-03 |
| A test case code is unique within its project. A project's end date cannot be before its start date. | FR-14 |

## 9. Authentication, Role-Based Access, and Input Validation

### 9.1 Authentication

- **Sign-in:** users sign in with their username or email and password (GUI screen 3.1). The same message, "Invalid username/email or password," is shown for any failure so the page does not reveal which accounts exist.
- **Password storage:** passwords are stored only as hashes created with Werkzeug's `generate_password_hash()` and checked with `check_password_hash()`.
- **Sessions:** Flask-Login keeps the user signed in with a session cookie signed by `SECRET_KEY`. The `User` model uses Flask-Login's `UserMixin`, returns `user_id` from `get_id()`, and uses `is_active` so deactivated accounts cannot sign in.
- **Protected pages:** every page except sign-in requires a signed-in user. Signed-out users are redirected to the sign-in page.
- **First Administrator:** there is no public registration page (FR-03). The first Administrator is created with `flask --app run create-admin`, which asks for the password at the keyboard so that no password is stored in code or sample data. That Administrator then creates the other accounts.

### 9.2 Role-based access

The approved permissions matrix is stored once in `app/utils/permissions.py`. Routes, the navigation menu, and buttons all read from it, so a change to the matrix needs only one edit.

```python
from functools import wraps

from flask import abort
from flask_login import current_user, login_required

ALL_ROLES = {"Administrator", "Test Manager", "Tester", "Developer"}

PERMISSIONS = {
    "manage_users": {"Administrator"},
    "view_environments": ALL_ROLES,
    "manage_environments": {"Administrator"},
    "manage_projects": {"Administrator", "Test Manager"},
    "manage_test_cases": {"Administrator", "Tester"},
    "record_executions": {"Administrator", "Tester"},
    "create_defects": {"Administrator", "Tester"},
    "assign_defects": {"Administrator", "Test Manager"},
    "update_defect_resolution": {"Administrator", "Developer"},
    "search_records": ALL_ROLES,
    "view_reports": ALL_ROLES,
    "generate_reports": {"Administrator", "Test Manager"},
}


def permission_required(permission):
    """Allow the page only if the signed-in user's role has this permission."""

    def decorator(view):
        @wraps(view)
        @login_required
        def wrapped(*args, **kwargs):
            if current_user.role.role_name not in PERMISSIONS[permission]:
                abort(403)
            return view(*args, **kwargs)

        return wrapped

    return decorator
```

| Permissions matrix row | Permission name | Administrator | Test Manager | Tester | Developer |
|---|---|---|---|---|---|
| Manage users and roles | `manage_users` | ✅ | — | — | — |
| Manage test environments | `manage_environments` / `view_environments` | ✅ | View | View | View |
| Create projects and assignments | `manage_projects` | ✅ | ✅ | — | — |
| Create and maintain test cases | `manage_test_cases` | ✅ | View | ✅ | View |
| Record executions and results | `record_executions` | ✅ | Monitor | ✅ | View |
| Create defects | `create_defects` | ✅ | View | ✅ | — |
| Assign defects | `assign_defects` | ✅ | ✅ | — | — |
| Update defect resolution | `update_defect_resolution` | ✅ | Monitor | — | ✅ |
| Search and filter records | `search_records` | ✅ | ✅ | ✅ | ✅ |
| Generate reports | `generate_reports` / `view_reports` | ✅ | ✅ | View | View |

"View" and "Monitor" mean the role can open the list and detail pages for those records but does not see the add, edit, or delete buttons. Rules that depend on a specific record, such as a Developer updating only defects assigned to them, are checked inside the route after the permission check.

Example route:

```python
@bp.route("/<int:defect_id>/assign", methods=["GET", "POST"])
@permission_required("assign_defects")
def assign_defect(defect_id):
    ...
```

### 9.3 Input validation

Validation happens in four layers. Each layer catches problems the one before it cannot.

| Layer | Tool | Examples | Purpose |
|---|---|---|---|
| 1. Browser | HTML input types and `required`, Bootstrap styling | Required fields, email format, date pickers, maximum lengths | Quick feedback. Not relied on, because it can be bypassed. |
| 2. Server forms | Flask-WTF / WTForms | `DataRequired`, `Length`, `Email`; status lists limited to valid values; end date not before start date; execution date not in the future; unique username, email, project name, and test case code | The main check on every submitted form (FR-14). |
| 3. Business rules | Route and service functions | The rules in Section 8.5, such as creating a defect only from a failed execution | Rules that involve more than one table or the user's role. |
| 4. Database | MySQL constraints | `NOT NULL`, `UNIQUE`, foreign keys, `CHECK` | The final safety net. A rejected change is rolled back and the user sees a clear message. |

All forms include a CSRF token through Flask-WTF, so another website cannot submit forms on a signed-in user's behalf. MySQL enforces `CHECK` constraints from version 8.0.16 onward.

### 9.4 Messages and error pages

| Situation | Response |
|---|---|
| Successful save | Green success message and redirect to the record |
| Validation error | Form shown again with the message next to the field |
| Missing or expired CSRF token | 400 page asking the user to reload the form |
| Role not allowed | 403 page |
| Record not found | 404 page |
| Unexpected error | 500 page; details are written to the server log only |

## 10. Coordination with the Approved Database Design

Compare the draft Flask model mapping in Section 8 with the [EER Model and Relational Schema](Sprint_2_EER_Model_and_Relational_Schema.md) (#9) and the [Data Dictionary](Data_Dictionary.md) (#14). Use the table below to check table and column names, keys, relationships, constraints, and deletion rules. Record any confirmed differences and the changes needed in the model plan.

| # | Design point | This plan proposes | To confirm with the approved schema |
|---|---|---|---|
| 1 | Table and key names | Plural snake_case tables (`test_cases`) and `<entity>_id` primary keys | Exact table and column names |
| 2 | Statuses | One `statuses` table with a `category` column | Or a separate status table for each entity, which would let the database itself stop a project from using a defect status |
| 3 | Executions and results | Separate tables, one result per execution | Or one result table row per execution step, or a single combined table |
| 4 | Defect link | `defects.execution_id` | Or a link to `test_results.result_id` |
| 5 | Severity | A column limited to four values by a `CHECK` constraint | Or a `severities` lookup table |
| 6 | Project membership | `project_assignments` with a two-column primary key | Extra fields such as who made the assignment |
| 7 | Inactive records | `is_active` on users and environments; an Inactive status for test cases | Same approach in the schema |
| 8 | Deleting records | `ON DELETE RESTRICT` on all foreign keys except `project_assignments.project_id` (`ON DELETE CASCADE`) | Any table that should use a different rule |
| 9 | Database name and character set | `automated_test_tracking`, `utf8mb4` | Final names |
| 10 | Stored procedures and views | Called through `db.session.execute()` | Names and parameters planned for Sprint 3 and Sprint 5 |

The column details in Section 8.3 are also shared with Abhishek Adile for the data dictionary (issue #14), and sample data (issue #20) should store user passwords as Werkzeug hashes.

### Comparison with the Sprint 2 EER model and relational schema (#9)

- The two documents agree on the 11 tables, the composite key for project assignments, and the foreign-key delete rules.
- In Section 8.2, describe a test execution as having **zero or one result**. Both diagrams and the unique constraint on `test_results.execution_id` support this rule.
- In the EER diagram for #9, show that a defect may have **zero or one assigned developer**. The relational schema allows `defects.assigned_to` to be null, and the business rules confirm that assignment is optional.

### Comparison with the Sprint 2 normalization review (#14)

The normalization review covers the same 11 tables as the Flask model plan and reports that all 11 meet Third Normal Form. It confirms the composite key on `project_assignments` and the unique `test_results.execution_id` constraint, which allows at most one result per execution.

The review identifies three integrity rules that still need a decision: which status category each record can use (DEF-001), whether the database should enforce that defects link only to failed executions (DEF-002), and how defect dates should align with status (DEF-003). These items are pending Syed Aziz's decision. Column-level verification against `Data_Dictionary.md` is still pending.

## 11. Draft MySQL Schema Script

The script below turns the tables proposed in Section 8.3 into MySQL statements. It is a starting point for the EER model and relational schema in issue #9, not the approved schema. The database team owns the final design and can change any table, column, or constraint.

**Opening it as an EER diagram in MySQL Workbench:**

1. Save the script as `draft_schema.sql`.
2. In MySQL Workbench, choose **File → New Model**.
3. Choose **File → Import → Reverse Engineer MySQL Create Script**, select `draft_schema.sql`, and tick **Place imported objects on a diagram**.
4. Workbench draws the tables and their relationships as an EER diagram that can be edited and exported.

**Running it on a MySQL server:** open the script in a SQL tab and run it. It creates the `automated_test_tracking` database, the 11 tables, and the lookup values for roles, priorities, and statuses. It requires MySQL 8.0.16 or newer, because earlier versions do not enforce `CHECK` constraints.

**Testing status:** the tables and columns were checked against Section 8.3, and each key and constraint was tested with valid and invalid sample records, for example a duplicate username, an invalid severity, a project that ends before it starts, a second result for the same execution, and deleting a test case that has executions. The script was then run on MySQL 8.0.46 during Sprint 3 testing and loaded without errors (see the [Sprint 3 Backend Setup and Test Results](../setup/Sprint_3_Backend_Setup_and_Test_Results.md)).

```sql
-- Automated Test Tracking System: draft MySQL schema
-- Source: Sprint 2 Flask Architecture and Database-Connection Plan, Section 8.3.
-- Draft for reference by the database design (issue #9). Not the approved schema.
-- Requires MySQL 8.0.16 or newer (CHECK constraints are enforced from 8.0.16).

CREATE DATABASE IF NOT EXISTS automated_test_tracking
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_0900_ai_ci;

USE automated_test_tracking;

-- ---------------------------------------------------------------
-- Lookup tables
-- ---------------------------------------------------------------

CREATE TABLE roles (
    role_id      INT          NOT NULL AUTO_INCREMENT,
    role_name    VARCHAR(50)  NOT NULL,
    description  VARCHAR(255) NULL,
    CONSTRAINT pk_roles PRIMARY KEY (role_id),
    CONSTRAINT uq_roles_role_name UNIQUE (role_name)
) ENGINE = InnoDB;

CREATE TABLE priorities (
    priority_id    INT         NOT NULL AUTO_INCREMENT,
    priority_name  VARCHAR(20) NOT NULL,
    sort_order     TINYINT     NOT NULL,
    CONSTRAINT pk_priorities PRIMARY KEY (priority_id),
    CONSTRAINT uq_priorities_priority_name UNIQUE (priority_name)
) ENGINE = InnoDB;

CREATE TABLE statuses (
    status_id    INT         NOT NULL AUTO_INCREMENT,
    category     VARCHAR(20) NOT NULL,
    status_name  VARCHAR(30) NOT NULL,
    CONSTRAINT pk_statuses PRIMARY KEY (status_id),
    CONSTRAINT uq_statuses_category_name UNIQUE (category, status_name),
    CONSTRAINT ck_statuses_category
        CHECK (category IN ('PROJECT', 'TEST_CASE', 'RESULT', 'DEFECT'))
) ENGINE = InnoDB;

-- ---------------------------------------------------------------
-- Users and projects
-- ---------------------------------------------------------------

CREATE TABLE users (
    user_id        INT          NOT NULL AUTO_INCREMENT,
    role_id        INT          NOT NULL,
    first_name     VARCHAR(50)  NOT NULL,
    last_name      VARCHAR(50)  NOT NULL,
    username       VARCHAR(50)  NOT NULL,
    email          VARCHAR(255) NOT NULL,
    password_hash  VARCHAR(255) NOT NULL,
    is_active      BOOLEAN      NOT NULL DEFAULT TRUE,
    created_at     DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at     DATETIME     NULL ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT pk_users PRIMARY KEY (user_id),
    CONSTRAINT uq_users_username UNIQUE (username),
    CONSTRAINT uq_users_email UNIQUE (email),
    CONSTRAINT fk_users_role FOREIGN KEY (role_id)
        REFERENCES roles (role_id) ON DELETE RESTRICT
) ENGINE = InnoDB;

CREATE TABLE projects (
    project_id    INT          NOT NULL AUTO_INCREMENT,
    project_name  VARCHAR(100) NOT NULL,
    description   TEXT         NULL,
    start_date    DATE         NOT NULL,
    end_date      DATE         NULL,
    status_id     INT          NOT NULL,
    created_by    INT          NOT NULL,
    created_at    DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT pk_projects PRIMARY KEY (project_id),
    CONSTRAINT uq_projects_project_name UNIQUE (project_name),
    CONSTRAINT ck_projects_dates CHECK (end_date IS NULL OR end_date >= start_date),
    CONSTRAINT fk_projects_status FOREIGN KEY (status_id)
        REFERENCES statuses (status_id) ON DELETE RESTRICT,
    CONSTRAINT fk_projects_created_by FOREIGN KEY (created_by)
        REFERENCES users (user_id) ON DELETE RESTRICT
) ENGINE = InnoDB;

CREATE TABLE project_assignments (
    project_id      INT          NOT NULL,
    user_id         INT          NOT NULL,
    responsibility  VARCHAR(100) NULL,
    assigned_at     DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT pk_project_assignments PRIMARY KEY (project_id, user_id),
    CONSTRAINT fk_assignments_project FOREIGN KEY (project_id)
        REFERENCES projects (project_id) ON DELETE CASCADE,
    CONSTRAINT fk_assignments_user FOREIGN KEY (user_id)
        REFERENCES users (user_id) ON DELETE RESTRICT
) ENGINE = InnoDB;

-- ---------------------------------------------------------------
-- Test environments and test cases
-- ---------------------------------------------------------------

CREATE TABLE test_environments (
    environment_id    INT          NOT NULL AUTO_INCREMENT,
    environment_name  VARCHAR(100) NOT NULL,
    operating_system  VARCHAR(50)  NOT NULL,
    browser           VARCHAR(50)  NULL,
    software_version  VARCHAR(50)  NULL,
    configuration     TEXT         NULL,
    is_active         BOOLEAN      NOT NULL DEFAULT TRUE,
    CONSTRAINT pk_test_environments PRIMARY KEY (environment_id),
    CONSTRAINT uq_test_environments_name UNIQUE (environment_name)
) ENGINE = InnoDB;

CREATE TABLE test_cases (
    test_case_id     INT          NOT NULL AUTO_INCREMENT,
    project_id       INT          NOT NULL,
    case_code        VARCHAR(20)  NOT NULL,
    title            VARCHAR(150) NOT NULL,
    description      TEXT         NOT NULL,
    expected_result  TEXT         NOT NULL,
    priority_id      INT          NOT NULL,
    status_id        INT          NOT NULL,
    created_by       INT          NOT NULL,
    created_at       DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at       DATETIME     NULL ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT pk_test_cases PRIMARY KEY (test_case_id),
    CONSTRAINT uq_test_cases_project_code UNIQUE (project_id, case_code),
    CONSTRAINT fk_test_cases_project FOREIGN KEY (project_id)
        REFERENCES projects (project_id) ON DELETE RESTRICT,
    CONSTRAINT fk_test_cases_priority FOREIGN KEY (priority_id)
        REFERENCES priorities (priority_id) ON DELETE RESTRICT,
    CONSTRAINT fk_test_cases_status FOREIGN KEY (status_id)
        REFERENCES statuses (status_id) ON DELETE RESTRICT,
    CONSTRAINT fk_test_cases_created_by FOREIGN KEY (created_by)
        REFERENCES users (user_id) ON DELETE RESTRICT
) ENGINE = InnoDB;

-- ---------------------------------------------------------------
-- Executions, results and defects
-- ---------------------------------------------------------------

CREATE TABLE test_executions (
    execution_id         INT      NOT NULL AUTO_INCREMENT,
    test_case_id         INT      NOT NULL,
    environment_id       INT      NOT NULL,
    executed_by          INT      NOT NULL,
    execution_date       DATETIME NOT NULL,
    configuration_notes  TEXT     NULL,
    created_at           DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT pk_test_executions PRIMARY KEY (execution_id),
    CONSTRAINT fk_executions_test_case FOREIGN KEY (test_case_id)
        REFERENCES test_cases (test_case_id) ON DELETE RESTRICT,
    CONSTRAINT fk_executions_environment FOREIGN KEY (environment_id)
        REFERENCES test_environments (environment_id) ON DELETE RESTRICT,
    CONSTRAINT fk_executions_executed_by FOREIGN KEY (executed_by)
        REFERENCES users (user_id) ON DELETE RESTRICT
) ENGINE = InnoDB;

CREATE TABLE test_results (
    result_id      INT      NOT NULL AUTO_INCREMENT,
    execution_id   INT      NOT NULL,
    status_id      INT      NOT NULL,
    actual_result  TEXT     NOT NULL,
    notes          TEXT     NULL,
    recorded_at    DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT pk_test_results PRIMARY KEY (result_id),
    CONSTRAINT uq_test_results_execution UNIQUE (execution_id),
    CONSTRAINT fk_results_execution FOREIGN KEY (execution_id)
        REFERENCES test_executions (execution_id) ON DELETE RESTRICT,
    CONSTRAINT fk_results_status FOREIGN KEY (status_id)
        REFERENCES statuses (status_id) ON DELETE RESTRICT
) ENGINE = InnoDB;

CREATE TABLE defects (
    defect_id          INT          NOT NULL AUTO_INCREMENT,
    execution_id       INT          NOT NULL,
    title              VARCHAR(150) NOT NULL,
    description        TEXT         NOT NULL,
    severity           VARCHAR(20)  NOT NULL,
    priority_id        INT          NOT NULL,
    status_id          INT          NOT NULL,
    reported_by        INT          NOT NULL,
    assigned_to        INT          NULL,
    corrective_action  TEXT         NULL,
    resolution_notes   TEXT         NULL,
    reported_date      DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    assigned_date      DATETIME     NULL,
    resolved_date      DATETIME     NULL,
    closed_date        DATETIME     NULL,
    CONSTRAINT pk_defects PRIMARY KEY (defect_id),
    CONSTRAINT ck_defects_severity
        CHECK (severity IN ('Critical', 'Major', 'Minor', 'Trivial')),
    CONSTRAINT fk_defects_execution FOREIGN KEY (execution_id)
        REFERENCES test_executions (execution_id) ON DELETE RESTRICT,
    CONSTRAINT fk_defects_priority FOREIGN KEY (priority_id)
        REFERENCES priorities (priority_id) ON DELETE RESTRICT,
    CONSTRAINT fk_defects_status FOREIGN KEY (status_id)
        REFERENCES statuses (status_id) ON DELETE RESTRICT,
    CONSTRAINT fk_defects_reported_by FOREIGN KEY (reported_by)
        REFERENCES users (user_id) ON DELETE RESTRICT,
    CONSTRAINT fk_defects_assigned_to FOREIGN KEY (assigned_to)
        REFERENCES users (user_id) ON DELETE RESTRICT
) ENGINE = InnoDB;

-- ---------------------------------------------------------------
-- Lookup values
-- ---------------------------------------------------------------

INSERT INTO roles (role_name, description) VALUES
    ('Administrator', 'Maintains users, roles, access, and test environments'),
    ('Test Manager', 'Creates projects, assigns responsibilities, monitors progress, and generates reports'),
    ('Tester', 'Maintains test cases, records executions and results, and reports defects'),
    ('Developer', 'Investigates assigned defects and records resolution progress');

INSERT INTO priorities (priority_name, sort_order) VALUES
    ('Low', 1),
    ('Medium', 2),
    ('High', 3),
    ('Critical', 4);

INSERT INTO statuses (category, status_name) VALUES
    ('PROJECT', 'Planned'),
    ('PROJECT', 'Active'),
    ('PROJECT', 'On Hold'),
    ('PROJECT', 'Completed'),
    ('TEST_CASE', 'Draft'),
    ('TEST_CASE', 'Active'),
    ('TEST_CASE', 'Inactive'),
    ('RESULT', 'Passed'),
    ('RESULT', 'Failed'),
    ('RESULT', 'Blocked'),
    ('RESULT', 'Skipped'),
    ('DEFECT', 'Open'),
    ('DEFECT', 'Assigned'),
    ('DEFECT', 'In Progress'),
    ('DEFECT', 'Resolved'),
    ('DEFECT', 'Closed'),
    ('DEFECT', 'Reopened');
```
