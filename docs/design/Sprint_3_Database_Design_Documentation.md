# Sprint 3 — Database Design Documentation

**Project:** Automated Test Tracking System  
**GitHub issue:** #19  
**Owner:** Luma Fisher  
**Reviewer:** Ahmed Adekoya  
**Original target:** October 23, 2026  
**Status:** Submitted for technical review and approval.

## 1. Purpose and database implementation

The database stores software projects, users, test cases, environments, executions, results and defects. It preserves testing history and supports retrieval, updates, reporting and defect traceability. The system records testing activity rather than executing automated tests.

The repository uses MySQL 8.0, InnoDB, UTF-8 (`utf8mb4`), Flask and Flask-SQLAlchemy. The database is named `automated_test_tracking`. The Docker configuration initializes `database/draft_schema.sql` on a new database volume; `database/sample_data.sql` supplies fictional demonstration data. The SQL script requires MySQL 8.0.16 or later for enforced CHECK constraints.

This document describes the available implemented schema and later application code. The source schema is explicitly marked draft; the approved EER diagram and final schema approval were not located in this snapshot. Test outcomes below are taken from the team's saved QA evidence, not newly executed tests.

## 2. Tables, columns and data types

The schema contains 11 tables. The following catalog is adapted from Abhishek's existing [Data Dictionary](Data_Dictionary.md), which was generated from the MySQL schema. PK = primary key; FK = foreign key; UQ = unique; Req = NOT NULL. BOOLEAN is represented by MySQL as TINYINT(1). Text lengths in the catalog are the declared or catalog-reported limits. Descriptions of business rules do not imply that every rule is enforced in SQL.

### Table overview

| Table | Purpose |
|---|---|
| `roles` | The four user roles (Administrator, Test Manager, Tester, Developer). Lookup table. |
| `priorities` | Priority levels (Low to Critical) used by test cases and defects. Lookup table. |
| `statuses` | Every status value, grouped by the record type it belongs to (PROJECT, TEST_CASE, RESULT, DEFECT). Lookup table. |
| `users` | People who can sign in. Each user has exactly one role. Users are deactivated, never deleted, so history is kept. |
| `projects` | Software projects whose testing is tracked. |
| `project_assignments` | Which users work on which project (many-to-many between users and projects). |
| `test_environments` | Operating system / browser / version combinations that tests run in. |
| `test_cases` | Reusable test definitions that belong to one project. |
| `test_executions` | One row each time a test case is run, in one environment, by one tester. Supports execution history; authorized deletion restrictions are described in Section 7. |
| `test_results` | The outcome (Passed, Failed, Blocked, Skipped) of one execution. At most one result per execution. |
| `defects` | Problems found by a failed execution, with their assignment and resolution progress. |

### `roles`

The four user roles (Administrator, Test Manager, Tester, Developer). Lookup table.

| Column | Description | Data type | Length | Req | Default | Keys and constraints |
|---|---|---|---|---|---|---|
| `role_id` | Surrogate primary key. | INT |  | Yes | auto-increment | PK |
| `role_name` | Role name shown to users. | VARCHAR(50) | 50 | Yes |  | UQ |
| `description` | What the role is allowed to do. | VARCHAR(255) | 255 | No |  |  |

### `priorities`

Priority levels (Low to Critical) used by test cases and defects. Lookup table.

| Column | Description | Data type | Length | Req | Default | Keys and constraints |
|---|---|---|---|---|---|---|
| `priority_id` | Surrogate primary key. | INT |  | Yes | auto-increment | PK |
| `priority_name` | Low, Medium, High or Critical. | VARCHAR(20) | 20 | Yes |  | UQ |
| `sort_order` | 1 (lowest) to 4 (highest); used to order lists. | TINYINT |  | Yes |  |  |

### `statuses`

Every status value, grouped by the record type it belongs to (PROJECT, TEST_CASE, RESULT, DEFECT). Lookup table.

| Column | Description | Data type | Length | Req | Default | Keys and constraints |
|---|---|---|---|---|---|---|
| `status_id` | Surrogate primary key. | INT |  | Yes | auto-increment | PK |
| `category` | Which record type the status belongs to: PROJECT, TEST_CASE, RESULT or DEFECT. | VARCHAR(20) | 20 | Yes |  | UQ with status_name; CHECK (`category` in ('PROJECT','TEST_CASE','RESULT','DEFECT')) |
| `status_name` | Status name, unique within its category. | VARCHAR(30) | 30 | Yes |  | UQ with category |

