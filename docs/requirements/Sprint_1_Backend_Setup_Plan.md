# Sprint 1 Backend Setup Plan and Initial Flask Structure

## Project Information

**Project:** Automated Test Tracking System  
**Course:** CSCI 695 – Advanced Database Systems  
**Sprint:** Sprint 1 – Requirements and Planning  
**GitHub Issue:** #3 – Identify backend requirements and prepare the Flask application structure  
**Owner:** Kendrick Kwiwongbaye  
**Reviewer:** Syed Aziz  
**Status:** Submitted for review  

## 1. Purpose

This document defines how the backend of the Automated Test Tracking System will be organized before implementation begins. It covers:

1. The Flask application components the system needs.
2. The proposed backend folder and file structure.
3. How Flask will connect to the MySQL database.
4. The routes needed for users, projects, test cases, executions, results, and defects.
5. The Python packages the backend requires.

The plan is based on the project materials already in the repository:

- *Project Proposal* (system functions, user roles, database tables, and technology plan)
- *Automated Test Tracking System – Sprint 1 Requirements Specification* and *Sprint 1 User Requirements* workbook (roles, permissions matrix, user stories US-01 to US-11, functional requirements FR-01 to FR-14)
- Use-case diagrams (*Diagram_1* and *Diagram_2*)
- *GUI Requirements and Required Application Screens*
- *Project Responsibilities* schedule and the *Sprint 2 Design Package*
- The technology stack listed in the project README

Final table and column details depend on the EER model and schema that will be approved in Sprint 2. Where this plan depends on that schema, it says so.

## 2. Backend Requirements

The backend is responsible for every action that reads or changes data. The table below maps the approved functional requirements to backend work.

| Requirement | What the backend must do | Planned sprint |
|---|---|---|
| FR-01 User Authentication | Check username/email and password; keep the user signed in with a secure session; block protected pages for signed-out users. | Sprint 4 |
| FR-02 Role-Based Access Control | Allow or block each route according to the permissions matrix (Administrator, Test Manager, Tester, Developer). | Sprint 4 |
| FR-03 User Account Management | Create, view, update, deactivate, and assign roles to accounts (Administrator only). | Sprint 4 |
| FR-04 Test Environment Management | Maintain operating system, browser, software version, and configuration records. | Sprint 4 |
| FR-05 Project and Assignment Management | Create projects and assign members to them. | Sprint 4 |
| FR-06 Test Case Management | Create, view, update, and remove test cases linked to a project. | Sprint 4 |
| FR-07 Execution Recording | Save each execution with date, tester, environment, configuration, actual result, and status. | Sprint 4 |
| FR-08 Execution History | Add a new execution record each time; never overwrite earlier executions. | Sprint 4 |
| FR-09 Result Classification | Accept only Passed, Failed, Blocked, or Skipped as a result status. | Sprint 4 |
| FR-10 Defect Traceability | Link each defect to the failed execution that exposed it; store severity, priority, assigned developer, status, and dates. | Sprint 4 |
| FR-11 Defect Resolution Updates | Let assigned Developers update resolution information and corrective-action status. | Sprint 4 |
| FR-12 Search and Filtering | Filter records by project, test case, status, environment, assigned user, severity, and date. | Sprint 5 |
| FR-13 Reporting | Provide the six approved reports through report routes. | Sprint 5 |
| FR-14 Input Validation | Validate every submitted form on the server and return clear error messages. | Sprint 4 |

## 3. Required Flask Application Components

| Component | Tool or package | Purpose |
|---|---|---|
| Application factory | Flask | A `create_app()` function that loads the settings, starts the extensions, and registers all route groups. Keeps the application easy to start and test. |
| Configuration | python-dotenv, `config.py` | Reads the database connection details and secret key from a private `.env` file so that passwords are never stored in the source code. |
| Database layer (models) | Flask-SQLAlchemy | Python classes that represent the approved MySQL tables and their relationships. |
| MySQL driver | PyMySQL (+ cryptography) | The connector SQLAlchemy uses to talk to the MySQL server. |
| Route groups (blueprints) | Flask Blueprints | One route file per system area (users, projects, test cases, and so on) so that each area can be developed and reviewed separately. |
| Authentication | Flask-Login, Werkzeug password hashing | Sign-in, sign-out, session handling, and protection of pages that require a signed-in user. Passwords are stored only as hashes. |
| Role-based access control | Custom `@role_required(...)` decorator | Enforces the approved permissions matrix on each route. |
| Forms and input validation | Flask-WTF / WTForms | Server-side validation of every form, plus protection against cross-site request forgery (CSRF). |
| Templates | Jinja2 (built into Flask) + Bootstrap | Pages that display database records. Built with the GUI team (Zulaykha Malik). |
| Static files | Flask static folder | CSS, JavaScript, and images. |
| Messages and error pages | Flask `flash()` and error handlers | Success and error messages after each action; friendly pages for 403 (not allowed), 404 (not found), and 500 (server error). |
| Report and transaction services | SQLAlchemy queries / MySQL stored procedures | Report queries, search, and predefined transactions. Built with the database team (Syed Aziz) in Sprint 5. |

