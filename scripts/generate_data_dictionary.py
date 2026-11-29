"""Generate docs/design/Data_Dictionary.md from the live MySQL schema (information_schema).

Run:  uv run python scripts/generate_data_dictionary.py
Types, lengths, nullability, defaults, keys and CHECK rules are read from MySQL, so the
document cannot drift from database/draft_schema.sql. Only the plain-English descriptions
below are written by hand.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from qa import db  # noqa: E402

OUT = Path(__file__).resolve().parents[1] / "docs" / "design" / "Data_Dictionary.md"

TABLE_PURPOSE = {
    "roles": "The four user roles (Administrator, Test Manager, Tester, Developer). Lookup table.",
    "priorities": "Priority levels (Low to Critical) used by test cases and defects. Lookup table.",
    "statuses": "Every status value, grouped by the record type it belongs to (PROJECT, TEST_CASE, RESULT, DEFECT). Lookup table.",
    "users": "People who can sign in. Each user has exactly one role. Users are deactivated, never deleted, so history is kept.",
    "projects": "Software projects whose testing is tracked.",
    "project_assignments": "Which users work on which project (many-to-many between users and projects).",
    "test_environments": "Operating system / browser / version combinations that tests run in.",
    "test_cases": "Reusable test definitions that belong to one project.",
    "test_executions": "One row each time a test case is run, in one environment, by one tester. Rows are kept forever (history).",
    "test_results": "The outcome (Passed, Failed, Blocked, Skipped) of one execution. At most one result per execution.",
    "defects": "Problems found by a failed execution, with their assignment and resolution progress.",
}

DESC = {
    ("roles", "role_id"): "Surrogate primary key.",
    ("roles", "role_name"): "Role name shown to users.",
    ("roles", "description"): "What the role is allowed to do.",
    ("priorities", "priority_id"): "Surrogate primary key.",
    ("priorities", "priority_name"): "Low, Medium, High or Critical.",
    ("priorities", "sort_order"): "1 (lowest) to 4 (highest); used to order lists.",
    ("statuses", "status_id"): "Surrogate primary key.",
    ("statuses", "category"): "Which record type the status belongs to: PROJECT, TEST_CASE, RESULT or DEFECT.",
    ("statuses", "status_name"): "Status name, unique within its category.",
    ("users", "user_id"): "Surrogate primary key.",
    ("users", "role_id"): "The user's role.",
    ("users", "first_name"): "Given name.",
    ("users", "last_name"): "Family name.",
    ("users", "username"): "Sign-in name; letters, digits, dot, dash, underscore; 3-50 characters (enforced by the application).",
    ("users", "email"): "Email address, also usable to sign in.",
    ("users", "password_hash"): "Salted scrypt hash of the password. The password itself is never stored.",
    ("users", "is_active"): "FALSE once an Administrator deactivates the account; the user can no longer sign in.",
    ("users", "created_at"): "When the account was created.",
    ("users", "updated_at"): "Set automatically by MySQL whenever the row changes.",
    ("projects", "project_id"): "Surrogate primary key.",
    ("projects", "project_name"): "Project name; unique.",
    ("projects", "description"): "Optional description.",
    ("projects", "start_date"): "Date testing starts.",
    ("projects", "end_date"): "Optional end date; never before the start date.",
    ("projects", "status_id"): "Project status (must be a PROJECT status).",
    ("projects", "created_by"): "User who created the project.",
    ("projects", "created_at"): "When the row was created.",
    ("project_assignments", "project_id"): "The project (part of the primary key).",
    ("project_assignments", "user_id"): "The team member (part of the primary key).",
    ("project_assignments", "responsibility"): "Optional free-text role on this project, for example 'Lead tester'.",
    ("project_assignments", "assigned_at"): "When the user joined the project team.",
    ("test_environments", "environment_id"): "Surrogate primary key.",
    ("test_environments", "environment_name"): "Display name; unique.",
    ("test_environments", "operating_system"): "Operating system and version.",
    ("test_environments", "browser"): "Browser or client, if relevant.",
    ("test_environments", "software_version"): "Version of the browser/client.",
    ("test_environments", "configuration"): "Other relevant setup notes.",
    ("test_environments", "is_active"): "FALSE = retired; cannot be chosen for new executions but old runs keep it.",
    ("test_cases", "test_case_id"): "Surrogate primary key.",
    ("test_cases", "project_id"): "The project the test case belongs to.",
    ("test_cases", "case_code"): "Human-readable identifier such as REG-001; unique within the project.",
    ("test_cases", "title"): "Short title.",
    ("test_cases", "description"): "Steps to perform.",
    ("test_cases", "expected_result"): "What should happen if the system is correct.",
    ("test_cases", "priority_id"): "Importance of the test case.",
    ("test_cases", "status_id"): "Draft, Active or Inactive (must be a TEST_CASE status). Only Active cases can be run.",
    ("test_cases", "created_by"): "User who wrote the test case.",
    ("test_cases", "created_at"): "When the row was created.",
    ("test_cases", "updated_at"): "Set automatically by MySQL whenever the row changes.",
    ("test_executions", "execution_id"): "Surrogate primary key.",
    ("test_executions", "test_case_id"): "The test case that was run.",
    ("test_executions", "environment_id"): "The environment it was run in.",
    ("test_executions", "executed_by"): "The tester who ran it.",
    ("test_executions", "execution_date"): "When the run took place (not in the future; checked by the application).",
    ("test_executions", "configuration_notes"): "Build number or other run-specific notes.",
    ("test_executions", "created_at"): "When the row was recorded.",
    ("test_results", "result_id"): "Surrogate primary key.",
    ("test_results", "execution_id"): "The execution this is the outcome of; unique, so one result per execution.",
    ("test_results", "status_id"): "Passed, Failed, Blocked or Skipped (must be a RESULT status).",
    ("test_results", "actual_result"): "What actually happened.",
    ("test_results", "notes"): "Optional extra notes.",
    ("test_results", "recorded_at"): "When the result was saved.",
    ("defects", "defect_id"): "Surrogate primary key.",
    ("defects", "execution_id"): "The failed execution that revealed the defect.",
    ("defects", "title"): "Short summary.",
    ("defects", "description"): "Details and how to reproduce.",
    ("defects", "severity"): "Critical, Major, Minor or Trivial (CHECK constraint).",
    ("defects", "priority_id"): "How urgently it should be fixed.",
    ("defects", "status_id"): "Open, Assigned, In Progress, Resolved, Closed or Reopened (must be a DEFECT status).",
    ("defects", "reported_by"): "User who reported it.",
    ("defects", "assigned_to"): "Developer responsible, if assigned.",
    ("defects", "corrective_action"): "What was done to fix it (required by the application before Resolved/Closed).",
    ("defects", "resolution_notes"): "Optional notes about the fix or its verification.",
    ("defects", "reported_date"): "When the defect was reported.",
    ("defects", "assigned_date"): "When it was assigned to a Developer.",
    ("defects", "resolved_date"): "When it was marked Resolved.",
    ("defects", "closed_date"): "When it was verified and Closed.",
}

ORDER = ["roles", "priorities", "statuses", "users", "projects", "project_assignments",
         "test_environments", "test_cases", "test_executions", "test_results", "defects"]


def main():
    db.reset_database(with_sample_data=False)
    schema = "automated_test_tracking"
    cols = db.query("""SELECT TABLE_NAME t, COLUMN_NAME c, ORDINAL_POSITION o, COLUMN_TYPE ty, DATA_TYPE dt, CHARACTER_MAXIMUM_LENGTH len,
        IS_NULLABLE nul, COLUMN_DEFAULT df, EXTRA ex FROM information_schema.columns WHERE TABLE_SCHEMA=%s ORDER BY TABLE_NAME, ORDINAL_POSITION""", (schema,))
    keys = db.query("""SELECT k.TABLE_NAME t, k.COLUMN_NAME c, k.CONSTRAINT_NAME n, tc.CONSTRAINT_TYPE ty, k.REFERENCED_TABLE_NAME rt,
        k.REFERENCED_COLUMN_NAME rc FROM information_schema.key_column_usage k JOIN information_schema.table_constraints tc
        ON tc.CONSTRAINT_SCHEMA=k.CONSTRAINT_SCHEMA AND tc.TABLE_NAME=k.TABLE_NAME AND tc.CONSTRAINT_NAME=k.CONSTRAINT_NAME
        WHERE k.TABLE_SCHEMA=%s""", (schema,))
    fks = db.query("""SELECT TABLE_NAME t, CONSTRAINT_NAME n, DELETE_RULE d FROM information_schema.referential_constraints WHERE CONSTRAINT_SCHEMA=%s""", (schema,))
    delete_rule = {(f["t"], f["n"]): f["d"] for f in fks}
    checks = db.query("""SELECT tc.TABLE_NAME t, cc.CONSTRAINT_NAME n, cc.CHECK_CLAUSE cl FROM information_schema.check_constraints cc
        JOIN information_schema.table_constraints tc ON tc.CONSTRAINT_SCHEMA=cc.CONSTRAINT_SCHEMA AND tc.CONSTRAINT_NAME=cc.CONSTRAINT_NAME
        WHERE cc.CONSTRAINT_SCHEMA=%s""", (schema,))

    out = ["# Data Dictionary", "",
           "**Project:** Automated Test Tracking System  |  **Course:** CSCI 695, Advanced Database Systems  ",
           "**Source:** `database/draft_schema.sql` (MySQL 8.0). Types, lengths, keys, defaults and CHECK rules are generated from "
           "`information_schema` by `scripts/generate_data_dictionary.py`, so they always match the schema. "
           "**Prepared for issue #14. Status: for review by Syed Aziz.**", "",
           "Legend: **PK** primary key, **FK** foreign key, **UQ** unique, **Req** = NOT NULL (required). "
           "Length applies to text columns only. Delete rule: RESTRICT means the parent row cannot be deleted while child rows exist.", ""]
    out.append("## Table overview\n")
    out.append("| Table | Purpose |\n|---|---|")
    for t in ORDER:
        out.append(f"| `{t}` | {TABLE_PURPOSE[t]} |")
    out.append("")
    for t in ORDER:
        out.append(f"## `{t}`\n\n{TABLE_PURPOSE[t]}\n")
        out.append("| Column | Description | Data type | Length | Req | Default | Keys and constraints |")
        out.append("|---|---|---|---|---|---|---|")
        for c in [x for x in cols if x["t"] == t]:
            tags = []
            for k in [x for x in keys if x["t"] == t and x["c"] == c["c"]]:
                if k["ty"] == "PRIMARY KEY":
                    tags.append("PK")
                elif k["ty"] == "UNIQUE":
                    group = [x["c"] for x in keys if x["t"] == t and x["n"] == k["n"]]
                    tags.append("UQ" if len(group) == 1 else f"UQ with {', '.join(g for g in group if g != c['c'])}")
                elif k["ty"] == "FOREIGN KEY":
                    tags.append(f"FK to `{k['rt']}.{k['rc']}` ({delete_rule.get((t, k['n']), '')})")
            for ch in checks:
                if ch["t"] == t and c["c"] in ch["cl"]:
                    tags.append("CHECK " + ch["cl"].replace("_utf8mb4", "").replace("\\", ""))
            default = c["df"] if c["df"] is not None else ("" if "auto_increment" not in c["ex"] else "auto-increment")
            if "ON UPDATE" in c["ex"].upper():
                default = (default + " " if default else "") + "(set on update)"
            length = c["len"] if c["len"] else ""
            out.append(f"| `{c['c']}` | {DESC[(t, c['c'])]} | {c['ty'].upper()} | {length} | {'No' if c['nul'] == 'YES' else 'Yes'} | "
                       f"{default} | {'; '.join(tags)} |")
        out.append("")
    out.append("## Relationships\n")
    out.append("| Parent (one) | Child (many) | Through | On delete |\n|---|---|---|---|")
    for k in sorted([x for x in keys if x["ty"] == "FOREIGN KEY"], key=lambda x: (x["rt"], x["t"], x["c"])):
        out.append(f"| `{k['rt']}` | `{k['t']}` | `{k['c']}` | {delete_rule.get((k['t'], k['n']), '')} |")
    out.append("")
    OUT.write_text("\n".join(out) + "\n", encoding="utf-8", newline="\n")
    print(f"Wrote {OUT} ({len(cols)} columns in {len(ORDER)} tables)")


if __name__ == "__main__":
    main()
