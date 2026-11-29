# Sprint 2: Data Dictionary and Third Normal Form Review

## Project Information

**Project:** Automated Test Tracking System  
**Course:** CSCI 695: Advanced Database Systems  
**Sprint:** Sprint 2: System and Database Design  
**GitHub Issue:** #14: Prepare the data dictionary and verify normalization through 3NF  
**Owner:** Abhishek Adile  
**Reviewer:** Syed Aziz  
**Status:** Submitted for review  
**Schema reviewed:** [`database/draft_schema.sql`](../../database/draft_schema.sql) (the schema the application and its 404 automated tests use; it is still labelled "draft / not the approved schema" in its header)  
**Companion file:** [Data Dictionary](Data_Dictionary.md): every column of every table

## 1. Summary

- The data dictionary covers **all 11 tables and 77 columns**. For each column it gives the description, data type, length, whether it is required, the default, and its primary-key, foreign-key, unique and CHECK rules. It also lists all 19 foreign-key relationships with their delete rules.
- The dictionary is **generated from MySQL's own catalog** (`scripts/generate_data_dictionary.py` reads `information_schema`), so it cannot drift from the schema. Re-run it after any approved schema change (Section 6).
- **Result of the normalization review: the schema satisfies First, Second and Third Normal Form.** No table needs to be split, merged or restructured to reach 3NF (Sections 3 to 5).
- The review found **no normal-form violations**, but it found **design risks around data integrity** that normal forms do not cover. They are listed in Section 5 and are logged as defects DEF-001 and DEF-003 in the [defect log](../testing/Defect_Log.md). A tested fix script is proposed in [`database/proposed_integrity_fixes.sql`](../../database/proposed_integrity_fixes.sql).
- Nothing in the approved design has been changed. Corrections need Syed Aziz's decision first (Section 7).

## 2. How the review was done

1. Read every table in `draft_schema.sql`, and the column list MySQL reports (`information_schema.columns`).
2. Wrote down the **functional dependencies** of each table: which columns determine which other columns.
3. Applied the definitions:
   - **1NF:** every column holds one atomic value, and there are no repeating groups or multi-valued attributes.
   - **2NF:** the table is in 1NF and no non-key column depends on only *part* of a composite key.
   - **3NF:** the table is in 2NF and no non-key column depends on another non-key column (no transitive dependency).
4. **Tested the dependency claims against the sample data** in MySQL, because a dependency that is claimed but false in the data would be a design problem. Section 4 shows the queries and their results.

## 3. Functional dependencies and verdict per table

`->` reads "determines". A candidate key is any column set that determines every other column.

| Table | Primary key | Other candidate keys | Functional dependencies (non-key columns depend only on a key) | 1NF | 2NF | 3NF |
|---|---|---|---|---|---|---|
| `roles` | `role_id` | `role_name` | `role_id -> role_name, description` | Yes | Yes | Yes |
| `priorities` | `priority_id` | `priority_name` | `priority_id -> priority_name, sort_order` | Yes | Yes | Yes |
| `statuses` | `status_id` | `(category, status_name)` | `status_id -> category, status_name` | Yes | Yes | Yes |
| `users` | `user_id` | `username`, `email` | `user_id -> role_id, first_name, last_name, username, email, password_hash, is_active, created_at, updated_at`. The role *name* is not stored, only `role_id`, so there is no `role_id -> role_name` dependency inside this table. | Yes | Yes | Yes |
| `projects` | `project_id` | `project_name` | `project_id -> project_name, description, start_date, end_date, status_id, created_by, created_at` | Yes | Yes | Yes |
| `project_assignments` | `(project_id, user_id)` | none | `(project_id, user_id) -> responsibility, assigned_at`. **Both** non-key columns need the whole key: the same person has different responsibilities in different projects (query Q3). | Yes | Yes | Yes |
| `test_environments` | `environment_id` | `environment_name` | `environment_id -> environment_name, operating_system, browser, software_version, configuration, is_active`. The three descriptive columns do not determine each other (queries Q1 and Q2). | Yes | Yes | Yes |
| `test_cases` | `test_case_id` | `(project_id, case_code)` | `test_case_id -> project_id, case_code, title, description, expected_result, priority_id, status_id, created_by, created_at, updated_at` | Yes | Yes | Yes |
| `test_executions` | `execution_id` | none | `execution_id -> test_case_id, environment_id, executed_by, execution_date, configuration_notes, created_at`. The project is **not** stored here; it is reached through `test_case_id -> project_id`, which avoids a transitive dependency. | Yes | Yes | Yes |
| `test_results` | `result_id` | `execution_id` | `result_id -> execution_id, status_id, actual_result, notes, recorded_at` | Yes | Yes | Yes |
| `defects` | `defect_id` | none | `defect_id -> execution_id, title, description, severity, priority_id, status_id, reported_by, assigned_to, corrective_action, resolution_notes, reported_date, assigned_date, resolved_date, closed_date`. Severity does not determine priority (query Q4). | Yes | Yes | Yes |