## 4. Proposed Backend Folder and File Structure

```text
Automated-Test-Tracking-System/
├── app/
│   ├── __init__.py              # create_app(): loads settings, starts extensions, registers routes
│   ├── extensions.py            # shared objects: db (SQLAlchemy), login_manager, csrf
│   ├── models/                  # Python classes that mirror the approved MySQL tables
│   │   ├── __init__.py
│   │   ├── user.py              # User, Role
│   │   ├── project.py           # Project, ProjectAssignment
│   │   ├── environment.py       # TestEnvironment
│   │   ├── test_case.py         # TestCase
│   │   ├── execution.py         # TestExecution, TestResult
│   │   ├── defect.py            # Defect
│   │   └── lookup.py            # Priority, Status (lookup tables)
│   ├── routes/                  # one blueprint per system area
│   │   ├── __init__.py          # registers every blueprint with the app
│   │   ├── auth.py              # sign in / sign out
│   │   ├── dashboard.py         # dashboard summary
│   │   ├── users.py             # user accounts and roles
│   │   ├── environments.py      # test environments
│   │   ├── projects.py          # projects and assignments
│   │   ├── test_cases.py        # test cases
│   │   ├── executions.py        # executions and their results
│   │   ├── defects.py           # defects and resolution
│   │   ├── search.py            # search and filters (Sprint 5)
│   │   └── reports.py           # report routes (Sprint 5)
│   ├── forms/                   # WTForms classes used for validation
│   │   ├── auth_forms.py
│   │   ├── user_forms.py
│   │   ├── project_forms.py
│   │   ├── test_case_forms.py
│   │   ├── execution_forms.py
│   │   └── defect_forms.py
│   ├── services/                # report queries and predefined transactions (Sprint 5)
│   │   └── reports.py
│   ├── utils/
│   │   ├── decorators.py        # @role_required("Administrator", "Tester", ...)
│   │   └── errors.py            # 403 / 404 / 500 error handlers
│   ├── templates/               # Jinja2 + Bootstrap pages (with the GUI team)
│   │   ├── base.html            # shared header, navigation menu, flash messages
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
├── database/                    # SQL scripts from the database team
│   ├── schema.sql               # tables, keys, constraints, indexes (Sprint 3)
│   ├── procedures.sql           # stored procedures and transactions (Sprint 5)
│   └── sample_data.sql          # sample records for testing (Sprint 3)
├── tests/                       # automated checks for routes and models
├── docs/                        # existing project documentation
├── config.py                    # reads settings from .env
├── run.py                       # starts the application
├── requirements.txt             # Python packages with pinned versions
├── .env.example                 # template with placeholder values (committed)
├── .env                         # real passwords – never committed (already in .gitignore)
├── .gitignore
└── README.md
```

**Why this structure:**

- Each system area has its own route file, form file, and template folder, so team members can work on different areas without editing the same files.
- Models are kept separate from routes, so the database mapping can be checked against the approved schema in one place.
- SQL scripts stay in `database/`, so the MySQL database can be rebuilt the same way on every member's computer.
- Private settings live only in `.env`. The repository's existing `.gitignore` already excludes `.env`, `venv/`, and `instance/`.

## 5. Flask-to-MySQL Connection Approach

### 5.1 How the layers connect

```text
Web browser (HTML / Bootstrap pages)
        │  HTTP requests (GET / POST)
        ▼
Flask routes  ──  check sign-in, role, and form validation
        │
        ▼
Flask-SQLAlchemy models  ──  Python objects for each table
        │
        ▼
PyMySQL driver
        │  MySQL protocol (port 3306)
        ▼
MySQL Server 8.0  ──  database created from database/schema.sql
```

