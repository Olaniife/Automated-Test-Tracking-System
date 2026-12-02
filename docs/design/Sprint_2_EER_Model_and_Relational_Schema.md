# Sprint 2: EER Model and Relational Schema

**Project:** Automated Test Tracking System
**Sprint:** Sprint 2 - System and Database Design
**GitHub Issue:** #9
**Owner:** Syed Aziz
**Reviewer:** Abhishek Adile
**Status:** Submitted for review

## 1. Purpose

This document defines the initial Enhanced Entity-Relationship model and relational schema for the Automated Test Tracking System. It identifies entities, attributes, primary and foreign keys, relationships, cardinalities, and business rules.

The draft SQL implementation is [`database/draft_schema.sql`](../../database/draft_schema.sql). This document is the design deliverable used to review that implementation. It does not apply schema changes beyond the existing draft.

## 2. EER Model

```mermaid
erDiagram
    ROLES ||--o{ USERS : "assigned to"
    PRIORITIES ||--o{ TEST_CASES : "ranks"
    PRIORITIES ||--o{ DEFECTS : "ranks"
    STATUSES ||--o{ PROJECTS : "describes"
    STATUSES ||--o{ TEST_CASES : "describes"
    STATUSES ||--o{ TEST_RESULTS : "classifies"
    STATUSES ||--o{ DEFECTS : "tracks"
    USERS ||--o{ PROJECTS : "creates"
    USERS ||--o{ PROJECT_ASSIGNMENTS : "participates through"
    PROJECTS ||--o{ PROJECT_ASSIGNMENTS : "has"
    PROJECTS ||--o{ TEST_CASES : "contains"
    USERS ||--o{ TEST_CASES : "creates"
    TEST_CASES ||--o{ TEST_EXECUTIONS : "is run as"
    TEST_ENVIRONMENTS ||--o{ TEST_EXECUTIONS : "supports"
    USERS ||--o{ TEST_EXECUTIONS : "performs"
    TEST_EXECUTIONS ||--o| TEST_RESULTS : "produces"
    TEST_EXECUTIONS ||--o{ DEFECTS : "exposes"
    USERS ||--o{ DEFECTS : "reports"
    USERS ||--o{ DEFECTS : "is assigned"
```

The final relationship from `USERS` to `DEFECTS` represents two separate foreign keys:
`defects.reported_by` and `defects.assigned_to`.

## 3. Entity and Attribute Summary

| Entity | Primary key | Important attributes | Foreign keys |
|---|---|---|---|
| Roles | `role_id` | `role_name`, `description` | None |
| Priorities | `priority_id` | `priority_name`, `sort_order` | None |
| Statuses | `status_id` | `category`, `status_name` | None |
| Users | `user_id` | Name, username, email, password hash, active flag, timestamps | `role_id` |
| Projects | `project_id` | Name, description, start/end dates, timestamp | `status_id`, `created_by` |
| Project assignments | Composite (`project_id`, `user_id`) | Responsibility, assigned timestamp | `project_id`, `user_id` |
| Test environments | `environment_id` | Name, operating system, browser, software version, configuration, active flag | None |
| Test cases | `test_case_id` | Project case code, title, description, expected result, timestamps | `project_id`, `priority_id`, `status_id`, `created_by` |
| Test executions | `execution_id` | Execution date, configuration notes, timestamp | `test_case_id`, `environment_id`, `executed_by` |
| Test results | `result_id` | Actual result, notes, recorded timestamp | `execution_id`, `status_id` |
| Defects | `defect_id` | Title, description, severity, corrective action, notes, dates | `execution_id`, `priority_id`, `status_id`, `reported_by`, `assigned_to` |

## 4. Keys and Cardinalities

| Relationship | Cardinality | Implementation | Delete rule |
|---|---|---|---|
| Role to users | 1:M | `users.role_id` | RESTRICT |
| Priority to test cases | 1:M | `test_cases.priority_id` | RESTRICT |
| Priority to defects | 1:M | `defects.priority_id` | RESTRICT |
| Status to projects/test cases/results/defects | 1:M per entity | Corresponding `status_id` | RESTRICT |
| User to projects created | 1:M | `projects.created_by` | RESTRICT |
| Project and user through assignment | M:N | Composite-key `project_assignments` | Cascade project; restrict user |
| Project to test cases | 1:M | `test_cases.project_id` | RESTRICT |
| User to test cases created | 1:M | `test_cases.created_by` | RESTRICT |
| Test case to executions | 1:M | `test_executions.test_case_id` | RESTRICT |
| Environment to executions | 1:M | `test_executions.environment_id` | RESTRICT |
| User to executions performed | 1:M | `test_executions.executed_by` | RESTRICT |
| Execution to test result | 1:0/1 | `test_results.execution_id` plus UNIQUE | RESTRICT |
| Execution to defects | 1:M | `defects.execution_id` | RESTRICT |
| User to defects reported | 1:M | `defects.reported_by` | RESTRICT |
| User to defects assigned | 1:0/M | `defects.assigned_to` | RESTRICT |