### `users`

People who can sign in. Each user has exactly one role. Users are deactivated, never deleted, so history is kept.

| Column | Description | Data type | Length | Req | Default | Keys and constraints |
|---|---|---|---|---|---|---|
| `user_id` | Surrogate primary key. | INT |  | Yes | auto-increment | PK |
| `role_id` | The user's role. | INT |  | Yes |  | FK to `roles.role_id` (RESTRICT) |
| `first_name` | Given name. | VARCHAR(50) | 50 | Yes |  |  |
| `last_name` | Family name. | VARCHAR(50) | 50 | Yes |  |  |
| `username` | Sign-in name; letters, digits, dot, dash, underscore; 3-50 characters (enforced by the application). | VARCHAR(50) | 50 | Yes |  | UQ |
| `email` | Email address, also usable to sign in. | VARCHAR(255) | 255 | Yes |  | UQ |
| `password_hash` | Salted scrypt hash of the password. The password itself is never stored. | VARCHAR(255) | 255 | Yes |  |  |
| `is_active` | FALSE once an Administrator deactivates the account; the user can no longer sign in. | TINYINT(1) |  | Yes | 1 |  |
| `created_at` | When the account was created. | DATETIME |  | Yes | CURRENT_TIMESTAMP |  |
| `updated_at` | Set automatically by MySQL whenever the row changes. | DATETIME |  | No | (set on update) |  |

### `projects`

Software projects whose testing is tracked.

| Column | Description | Data type | Length | Req | Default | Keys and constraints |
|---|---|---|---|---|---|---|
| `project_id` | Surrogate primary key. | INT |  | Yes | auto-increment | PK |
| `project_name` | Project name; unique. | VARCHAR(100) | 100 | Yes |  | UQ |
| `description` | Optional description. | TEXT | 65535 | No |  |  |
| `start_date` | Date testing starts. | DATE |  | Yes |  | CHECK ((`end_date` is null) or (`end_date` >= `start_date`)) |
| `end_date` | Optional end date; never before the start date. | DATE |  | No |  | CHECK ((`end_date` is null) or (`end_date` >= `start_date`)) |
| `status_id` | Project status (must be a PROJECT status). | INT |  | Yes |  | FK to `statuses.status_id` (RESTRICT) |
| `created_by` | User who created the project. | INT |  | Yes |  | FK to `users.user_id` (RESTRICT) |
| `created_at` | When the row was created. | DATETIME |  | Yes | CURRENT_TIMESTAMP |  |

### `project_assignments`

Which users work on which project (many-to-many between users and projects).

| Column | Description | Data type | Length | Req | Default | Keys and constraints |
|---|---|---|---|---|---|---|
| `project_id` | The project (part of the primary key). | INT |  | Yes |  | PK; FK to `projects.project_id` (CASCADE) |
| `user_id` | The team member (part of the primary key). | INT |  | Yes |  | PK; FK to `users.user_id` (RESTRICT) |
| `responsibility` | Optional free-text role on this project, for example 'Lead tester'. | VARCHAR(100) | 100 | No |  |  |
| `assigned_at` | When the user joined the project team. | DATETIME |  | Yes | CURRENT_TIMESTAMP |  |

### `test_environments`

Operating system / browser / version combinations that tests run in.

| Column | Description | Data type | Length | Req | Default | Keys and constraints |
|---|---|---|---|---|---|---|
| `environment_id` | Surrogate primary key. | INT |  | Yes | auto-increment | PK |
| `environment_name` | Display name; unique. | VARCHAR(100) | 100 | Yes |  | UQ |
| `operating_system` | Operating system and version. | VARCHAR(50) | 50 | Yes |  |  |
| `browser` | Browser or client, if relevant. | VARCHAR(50) | 50 | No |  |  |
| `software_version` | Version of the browser/client. | VARCHAR(50) | 50 | No |  |  |
| `configuration` | Other relevant setup notes. | TEXT | 65535 | No |  |  |
| `is_active` | FALSE = retired; cannot be chosen for new executions but old runs keep it. | TINYINT(1) |  | Yes | 1 |  |