### 5.2 Connection string

Flask-SQLAlchemy will connect with one connection string built from the settings in `.env`:

```text
mysql+pymysql://<DB_USER>:<DB_PASSWORD>@<DB_HOST>:<DB_PORT>/<DB_NAME>?charset=utf8mb4
```

`utf8mb4` is used so that all text, including special characters, is stored correctly.

The project proposal allowed either Flask-SQLAlchemy or MySQL Connector/Python. This plan follows the README and the Sprint 2 Design Package, which selected Flask-SQLAlchemy, and uses PyMySQL as the driver underneath it. If the group prefers Oracle's MySQL Connector/Python driver instead, only the start of the connection string changes (`mysql+mysqlconnector://`); the models and routes stay the same.

### 5.3 Keeping credentials out of the source code

Database passwords and the Flask secret key will be stored only in a local `.env` file on each member's computer. The repository will contain a `.env.example` file with placeholder values:

```text
SECRET_KEY=replace-with-a-long-random-value
DB_HOST=localhost
DB_PORT=3306
DB_NAME=automated_test_tracking
DB_USER=att_app
DB_PASSWORD=replace-with-your-local-password
```

The database name above is a placeholder and will match the name chosen in the approved schema. If the group later deploys the application online, as the proposal allows, the same settings will be entered on the hosting service instead of in a file.

`config.py` will read these values and build the connection settings:

```python
import os
from urllib.parse import quote_plus
from dotenv import load_dotenv

load_dotenv()  # reads the private .env file


class Config:
    SECRET_KEY = os.environ["SECRET_KEY"]

    SQLALCHEMY_DATABASE_URI = (
        f"mysql+pymysql://{os.environ['DB_USER']}:{quote_plus(os.environ['DB_PASSWORD'])}"
        f"@{os.getenv('DB_HOST', 'localhost')}:{os.getenv('DB_PORT', '3306')}"
        f"/{os.environ['DB_NAME']}?charset=utf8mb4"
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {
        "pool_pre_ping": True,  # reconnect automatically if MySQL closed an idle connection
        "pool_recycle": 280,    # refresh connections before MySQL times them out
    }
```

### 5.4 Database account

The application will not connect as the MySQL `root` user. Each member will create a dedicated account with only the permissions the application needs:

```sql
CREATE USER 'att_app'@'localhost' IDENTIFIED BY '<choose a local password>';
GRANT SELECT, INSERT, UPDATE, DELETE, EXECUTE
    ON automated_test_tracking.* TO 'att_app'@'localhost';
```

`EXECUTE` allows the application to call the stored procedures planned for Sprint 5.

### 5.5 Who creates the tables

- The database team's SQL scripts (`database/schema.sql`) are the single source of truth for tables, keys, constraints, and indexes. They are run in MySQL Workbench.
- The Flask models will be written to match those tables exactly. The application will not create or change tables on the shared schema.
- Sample data (`database/sample_data.sql`) will be loaded after the schema so that every member tests against the same records.

### 5.6 Verifying the connection

In Sprint 3, the connection will be verified by:

1. Starting the application and running a simple `SELECT 1` query through SQLAlchemy.
2. Reading sample records from each table through the models.
3. Inserting, updating, and deleting a test record, then confirming the change in MySQL Workbench.

## 6. Required Routes

Pages use standard HTML forms, so routes use `GET` (show a page) and `POST` (submit a form). Deletes and status changes use `POST` so they cannot be triggered by simply opening a link.

Role abbreviations: **Admin** = Administrator, **Mgr** = Test Manager / Test Lead, **Tester**, **Dev** = Developer, **All** = any signed-in user. Access follows the approved permissions matrix.

### 6.1 Authentication and dashboard

| Method | Route | Purpose | Access |
|---|---|---|---|
| GET, POST | `/login` | Show the sign-in form and check credentials | Public |
| POST | `/logout` | Sign out | All |
| GET | `/` | Redirect to the dashboard | All |
| GET | `/dashboard` | Summary cards: projects, test cases, recent results, unresolved defects, recent activity | All |

There is no public registration page. Accounts are created by an Administrator (FR-03).

### 6.2 Users and roles

