# Data Dictionary

**Project:** Automated Test Tracking System  |  **Course:** CSCI 695, Advanced Database Systems  
**Source:** `database/draft_schema.sql` (MySQL 8.0). Types, lengths, keys, defaults and CHECK rules are generated from `information_schema` by `scripts/generate_data_dictionary.py`, so they always match the schema. **Prepared for issue #14. Status: for review by Syed Aziz.**

Legend: **PK** primary key, **FK** foreign key, **UQ** unique, **Req** = NOT NULL (required). Length applies to text columns only. Delete rule: RESTRICT means the parent row cannot be deleted while child rows exist.

## Table overview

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
| `test_executions` | One row each time a test case is run, in one environment, by one tester. Rows are kept forever (history). |
| `test_results` | The outcome (Passed, Failed, Blocked, Skipped) of one execution. At most one result per execution. |
| `defects` | Problems found by a failed execution, with their assignment and resolution progress. |

## `roles`

The four user roles (Administrator, Test Manager, Tester, Developer). Lookup table.

| Column | Description | Data type | Length | Req | Default | Keys and constraints |
|---|---|---|---|---|---|---|
| `role_id` | Surrogate primary key. | INT |  | Yes | auto-increment | PK |
| `role_name` | Role name shown to users. | VARCHAR(50) | 50 | Yes |  | UQ |
| `description` | What the role is allowed to do. | VARCHAR(255) | 255 | No |  |  |

## `priorities`

Priority levels (Low to Critical) used by test cases and defects. Lookup table.

| Column | Description | Data type | Length | Req | Default | Keys and constraints |
|---|---|---|---|---|---|---|
| `priority_id` | Surrogate primary key. | INT |  | Yes | auto-increment | PK |
| `priority_name` | Low, Medium, High or Critical. | VARCHAR(20) | 20 | Yes |  | UQ |
| `sort_order` | 1 (lowest) to 4 (highest); used to order lists. | TINYINT |  | Yes |  |  |

## `statuses`

Every status value, grouped by the record type it belongs to (PROJECT, TEST_CASE, RESULT, DEFECT). Lookup table.

| Column | Description | Data type | Length | Req | Default | Keys and constraints |
|---|---|---|---|---|---|---|
| `status_id` | Surrogate primary key. | INT |  | Yes | auto-increment | PK |
| `category` | Which record type the status belongs to: PROJECT, TEST_CASE, RESULT or DEFECT. | VARCHAR(20) | 20 | Yes |  | UQ with status_name; CHECK (`category` in ('PROJECT','TEST_CASE','RESULT','DEFECT')) |
| `status_name` | Status name, unique within its category. | VARCHAR(30) | 30 | Yes |  | UQ with category |

## `users`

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

## `projects`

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

## `project_assignments`

Which users work on which project (many-to-many between users and projects).

| Column | Description | Data type | Length | Req | Default | Keys and constraints |
|---|---|---|---|---|---|---|
| `project_id` | The project (part of the primary key). | INT |  | Yes |  | PK; FK to `projects.project_id` (CASCADE) |
| `user_id` | The team member (part of the primary key). | INT |  | Yes |  | PK; FK to `users.user_id` (RESTRICT) |
| `responsibility` | Optional free-text role on this project, for example 'Lead tester'. | VARCHAR(100) | 100 | No |  |  |
| `assigned_at` | When the user joined the project team. | DATETIME |  | Yes | CURRENT_TIMESTAMP |  |

## `test_environments`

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

## `test_cases`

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

## `test_executions`

One row each time a test case is run, in one environment, by one tester. Rows are kept forever (history).

| Column | Description | Data type | Length | Req | Default | Keys and constraints |
|---|---|---|---|---|---|---|
| `execution_id` | Surrogate primary key. | INT |  | Yes | auto-increment | PK |
| `test_case_id` | The test case that was run. | INT |  | Yes |  | FK to `test_cases.test_case_id` (RESTRICT) |
| `environment_id` | The environment it was run in. | INT |  | Yes |  | FK to `test_environments.environment_id` (RESTRICT) |
| `executed_by` | The tester who ran it. | INT |  | Yes |  | FK to `users.user_id` (RESTRICT) |
| `execution_date` | When the run took place (not in the future; checked by the application). | DATETIME |  | Yes |  |  |
| `configuration_notes` | Build number or other run-specific notes. | TEXT | 65535 | No |  |  |
| `created_at` | When the row was recorded. | DATETIME |  | Yes | CURRENT_TIMESTAMP |  |

## `test_results`

The outcome (Passed, Failed, Blocked, Skipped) of one execution. At most one result per execution.

| Column | Description | Data type | Length | Req | Default | Keys and constraints |
|---|---|---|---|---|---|---|
| `result_id` | Surrogate primary key. | INT |  | Yes | auto-increment | PK |
| `execution_id` | The execution this is the outcome of; unique, so one result per execution. | INT |  | Yes |  | UQ; FK to `test_executions.execution_id` (RESTRICT) |
| `status_id` | Passed, Failed, Blocked or Skipped (must be a RESULT status). | INT |  | Yes |  | FK to `statuses.status_id` (RESTRICT) |
| `actual_result` | What actually happened. | TEXT | 65535 | Yes |  |  |
| `notes` | Optional extra notes. | TEXT | 65535 | No |  |  |
| `recorded_at` | When the result was saved. | DATETIME |  | Yes | CURRENT_TIMESTAMP |  |

## `defects`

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

## Relationships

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