### Why each normal form holds

- **1NF.** Every column is a single value of one type (INT, VARCHAR, TEXT, DATE, DATETIME, BOOLEAN). There are no comma-separated lists, no numbered repeating columns such as `phone1, phone2`, and no nested records. Query Q6 confirms no environment column holds a list. A project's team is stored as *rows* in `project_assignments`, not as a list inside `projects`.
- **2NF.** Ten of the eleven tables use a single-column primary key, so a partial dependency is impossible in them. The only table with a composite primary key is `project_assignments`, and one other table has a composite *candidate* key:
  - `project_assignments`: `responsibility` and `assigned_at` describe the *membership* of one user in one project, so they need both key columns.
  - `statuses` has a composite *candidate* key `(category, status_name)`, but its primary key is the single column `status_id`, and both non-key columns are the key's own parts, so nothing depends on part of a key.
- **3NF.** Every descriptive fact is stored in the one table that owns it, and other tables point to it with a foreign key:

  | Fact | Stored only in | Referenced by |
  |---|---|---|
  | Role name | `roles` | `users.role_id` |
  | Priority name and order | `priorities` | `test_cases`, `defects` |
  | Status name | `statuses` | `projects`, `test_cases`, `test_results`, `defects` |
  | Project name and dates | `projects` | `test_cases`, `project_assignments` |
  | Test-case title and expected result | `test_cases` | `test_executions` |
  | Environment details | `test_environments` | `test_executions` |
  | Person's name and email | `users` | every `created_by`, `executed_by`, `reported_by`, `assigned_to` |

  No table stores a copy of another table's fact, so changing a role name, project name or environment in one place cannot leave stale copies elsewhere (no update anomaly). A user, role, environment or project can be added without needing a dependent row (no insertion anomaly). Deleting an execution does not delete the only copy of a test case, environment or user (no deletion anomaly), and `ON DELETE RESTRICT` blocks the deletes that would orphan history.

## 4. Evidence: dependency checks run against the sample data

Run on MySQL 8.0.46 with the loaded sample data (`database/sample_data.sql`).

| # | Question tested | Query | Result | Meaning |
|---|---|---|---|---|
| Q1 | Does `browser` determine `operating_system`? | `SELECT browser, COUNT(DISTINCT operating_system) FROM test_environments GROUP BY browser` | `Chrome` appears with **2** operating systems (Windows 11 and Windows 10) | No. `browser -> operating_system` is false, so there is no transitive dependency through browser. |
| Q2 | Does `operating_system` determine `browser`? | same, swapped | `Windows 11` appears with **2** browsers (Chrome, Edge) | No. |
| Q3 | Does a user always have the same `responsibility`? | `SELECT user_id, COUNT(DISTINCT responsibility) FROM project_assignments GROUP BY user_id HAVING COUNT(*) > 1` | 3 of the 4 multi-project users have **2** different responsibilities | Responsibility depends on `(project, user)` together, not on the user alone. This is why `responsibility` correctly stays in `project_assignments`. |
| Q4 | Does `severity` determine `priority_id` in `defects`? | `SELECT severity, COUNT(DISTINCT priority_id) FROM defects GROUP BY severity` | `Major` and `Minor` each map to **2** priorities | No. Severity (impact) and priority (urgency) are independent, so keeping both is correct. |
| Q5 | Does `case_code` alone identify a test case? | `SELECT case_code, COUNT(DISTINCT title) FROM test_cases GROUP BY case_code HAVING COUNT(*) > 1` | No rows (the unique key is `(project_id, case_code)`; the same code in two projects is allowed by design, tested in DB-061) | `case_code` is only unique *within* a project, so the composite candidate key is correct. |
| Q6 | Does any environment column hold a list? | `SELECT COUNT(*) FROM test_environments WHERE browser LIKE '%,%' OR operating_system LIKE '%,%' OR software_version LIKE '%,%'` | **0** | No multi-valued attributes. |

## 5. Findings and recommendations

### 5.1 Normal-form violations

**None found.** No schema change is needed to reach 1NF, 2NF or 3NF.