| Method | Route | Purpose | Access |
|---|---|---|---|
| GET | `/users` | Searchable list of users with role and account status | Admin |
| GET, POST | `/users/new` | Create an account and assign a role | Admin |
| GET | `/users/<id>` | View user details | Admin |
| GET, POST | `/users/<id>/edit` | Update details and role | Admin |
| POST | `/users/<id>/deactivate` | Deactivate an account (kept for history) | Admin |
| POST | `/users/<id>/activate` | Reactivate an account | Admin |

### 6.3 Test environments

| Method | Route | Purpose | Access |
|---|---|---|---|
| GET | `/environments` | List environments (OS, browser, software version, configuration) | All (view) |
| GET, POST | `/environments/new` | Add an environment | Admin |
| GET, POST | `/environments/<id>/edit` | Update an environment | Admin |
| POST | `/environments/<id>/delete` | Remove an environment that no execution uses | Admin |

### 6.4 Projects and assignments

| Method | Route | Purpose | Access |
|---|---|---|---|
| GET | `/projects` | List and search projects | All |
| GET, POST | `/projects/new` | Create a project | Admin, Mgr |
| GET | `/projects/<id>` | Project details, members, and linked test cases | All |
| GET, POST | `/projects/<id>/edit` | Update a project | Admin, Mgr |
| POST | `/projects/<id>/delete` | Delete a project that has no test cases | Admin, Mgr |
| GET, POST | `/projects/<id>/members` | View members and assign testing responsibilities | Admin, Mgr |
| POST | `/projects/<id>/members/<user_id>/remove` | Remove a member from a project | Admin, Mgr |

### 6.5 Test cases

| Method | Route | Purpose | Access |
|---|---|---|---|
| GET | `/test-cases` | List test cases with filters (project, priority, status) | All |
| GET, POST | `/test-cases/new` | Create a test case (project chosen in the form) | Admin, Tester |
| GET | `/test-cases/<id>` | Test case details and execution history | All |
| GET, POST | `/test-cases/<id>/edit` | Update a test case | Admin, Tester |
| POST | `/test-cases/<id>/delete` | Remove a test case with no executions; otherwise mark it inactive so history is kept | Admin, Tester |

### 6.6 Test executions and results

| Method | Route | Purpose | Access |
|---|---|---|---|
| GET | `/executions` | List executions with filters (test case, status, environment, date) | All |
| GET, POST | `/executions/new` | Record a new execution: test case, date, tester, environment, configuration | Admin, Tester |
| GET | `/executions/<id>` | Execution details, result, and related defects | All |
| GET, POST | `/executions/<id>/edit` | Correct an execution record | Admin, Tester |
| GET, POST | `/executions/<id>/result` | Record or update the result: status (Passed, Failed, Blocked, Skipped) and actual result | Admin, Tester |
| POST | `/executions/<id>/delete` | Delete an execution entered by mistake | Admin |

Each new run is a new execution record, so earlier results are never overwritten (FR-08). The project proposal lists test executions and test results as separate tables, so results have their own route. If the approved schema combines them into one table, the result fields will move into the execution form and the `/result` route will be merged into `/executions/new` and `/executions/<id>/edit`.

### 6.7 Defects

| Method | Route | Purpose | Access |
|---|---|---|---|
| GET | `/defects` | List defects with filters (severity, priority, status, assigned developer) | All |
| GET | `/defects/assigned` | Defects assigned to the signed-in developer | Dev |
| GET, POST | `/executions/<id>/defects/new` | Create a defect from a failed execution | Admin, Tester |
| GET | `/defects/<id>` | Defect details and the related failed execution | All |
| GET, POST | `/defects/<id>/edit` | Update description, severity, and priority | Admin, Tester |
| GET, POST | `/defects/<id>/assign` | Assign or reassign a developer | Admin, Mgr |
| GET, POST | `/defects/<id>/resolution` | Update resolution information and corrective-action status | Admin, Dev (assigned) |
| POST | `/defects/<id>/delete` | Delete a defect entered by mistake | Admin |

All roles can search and view defects, as in the permissions matrix. `/defects/assigned` gives Developers a direct list of the defects they need to investigate (US-08).

### 6.8 Search and reports (Sprint 5)

These routes are listed now so that the structure has a place for them. They will be finalized after the report requirements are approved.