### `test_cases`

Reusable test definitions that belong to one project.

| Column | Description | Data type | Length | Req | Default | Keys and constraints |
|---|---|---|---|---|---|---|
| `test_case_id` | Surrogate primary key. | INT |  | Yes | auto-increment | PK |
| `project_id` | The project the test case belongs to. | INT |  | Yes |  | UQ with case_code; FK to `projects.project_id` (RESTRICT) |
| `case_code` | Human-readable identifier such as REG-001; unique within the project. | VARCHAR(20) | 20 | Yes |  | UQ with project_id |
| `title` | Short title. | VARCHAR(150) | 150 | Yes |  |  |
| `description` | Steps to perform. | TEXT | 65535 | Yes |  |  |
| `expected_result` | What should happen if the system is correct. | TEXT | 65535 | Yes |  |  |
| `priority_id` | Importance of the test case. | INT |  | Yes |  | FK to `priorities.priority_id` (RESTRICT) |
| `status_id` | Draft, Active or Inactive (must be a TEST_CASE status). Only Active cases can be run. | INT |  | Yes |  | FK to `statuses.status_id` (RESTRICT) |
| `created_by` | User who wrote the test case. | INT |  | Yes |  | FK to `users.user_id` (RESTRICT) |
| `created_at` | When the row was created. | DATETIME |  | Yes | CURRENT_TIMESTAMP |  |
| `updated_at` | Set automatically by MySQL whenever the row changes. | DATETIME |  | No | (set on update) |  |

### `test_executions`

One row each time a test case is run, in one environment, by one tester. Supports execution history; authorized deletion restrictions are described in Section 7.

| Column | Description | Data type | Length | Req | Default | Keys and constraints |
|---|---|---|---|---|---|---|
| `execution_id` | Surrogate primary key. | INT |  | Yes | auto-increment | PK |
| `test_case_id` | The test case that was run. | INT |  | Yes |  | FK to `test_cases.test_case_id` (RESTRICT) |
| `environment_id` | The environment it was run in. | INT |  | Yes |  | FK to `test_environments.environment_id` (RESTRICT) |
| `executed_by` | The tester who ran it. | INT |  | Yes |  | FK to `users.user_id` (RESTRICT) |
| `execution_date` | When the run took place (not in the future; checked by the application). | DATETIME |  | Yes |  |  |
| `configuration_notes` | Build number or other run-specific notes. | TEXT | 65535 | No |  |  |
| `created_at` | When the row was recorded. | DATETIME |  | Yes | CURRENT_TIMESTAMP |  |

### `test_results`

The outcome (Passed, Failed, Blocked, Skipped) of one execution. At most one result per execution.

| Column | Description | Data type | Length | Req | Default | Keys and constraints |
|---|---|---|---|---|---|---|
| `result_id` | Surrogate primary key. | INT |  | Yes | auto-increment | PK |
| `execution_id` | The execution this is the outcome of; unique, so one result per execution. | INT |  | Yes |  | UQ; FK to `test_executions.execution_id` (RESTRICT) |
| `status_id` | Passed, Failed, Blocked or Skipped (must be a RESULT status). | INT |  | Yes |  | FK to `statuses.status_id` (RESTRICT) |
| `actual_result` | What actually happened. | TEXT | 65535 | Yes |  |  |
| `notes` | Optional extra notes. | TEXT | 65535 | No |  |  |
| `recorded_at` | When the result was saved. | DATETIME |  | Yes | CURRENT_TIMESTAMP |  |

### `defects`

Problems found by a failed execution, with their assignment and resolution progress.

