# Sprint 1: Technical Requirements and Automation Workflow

**Project:** Automated Test Tracking System
**Sprint:** Sprint 1 - Requirements and Planning
**Owner:** Syed Aziz
**Reviewer:** Kendrick Kwiwongbaye
**GitHub Issue:** #2

## 1. Project Scope

The Automated Test Tracking System is a database-backed web application for recording and reviewing software testing activity. It tracks projects, test cases, test environments, test executions, test results, users, and defects.

The system **records and tracks automated tests but does not execute them**. Automated test runners may produce results outside the application, but the application does not schedule, start, or control test processes and does not deploy or invoke test automation tools.

## 2. System Workflow

1. An Administrator creates users and assigns application roles.
2. A Test Manager creates a project and adds testers or developers.
3. A Tester creates test cases for the project and records the required environments.
4. An automated test run is performed by an external test system.
5. A Tester records the execution in the application, identifies the test case and environment, and records the outcome.
6. The system stores the execution result and, for unsuccessful outcomes, allows an authorized user to create or assign a defect.
7. Developers update defect status and corrective action, while reviewers verify the resolution.
8. Test Managers and Administrators search records and generate project, execution, result, and defect reports.

## 3. Functional Requirements

- Authenticate users and enforce role-based permissions.
- Create, view, update, and deactivate users.
- Create, update, and manage projects.
- Create and maintain test cases and link them to projects.
- Record test environments and their configurations.
- Record test executions and their assigned users.
- Record passed, failed, blocked, or skipped outcomes.
- Link defects to executions and failed results.
- Search projects, test cases, executions, results, environments, and defects.
- Produce reports and dashboard totals from the database.
- Preserve valid relationships and reject invalid or incomplete records.

## 4. Role and Permission Requirements

| Role | Primary responsibilities |
|---|---|
| Administrator | User and account management, project oversight, reports, and system-wide search |
| Test Manager | Project and test workflow management, execution oversight, defect review, and reports |
| Tester | Test-case creation, execution recording, result entry, and defect submission |
| Developer | Assigned defect review and resolution |
| Viewer | Read-only access to permitted project and testing records |

Permissions must be enforced on the server and in the database. The GUI must not be the only authorization boundary.

## 5. Technical Stack

| Component | Approved technology | Purpose |
|---|---|---|
| Database | MySQL 8 | Persist users, projects, test cases, environments, executions, results, and defects |
| Database design | MySQL Workbench | Design the EER model and relational schema |
| Web framework | Python Flask | Implement routes, sessions, forms, authorization, and application workflows |
| Database integration | Flask-SQLAlchemy with SQLAlchemy | Map application models to MySQL and perform database operations |
| Templates | HTML, CSS, and Bootstrap | Provide the browser-based interface |
| Authentication | Flask-Login | Manage authenticated application sessions |
| Form validation | Flask-WTF and WTForms | Validate submitted data before database operations |
| Environment management | Docker and Docker Compose | Provide repeatable MySQL and application environments |
| Dependency management | uv | Reproduce Python dependencies |
| Collaboration | GitHub | Store source files, documentation, sprint tasks, and review history |
| Testing | pytest and Python QA utilities | Verify database, application, integration, and system behavior |

## 6. Database Requirements

- Store record data in MySQL rather than in browser or application memory.
- Use primary keys for every entity and foreign keys for entity relationships.
- Use unique constraints where business identities must not be duplicated, such as user email.
- Use `NOT NULL`, `UNIQUE`, `CHECK`, and foreign-key constraints to protect data integrity.
- Record creation and update timestamps where audit history is useful.
- Use transactions for operations that create or change multiple related records.
- Use COMMIT and ROLLBACK behavior so a failed operation leaves no partial database state.
- Support indexing for expected project, test-case, execution, result, defect, and search queries.
- Retain referential integrity for projects, test cases, executions, results, environments, and defects.

The approved relational schema and its data dictionary are the authoritative definitions for tables and fields.

## 7. Application and Integration Requirements

- Flask routes must validate authorization and input before invoking database operations.
- SQLAlchemy models must match the approved MySQL schema.
- Database errors must be handled as readable application messages.
- Successful writes must be committed as complete transactions.
- Failed writes must roll back any related changes.
- Dashboard totals, searches, reports, and detail views must read current MySQL data.
- Configuration such as database credentials must come from environment variables and must not be committed.

## 8. Acceptance Requirements

The technical requirements and workflow are approved when:

- The workflow clearly describes the lifecycle of projects, test cases, executions, results, and defects.
- The scope explicitly confirms that the system tracks automated testing but does not execute tests.
- The MySQL, Flask, Flask-SQLAlchemy, HTML, CSS, Bootstrap, Docker, and GitHub stack is confirmed.
- Database, application, security, reporting, and transaction requirements are recorded.
- Kendrick Kwiwongbaye has reviewed the deliverable and requested corrections have been applied.