| Method | Route | Purpose | Access |
|---|---|---|---|
| GET | `/search` | Search across projects, test cases, executions, and defects | All |
| GET | `/reports` | Report menu | All |
| GET | `/reports/failed-tests` | Failed Test Executions | All |
| GET | `/reports/unresolved-defects` | Unresolved Defects | All |
| GET | `/reports/repeated-failures` | Repeated Test Failures | All |
| GET | `/reports/execution-history` | Test Execution History | All |
| GET | `/reports/results-by-environment` | Test Results by Environment | All |
| GET | `/reports/project-status` | Overall Project Testing Status | All |

Administrators and Test Managers generate reports; Testers and Developers have view access, as in the permissions matrix. All report routes accept filters such as project, date range, environment, status, and severity.

### 6.9 Error pages

| Code | When it appears |
|---|---|
| 403 | The signed-in user's role is not allowed to use the page |
| 404 | The page or record does not exist |
| 500 | An unexpected server error occurred |

## 7. Required Python Packages

| Package | Purpose | Needed from |
|---|---|---|
| Flask | Web framework: routes, templates, sessions | Sprint 3 |
| Flask-SQLAlchemy | Connects Flask to MySQL and maps tables to Python models | Sprint 3 |
| PyMySQL | MySQL driver used by SQLAlchemy | Sprint 3 |
| cryptography | Required by PyMySQL for MySQL 8.0's default password authentication | Sprint 3 |
| python-dotenv | Loads database settings from the private `.env` file | Sprint 3 |
| Flask-Login | Sign-in sessions and protected pages | Sprint 4 |
| Flask-WTF | Form validation and CSRF protection (includes WTForms) | Sprint 4 |
| email-validator | Validates email addresses in user forms | Sprint 4 |
| pytest *(optional)* | Automated tests for routes and models | Sprint 4 |

Werkzeug (password hashing) and Jinja2 (templates) are installed automatically with Flask.

Initial `requirements.txt` (minimum versions; exact versions will be pinned in Sprint 3 after installation is tested on members' computers):

```text
Flask>=3.0
Flask-SQLAlchemy>=3.1
PyMySQL>=1.1
cryptography
python-dotenv>=1.0
Flask-Login>=0.6.3
Flask-WTF>=1.2
email-validator>=2.0
```

**Other software each member needs:** Python 3.10 or newer, MySQL Community Server 8.0 or newer, MySQL Workbench, and Git.

## 8. Local Setup Preview (Sprint 3)

The setup steps below will be tested and documented in detail during Sprint 3:

1. Clone the repository.
2. Create a virtual environment: `python -m venv venv`, then activate it.
3. Install packages: `pip install -r requirements.txt`.
4. Copy `.env.example` to `.env` and enter your local MySQL password.
5. In MySQL Workbench, run `database/schema.sql`, then `database/sample_data.sql`.
6. Start the application: `flask --app run run`, then open `http://127.0.0.1:5000`.

## 9. Dependencies and Open Questions for Group Review

1. **Approved schema (Syed Aziz, Sprint 2):** Model names, columns, and relationships will be finalized from the approved EER model and data dictionary.
2. **Executions and results:** The proposal lists them as separate tables, along with lookup tables for priorities and statuses. Please confirm that the approved schema keeps this design. The routes in Section 6.6 support either choice.
3. **Environment management screen:** The GUI requirements note that the group will confirm where environment management appears. This plan proposes a separate Environments page available to Administrators.
4. **Deleting records with history:** This plan deactivates users and marks test cases inactive instead of deleting them when history exists, and it limits deleting executions and defects to Administrators. Please confirm these rules.
5. **Automation workflow:** If the technical workflow requires importing results from automated test tools (for example, a CSV file), an import route will be added to the executions area.
6. **Database name:** The database name in `.env.example` will be updated to match the approved schema.

## 10. Completion Checklist

| Issue #3 task | Where it is covered | Done |
|---|---|---|
| Identify the required Flask application components | Section 3 | ✅ |
| Propose the backend folder and file structure | Section 4 | ✅ |
| Determine how Flask will connect to MySQL | Section 5 | ✅ |
| Identify the routes needed for users, projects, test cases, executions, results, and defects | Section 6 | ✅ |
| List the required Python packages | Section 7 | ✅ |

## Approval Record

| Reviewer | Decision | Review Date | Comments |
|---|---|---|---|
| Syed Aziz | Pending | — | — |