| Column | Description | Data type | Length | Req | Default | Keys and constraints |
|---|---|---|---|---|---|---|
| `defect_id` | Surrogate primary key. | INT |  | Yes | auto-increment | PK |
| `execution_id` | The failed execution that revealed the defect. | INT |  | Yes |  | FK to `test_executions.execution_id` (RESTRICT) |
| `title` | Short summary. | VARCHAR(150) | 150 | Yes |  |  |
| `description` | Details and how to reproduce. | TEXT | 65535 | Yes |  |  |
| `severity` | Critical, Major, Minor or Trivial (CHECK constraint). | VARCHAR(20) | 20 | Yes |  | CHECK (`severity` in ('Critical','Major','Minor','Trivial')) |
| `priority_id` | How urgently it should be fixed. | INT |  | Yes |  | FK to `priorities.priority_id` (RESTRICT) |
| `status_id` | Open, Assigned, In Progress, Resolved, Closed or Reopened (must be a DEFECT status). | INT |  | Yes |  | FK to `statuses.status_id` (RESTRICT) |
| `reported_by` | User who reported it. | INT |  | Yes |  | FK to `users.user_id` (RESTRICT) |
| `assigned_to` | Developer responsible, if assigned. | INT |  | No |  | FK to `users.user_id` (RESTRICT) |
| `corrective_action` | What was done to fix it (required by the application before Resolved/Closed). | TEXT | 65535 | No |  |  |
| `resolution_notes` | Optional notes about the fix or its verification. | TEXT | 65535 | No |  |  |
| `reported_date` | When the defect was reported. | DATETIME |  | Yes | CURRENT_TIMESTAMP |  |
| `assigned_date` | When it was assigned to a Developer. | DATETIME |  | No |  |  |
| `resolved_date` | When it was marked Resolved. | DATETIME |  | No |  |  |
| `closed_date` | When it was verified and Closed. | DATETIME |  | No |  |  |

## 3. Primary keys, foreign keys and relationships

Ten tables have a single auto-increment integer primary key. `project_assignments` uses the composite key `(project_id, user_id)`, preventing duplicate memberships. All foreign keys refer to primary keys in the corresponding parent table.

| Relationship | Cardinality and purpose |
|---|---|
| Roles → Users | One role to many users; each user has one role. |
| Users ↔ Projects | Many-to-many through project_assignments; each membership can have its own responsibility. |
| Projects → Test cases | One project to many test cases. |
| Test cases → Executions | One case to many execution records, preserving repeated runs. |
| Environments → Executions | One environment to many executions. |
| Executions → Results | One execution to zero or one result, enforced by UNIQUE(execution_id). |
| Executions → Defects | One execution to zero or many defects; failed-only rule is enforced by the application, not the base SQL. |
| Priorities → Test cases / Defects | One priority can classify many cases or defects. |
| Statuses → Projects / Cases / Results / Defects | One status can classify many records; intended category depends on record type. |
| Users → Created / executed / reported / assigned records | One user can be linked to many records; defect assignee is optional. |

### Foreign-key reference list

| Parent (one) | Child (many) | Through | On delete |
|---|---|---|---|
| `priorities` | `defects` | `priority_id` | RESTRICT |
| `priorities` | `test_cases` | `priority_id` | RESTRICT |
| `projects` | `project_assignments` | `project_id` | CASCADE |
| `projects` | `test_cases` | `project_id` | RESTRICT |
| `roles` | `users` | `role_id` | RESTRICT |
| `statuses` | `defects` | `status_id` | RESTRICT |
| `statuses` | `projects` | `status_id` | RESTRICT |
| `statuses` | `test_cases` | `status_id` | RESTRICT |
| `statuses` | `test_results` | `status_id` | RESTRICT |
| `test_cases` | `test_executions` | `test_case_id` | RESTRICT |
| `test_environments` | `test_executions` | `environment_id` | RESTRICT |
| `test_executions` | `defects` | `execution_id` | RESTRICT |
| `test_executions` | `test_results` | `execution_id` | RESTRICT |
| `users` | `defects` | `assigned_to` | RESTRICT |
| `users` | `defects` | `reported_by` | RESTRICT |
| `users` | `project_assignments` | `user_id` | RESTRICT |
| `users` | `projects` | `created_by` | RESTRICT |
| `users` | `test_cases` | `created_by` | RESTRICT |
| `users` | `test_executions` | `executed_by` | RESTRICT |

All foreign keys use ON DELETE RESTRICT except project_assignments.project_id, which uses CASCADE. Deleting an eligible project removes its membership rows, but a project with linked test cases remains protected.

## 4. Constraints and business rules