### 5.2 Design risks (not normal-form violations)

These do not break normalization, but they let *invalid data* into the database, which defeats the "constraints help maintain the accuracy and consistency of the data" goal in the project proposal. Each was **confirmed by a failing test** that is saved in the repository.

| ID | Finding | Evidence | Severity | Recommended change |
|---|---|---|---|---|
| R1 (DEF-001) | **A status of the wrong kind can be stored.** `statuses.category` says whether a status is for a PROJECT, TEST_CASE, RESULT or DEFECT, but the four tables that point at `statuses` use a plain foreign key. MySQL therefore accepts a project with the status "Failed", a test case with "Passed", a result with "Open", etc. The application prevents it in its forms, but the database does not. | Tests DB-086, DB-087, DB-088: MySQL accepted all three invalid rows. | Major | Add a check that the status belongs to the right category. `database/proposed_integrity_fixes.sql` does this with a function and eight `BEFORE INSERT/UPDATE` triggers. After applying it, DB-086 to DB-088 pass. |
| R2 (DEF-003) | **Defect dates and status can disagree.** MySQL accepts a defect resolved *before* it was reported, and a status of Closed with no closed date. `status_id` and the date columns carry overlapping information, so they can contradict each other. | Tests DB-090 and DB-093. | Minor | Add `CHECK` constraints for date order, and a trigger so Resolved/Closed defects must have their dates. Included in the proposed script. After applying it, DB-090 and DB-093 pass. |
| R3 (DEF-002) | **A defect can be linked to an execution that did not fail.** The proposal says defects are connected to *failed* executions. Only the application enforces this. | Test DB-089: MySQL accepted a defect on a Passed execution. | Minor | Recommend keeping this as an application rule and documenting it. A database trigger would break the "record test run" transaction, because the defect row can be inserted before the result row inside the same commit. Syed to decide. |
| R4 | **No record of defect status changes.** Only the current status and four dates are kept. If a defect is reopened, the earlier resolved date is cleared. | Review of `defects`; behavior seen in test ST-002. | Information | Optional: add a `defect_history` table (defect, old status, new status, who, when) if an audit trail is wanted. Not required by the proposal. |

### 5.3 Design choices reviewed and accepted

| Choice | Reason it is acceptable |
|---|---|
| `test_results` is a separate table with a one-to-one link (`UNIQUE execution_id`) to `test_executions` | An execution can exist before its result is known (sample execution #40). The split also lets a result be recorded later. Both tables are in 3NF. |
| `severity` is a text column with a `CHECK` list, not a lookup table | A fixed four-value domain is enforced by the constraint; a lookup table would add a join without removing any duplication that causes an anomaly. |
| Free-text `operating_system`, `browser`, `software_version` in `test_environments` | The environment as a whole is the entity. The three values do not determine each other (Q1, Q2), so there is no dependency to remove. Splitting them into more lookup tables is optional. A unique key on the three values would be wrong because two environments may differ only in `configuration`. |
| `case_code` unique per project, not globally | Matches the proposal: each project numbers its own test cases. |
| `created_by`, `executed_by`, `reported_by`, `assigned_to` all point to `users` | One person table, several roles in a relationship; no duplication of names. |

## 6. Keeping the data dictionary current

After any approved schema change:

```
uv run python scripts/generate_data_dictionary.py
```

This rebuilds the database from `database/draft_schema.sql`, reads MySQL's catalog, and rewrites [`Data_Dictionary.md`](Data_Dictionary.md). Only the plain-English descriptions inside the script are written by hand. If a column is added, the script stops with a missing-description error, so a column cannot be left undocumented.

## 7. Approval and open items

| Item | Status |
|---|---|
| Data dictionary complete for the proposed schema | Done |
| 1NF, 2NF, 3NF verified | Done: all 11 tables comply |
| Design problems documented | Done: R1 to R4 above |
| Corrections coordinated with Syed Aziz | **Pending.** The schema is still the draft. This review recommends the changes; it does not apply them. |
| Data dictionary updated after approved changes | **Pending Syed's decision** on R1 to R3. Re-run the generator once the schema is approved. |
| Reviewer approval (Syed Aziz) | **Pending** |

Questions for Syed Aziz:

1. Is `draft_schema.sql` the schema to approve, or is another version coming?
2. Do you approve adding `proposed_integrity_fixes.sql` (R1 and R2) to the schema?
3. For R3, should "defects only on failed executions" stay an application rule?
4. Do you want a `defect_history` table (R4)?
