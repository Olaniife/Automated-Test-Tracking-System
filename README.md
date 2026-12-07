# Automated Test Tracking System

## Project Overview

This is a CSCI 695 Advanced Database Systems group project. The system will provide a centralized platform for recording, managing, and reviewing automated software-testing information.

The system will track automated test cases and their results. It will not execute automated tests.

## Core Functions

- Manage users and roles
- Manage software projects
- Create and update test cases
- Record test executions and results
- Track testing environments
- Create and manage defects
- Search and filter testing records
- Generate testing and defect reports

## Technology Stack

- MySQL relational database
- MySQL Workbench
- Python and Flask
- Flask-SQLAlchemy
- HTML, CSS, and Bootstrap
- GitHub for collaboration and version control

## Quick Start (Docker + uv)

Requires Docker Desktop and [uv](https://docs.astral.sh/uv/). Packages are declared in `pyproject.toml` and locked in `uv.lock`; `requirements.txt` was replaced by them (older Sprint documents that mention `pip install -r requirements.txt` should be read as `uv sync`).

```
docker compose up -d --build db app     # MySQL 8 (schema auto-loaded) + the Flask app on http://localhost:5000
docker compose exec -T db sh -c 'mysql -uroot -p"$MYSQL_ROOT_PASSWORD" automated_test_tracking' < database/sample_data.sql   # sample data first (new database only)
# sign in at http://localhost:5000 as nrahman / Sample#2026 (Administrator)
docker compose exec app flask create-admin   # optional: an extra Administrator; run it AFTER the sample data (it uses user IDs 1-11)
docker compose run --rm tests pytest -q # the 417 developer tests, against MySQL
```

Without Docker: `uv sync`, copy `.env.example` to `.env`, point it at your MySQL, then `uv run flask --app run run`.

## Testing

Independent QA suites (database, functional, system) live in `qa/` and write their evidence to `docs/testing/`:

```
uv sync
uv run python -m qa.db_tests            # sample data, CRUD, constraints (needs the db container)
uv run python -m qa.functional_tests    # Sprint 4 functions through the web UI (needs the app container)
uv run python -m qa.system_tests        # integration, searches, reports, transactions
docker compose --profile e2e run --rm --build e2e   # screenshots
uv run python scripts/build_test_reports.py         # rebuild the reports from the CSV results
```

Reports: [Sprint 3 sample data and CRUD results](docs/testing/Sprint_3_Sample_Data_and_CRUD_Test_Results.md), [Sprint 4 functional results](docs/testing/Sprint_4_Functional_Test_Results.md), [Sprint 5 system test report](docs/testing/Sprint_5_System_Test_Report.md), [defect log](docs/testing/Defect_Log.md).

## Project Schedule

The project will be completed through six overlapping Agile Sprints from September 7 through December 6, 2026.

## Team Members

- Ahmed Adekoya
- Abhishek Adile
- Kendrick Kwiwongbaye
- Luma Fisher
- Syed Faheel Aziz
- Zulaykha Malik

## Collaboration

Project tasks are tracked on the GitHub Sprint Board. Each assignment has an owner and reviewer. Members should update their task status and submit completed work through the shared repository.