| Constraint or rule | Implementation and purpose |
|---|---|
| Primary keys and NOT NULL | Unique row identity and mandatory attributes. |
| Unique role, priority, project and environment names | Prevent duplicate named lookup or master records. |
| Unique username and email | Prevent duplicate sign-in identities. |
| UNIQUE(category, status_name) | Prevent duplicate statuses within one category. |
| UNIQUE(project_id, case_code) | Test case codes are unique within a project, not globally. |
| UNIQUE(test_results.execution_id) | Prevent duplicate results for a run. |
| CHECK on statuses.category | Limits categories to PROJECT, TEST_CASE, RESULT and DEFECT. Does not enforce the category in referencing tables. |
| CHECK on project dates | End date may be NULL but cannot precede start date. |
| CHECK on defect severity | Limits severity to Critical, Major, Minor or Trivial. |
| Foreign keys | Prevent orphan records and protect referenced history. |
| Active accounts, test cases and environments | Application controls access and prevents new runs on inactive cases or environments. |
| Failed execution and defect dates | Application validates failed-only defect creation and maintains status-related dates; direct SQL limitations remain. |

The proposed integrity-fix script adds status-category enforcement and defect-date constraints/triggers. It is separate from the initialization schema and is not treated as deployed.

## 5. Indexes

The base DDL declares no standalone CREATE INDEX statements or nonunique INDEX clauses. InnoDB creates primary and unique indexes and requires supporting foreign-key indexes (automatically creating one where an existing suitable index is absent). The following describes the index coverage implied by the DDL, not a live SHOW INDEX inspection.

| Indexed columns | Purpose |
|---|---|
| Primary keys on all 11 tables | Identify rows and support key-based retrieval and joins. |
| roles.role_name; priorities.priority_name | Unique lookup names and efficient exact lookups. |
| statuses(category, status_name) | Unique status within category; category-based lookup. |
| users.username; users.email | Unique account identity and login lookup. |
| projects.project_name; test_environments.environment_name | Unique master names and exact-name lookup. |
| project_assignments(project_id, user_id) | Unique membership; project-first lookup. The user foreign key also needs a supporting index. |
| test_cases(project_id, case_code) | Unique case code per project and project-first retrieval. |
| test_results.execution_id | Unique run/result association and join support. |
| Remaining foreign-key columns listed in Section 3 | Support referential checks and related-record joins; existing indexes may be reused. |

No standalone date, severity or full-text index is declared in the base schema. Additional performance indexes should be based on query plans and measured workload, not reported as implemented without evidence.

## 6. Normalization

The existing Sprint 2 normalization review concludes that all 11 tables satisfy 1NF, 2NF and 3NF for the documented functional dependencies. Each field stores a single value, membership attributes depend on the complete composite key, and descriptive facts such as role names, project names and environment details are stored in their owning tables rather than repeated in dependent records. Executions reference test cases instead of duplicating project IDs; results reference executions. No normalization changes are reported as necessary. Integrity gaps are separate from normal-form violations.

## 7. Supported database operations

### Basic operations through the application

| Area | Create / retrieve / update / delete behavior |
|---|---|
| Users | Create, list, view and edit users; activate/deactivate instead of deleting; assign roles. |
| Projects | Create, list, view and edit projects; manage memberships; delete only eligible projects. |
| Environments | Create, list and edit environments; delete unused environments or deactivate used ones. |
| Test cases | Create, list, view and edit; delete unused cases; cases with execution history become Inactive. |
| Executions and results | Record executions and results, retrieve history, edit executions before results are recorded; authorized deletion of executions without defects also removes their result if present. |
| Defects | Create from failed executions, list/view, edit, assign, update resolution, retest and authorized delete. |
| Lookup tables | Seeded role, priority and status values support selections and validation; no separate general-purpose lookup CRUD screen is evidenced. |

Application operations are subject to role permissions, form validation and database constraints. SQL-level CRUD coverage is documented in the Sprint 3 QA report and is not identical to GUI permissions.

### Retrieval and advanced operations