## 5. Initial Relational Schema

The approved design should use the following tables. The SQL definition is available in the draft schema.

```text
roles(role_id, role_name, description)
priorities(priority_id, priority_name, sort_order)
statuses(status_id, category, status_name)

users(user_id, role_id, first_name, last_name, username, email,
      password_hash, is_active, created_at, updated_at)
projects(project_id, project_name, description, start_date, end_date,
         status_id, created_by, created_at)
project_assignments(project_id, user_id, responsibility, assigned_at)

test_environments(environment_id, environment_name, operating_system,
                  browser, software_version, configuration, is_active)
test_cases(test_case_id, project_id, case_code, title, description,
           expected_result, priority_id, status_id, created_by,
           created_at, updated_at)

test_executions(execution_id, test_case_id, environment_id, executed_by,
                execution_date, configuration_notes, created_at)
test_results(result_id, execution_id, status_id, actual_result, notes,
             recorded_at)
defects(defect_id, execution_id, title, description, severity, priority_id,
        status_id, reported_by, assigned_to, corrective_action,
        resolution_notes, reported_date, assigned_date, resolved_date,
        closed_date)
```

The relational schema uses a status lookup instead of storing status text repeatedly. Priority and role lookups also prevent inconsistent names. `project_assignments` resolves the many-to-many relationship between projects and users.

## 6. Candidate Keys and Constraints

- `roles.role_id` is a surrogate primary key; `role_name` is unique.
- `priorities.priority_id` is primary; `priority_name` is unique.
- `statuses.status_id` is primary; `(category, status_name)` is unique.
- `users.user_id` is primary; `username` and `email` are unique.
- `projects.project_id` is primary; `project_name` is unique.
- `project_assignments` uses `(project_id, user_id)` as a composite primary key.
- `test_environments.environment_id` is primary; `environment_name` is unique.
- `test_cases.test_case_id` is primary; `(project_id, case_code)` is unique.
- `test_executions.execution_id` is primary.
- `test_results.execution_id` is unique so an execution has at most one result.
- `defects.defect_id` is primary.
- Project end dates cannot precede start dates.
- Severity and status values are limited to approved domains.

## 7. Business Rules

1. A user must have exactly one role.
2. A project must have one project status and one user who created it.
3. A project can contain zero or many test cases and can have many assigned users.
4. A project assignment is unique for each project and user pair.
5. A test case belongs to exactly one project.
6. Case codes are unique only within a project.
7. An execution must identify one test case, one environment, and one tester.
8. An execution can produce at most one test result.
9. A defect must identify the execution that exposed it.
10. Defects are reported by a user and may optionally be assigned to a developer.
11. A lookup value marked RESTRICT cannot be deleted while dependent records exist.
12. Project assignments are removed when their project is deleted; a project member record is not deleted as an independent orphan.
13. The system records automated testing activity but does not execute automated tests.

## 8. Relationship with Other Sprint Documents

- [`Sprint_2_Data_Dictionary_and_Normalization_Review.md`](Sprint_2_Data_Dictionary_and_Normalization_Review.md) verifies column definitions and normalization.
- [`Sprint_2_Flask_Architecture_and_Connection_Plan.md`](Sprint_2_Flask_Architecture_and_Connection_Plan.md) maps these entities to Flask-SQLAlchemy models.
- [`database/draft_schema.sql`](../../database/draft_schema.sql) provides the initial SQL implementation for review.

## 9. Review and Approval

Abhishek Adile should verify:

- [ ] Every required entity and attribute is represented.
- [ ] Primary and foreign keys support the required relationships.
- [ ] Cardinalities match the automation workflow and user stories.
- [ ] The relational schema matches the EER model.
- [ ] Constraints preserve valid records and reject invalid relationships.
- [ ] The design is ready for implementation and schema approval.