| Operation | Implementation |
|---|---|
| Search and filtering | SQLAlchemy queries across projects, test cases, executions and defects, with applicable keyword, status and other criteria (`app/services/search.py`). |
| Failed tests | Filter execution results for Failed and join related testing records. |
| Unresolved defects | Retrieve defects in unresolved statuses and associated records. |
| Repeated failures | Group test runs by case and count failures. |
| Execution history | Retrieve historical runs and results. |
| Results by environment | Aggregate outcomes by environment. |
| Overall project testing status | Aggregate testing activity and defects by project. |
| Joins, grouping and aggregate functions | Implemented in application report queries (`app/services/reports.py`). |
| SQL views and stored procedures | Not present in the base schema; QA records DEF-004. Application service functions are not MySQL stored procedures. |

### Predefined transactions

The later application snapshot includes the following operations in `app/services/transactions.py`. The services stage related changes and the routes commit them together; the application can roll back on errors.

| Transaction | Behavior |
|---|---|
| Record test run | Creates an execution and its result together, optionally creating a defect for a failed run. |
| Retest defect | Creates a new run and result, closes a resolved defect on a pass or reopens it on a failure. |
| Hand over defects | Reassigns unresolved defects to another active developer and optionally deactivates the previous account in the same transaction. |

### Sample data and recorded test evidence

The team's Sprint 3 QA report (November 28, 2026) records the following populated tables:

| Table | Rows |
|---|---:|
| roles | 4 |
| priorities | 4 |
| statuses | 17 |
| users | 11 |
| projects | 4 |
| project_assignments | 13 |
| test_environments | 6 |
| test_cases | 19 |
| test_executions | 40 |
| test_results | 39 |
| defects | 10 |

The team reported 85 of 93 database tests passing against MySQL 8.0.46. With proposed integrity fixes applied in a separate test run, 90 of 93 passed. These are historical recorded test outcomes, not evidence that the proposed fixes have been merged or deployed.

## 8. Design differences and outstanding technical confirmations

| Item | Available implementation / action |
|---|---|
| EER model and final schema | The design package lists EER/schema submission as pending; obtain the approved artifact and compare it with the implemented DDL before confirming design alignment. |
| Status category enforcement (DEF-001) | Base SQL permits wrong-category status references. Proposed fixes exist; confirm whether accepted and applied. |
| Defects on failed runs (DEF-002) | Application enforces the rule; base SQL does not. Confirm the intended enforcement approach. |
| Defect date consistency (DEF-003) | Proposed checks and triggers address date/status inconsistencies; confirm deployment. |
| Advanced SQL objects (DEF-004) | Application queries and transactions exist, but database views and stored procedures are not in the base schema. Confirm the final implementation or agreed scope. |
| Historical record removal | Application protects used test cases by marking them inactive and blocks deletion of used environments; an authorized execution deletion route exists for runs without defects. Confirm that final deletion policy aligns with the approved history requirement. |

The existing [defect log](../testing/Defect_Log.md) contains detailed findings and should remain the source for defect tracking. Formal comparison to the approved EER design and technical confirmation with Syed Aziz and Kendrick Kwiwongbaye are pending. This document does not claim reviewer approval or completion of those coordination steps.

## 9. References

- [Draft MySQL schema](../../database/draft_schema.sql)
- [Sample data](../../database/sample_data.sql)
- [Proposed integrity fixes](../../database/proposed_integrity_fixes.sql)
- [Sprint 2 Design Package](Sprint_2_Design_Package.md)
- [Flask Architecture and Connection Plan](Sprint_2_Flask_Architecture_and_Connection_Plan.md)
- [Data Dictionary](Data_Dictionary.md) and [Normalization Review](Sprint_2_Data_Dictionary_and_Normalization_Review.md)
- [Sprint 3 Sample Data and CRUD Test Results](../testing/Sprint_3_Sample_Data_and_CRUD_Test_Results.md)
- [Database test results](../testing/DB_Test_Results.csv) and [proposed-fix results](../testing/DB_Test_Results_with_proposed_fixes.csv)
- [Defect Log](../testing/Defect_Log.md)
- [Application models](../../app/models), [routes](../../app/routes), [search](../../app/services/search.py), [reports](../../app/services/reports.py), [transactions](../../app/services/transactions.py)
- [Project Proposal](../Project_Proposal.pdf) and [Sprint 1 Requirements Package](../requirements/Sprint_1_Requirements_Package.md)
- Approved EER diagram: link pending confirmation from the design team.
