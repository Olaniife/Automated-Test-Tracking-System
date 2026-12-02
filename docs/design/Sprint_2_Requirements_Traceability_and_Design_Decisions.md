# Sprint 2 — Requirements Traceability and Design Decisions

**Project:** Automated Test Tracking System  
**GitHub issue:** #13  
**Owner:** Luma Fisher  
**Reviewer:** Ahmed Adekoya  
**Original target:** October 2, 2026  
**Review update:** December 1, 2026  
**Status:** Prepared for review; design approvals and gap disposition pending

## 1. Purpose and review basis

This record maps the approved Sprint 1 requirements and user stories to system functions, database entities and GUI requirements. The Sprint 1 package records approval of the user roles, permissions and user stories on September 20, 2026. This retrospective update uses the repository snapshot dated November 29, 2026. Later application code is supporting evidence, not proof that Sprint 2 designs were approved on time. The original approved EER model and GUI wireframes were not located. No runtime tests were independently executed for this record.

## 2. Requirements traceability matrix

Database names refer to `database/draft_schema.sql`; GUI evidence refers to `app/templates/` and associated routes. All rows are mapped; formal design approval remains pending.

| ID | User story | System function | Database entities and relationships | Planned GUI / later evidence | Review finding |
|---|---|---|---|---|---|
| FR-01 | US-01 | Authentication | users.role_id → roles.role_id; username/email and password_hash | Login; auth/login.html | Mapped |
| FR-02 | US-01 | Role-based access | users → roles; application permission checks | Protected screens; partials/_nav.html; app/utils/permissions.py | Mapped; confirm project-level scope (GAP-08) |
| FR-03 | US-01 | User management | users → roles; active flag | Users; users/list.html, detail.html, shared/form.html | Mapped |
| FR-04 | US-02 | Environment management | test_environments ← test_executions.environment_id | Environments; environments/list.html; execution form | Later menu placement identified; wireframe pending |
| FR-05 | US-03 | Project management and assignments | projects ↔ users via project_assignments; projects → statuses | Projects; projects/list.html, detail.html, members.html | Mapped; GAP-03, GAP-08 |
| FR-06 | US-05 | Test case management | test_cases → projects, priorities, statuses, users | Test Cases; test_cases/list.html, detail.html; delete route | Mapped; preserve history on removal; GAP-03 |
| FR-07 | US-06 | Execution recording | test_executions → test_cases, test_environments, users; test_results → test_executions | Executions; executions/record_run.html, detail.html | Mapped |
| FR-08 | US-06, US-11 | Execution history | One test case → many executions; execution_id unique in test_results | Test case details and execution history | Mapped |
| FR-09 | US-06 | Result classification | test_results → statuses; RESULT category | Execution results; executions/list.html, detail.html | Mapped; GAP-03 |
| FR-10 | US-07, US-08 | Defect traceability and assignment | defects → test_executions, priorities, statuses, reporting/assigned users; execution → result | Defects; defects/list.html, detail.html | Mapped; GAP-04, GAP-05 |
| FR-11 | US-08, US-09 | Defect resolution | defects.assigned_to → users; defects → statuses; corrective_action, resolution_notes, dates | Defect details and resolution form | Mapped; GAP-05 |
| FR-12 | US-10 | Search and filtering | joins across projects, test_cases, test_executions, test_results, test_environments, users, defects, statuses | Search; search/index.html | Mapped; confirm filter coverage in review |
| FR-13 | US-04, US-11 | Reporting | joins and aggregates across project, execution, result, environment and defect tables | Reports; reports/index.html, report.html; dashboard | Six reports identified; GAP-06 |
| FR-14 | Cross-cutting | Input validation | PK, FK, UNIQUE, CHECK, NOT NULL; application forms | Shared forms and validation messages | Mapped; GAP-03–05 |

All 14 functional requirements and all 11 user stories are represented. This is mapping coverage, not an acceptance-test pass rate.

## 3. Proposal function coverage

| Proposal function | Functional requirements |
|---|---|
| I. User Management | FR-03 |
| II. Project Management | FR-05 |
| III. Test-Case Management | FR-06 |
| IV. Test-Environment Management | FR-04 |
| V. Test-Execution Tracking | FR-07, FR-08 |
| VI. Test-Result Management | FR-07, FR-08, FR-09 |
| VII. Defect Management | FR-10, FR-11 |
| VIII. Search and Filtering | FR-12 |
| IX. Reporting | FR-13 |
| X. Data Validation | FR-14 |
| XI. Authentication and Role-Based Access Control | FR-01, FR-02 |

All 11 proposal functions are mapped. Reporting scope includes failed tests, unresolved defects, repeated failures, execution history, results by environment and overall project-testing status. Search scope includes project, test case, execution status, environment, assigned user, defect severity and date.

## 4. Role and permission review

| Function | Administrator | Test Manager | Tester | Developer |
|---|---|---|---|---|
| Manage users and roles | Full | None | None | None |
| Manage environments | Full | View | View | View |
| Create projects and assignments | Full | Full | None | None |
| Maintain test cases | Full | View | Full | View |
| Record executions and results | Full | Monitor | Full | View |
| Create defects | Full | View | Full | None |
| Assign defects | Full | Full | None | None |
| Update defect resolution | Full | Monitor | None | Full |
| Search and filter | Full | Full | Full | Full |
| Generate reports | Full | Full | View | View |

Baseline: Sprint 1 Requirements Specification, section 3. The later `app/utils/permissions.py` defines corresponding permissions; the navigation template exposes role-dependent menu items. Test-case removal uses the manage_test_cases permission and preserves history for executed cases. Report viewing is permitted for all four roles; CSV export uses generate_reports permission. Whether viewing a dynamically generated report satisfies the baseline distinction between view and generate should be confirmed. Full route-level permission testing and formal EER/wireframe review remain separate activities.

## 5. Design decision record

| ID | Decision | Rationale / evidence |
|---|---|---|
| DD-01 | Track test records, not execute automated tests | Approved scope; avoids adding a test engine. |
| DD-02 | MySQL relational database | Supports keys, constraints, joins and advanced operations; proposal. |
| DD-03 | Normalize through 3NF | Reduces redundancy; data dictionary and normalization review reports all 11 tables meet 3NF. |
| DD-04 | Flask and Flask-SQLAlchemy | Separates routes, validation, persistence and presentation; architecture plan. |
| DD-05 | HTML, CSS, Bootstrap | Consistent browser GUI; proposal and GUI requirements. |
| DD-06 | Role-based authorization | Enforces separation of responsibilities; permissions matrix and application permission module. |
| DD-07 | Separate cases, executions and results | Preserves repeated test history; draft schema. |
| DD-08 | Link defects to executions | Connects defects to failures; failed-only enforcement requires disposition (GAP-04). |
| DD-09 | Status and priority lookup tables | Standardizes classifications; status category enforcement remains open. |
| DD-10 | Project assignments junction table | Supports many-to-many user/project relationships and responsibility tracking. |
| DD-11 | Unique execution_id in test_results | Prevents multiple results for one execution; repeated runs use distinct executions. |
| DD-12 | Restrictive foreign-key deletion | Preserves related history and integrity; draft schema. |

## 6. Gap and correction register

All items below are open for coordination or confirmation unless evidence of closure is supplied. Existing defect IDs should be reused rather than duplicated.

| ID | Finding | Suggested coordination | Required disposition |
|---|---|---|---|
| GAP-01 | Approved EER model not located; schema explicitly labeled draft | Syed, Abhishek, Ahmed | Link approved EER and schema; compare entities, cardinalities and keys; record sign-off |
| GAP-02 | Original GUI wireframes not located | Zulaykha | Link wireframes; verify screen coverage, navigation and role controls; confirm environment menu and test-case removal |
| GAP-03 | Wrong status category accepted in direct SQL (DEF-001) | Syed, Abhishek, database implementation owner | Approve/apply proposed fix or document alternative; retest |
| GAP-04 | Non-failed execution can be linked to defect via direct SQL (DEF-002); application rejects it | Syed, Kendrick | Agree enforcement layer and transaction-compatible approach; document decision and test |
| GAP-05 | Defect dates/status can contradict each other (DEF-003) | Syed, Abhishek, database implementation owner | Approve/apply proposed fix or document alternative; retest |
| GAP-06 | SQL views and stored procedures absent (DEF-004) | Database implementation owner, Syed, Kendrick | Implement promised objects or obtain explicit scope disposition; verify |
| GAP-07 | Draft/pending approval labels remain (DEF-005) | Ahmed, Syed | Record actual approvals and update design package |
| GAP-08 | Project membership restrictions not defined beyond role-based permissions (OBS-3) | Ahmed, Syed, Kendrick | Confirm intended access scope; do not silently add requirements |
| GAP-09 | Report viewing vs generation distinction needs clarification | Kendrick, Zulaykha, Ahmed | Confirm expected behavior for Tester/Developer; document approved interpretation |

No duplicate functional requirement IDs or user story IDs were identified in the baseline. FR-07/08/09 overlap by design: recording, preserving history and classifying outcomes are distinct behaviors. No baseline requirement was removed. Open coordination items are not evidence that notifications have already been sent.

## 7. Review and update procedure

1. Request the approved EER model/schema and GUI wireframes from their owners.
2. Share the gap register with Syed, Kendrick, Zulaykha and Abhishek; ask Ahmed to coordinate approvals.
3. Record responses and decisions in issue #13 or the existing related issues.
4. Update the traceability matrix against the approved design artifacts and record any changes.
5. Submit the record to Ahmed for review; move issue #13 to Review. Close only after acceptance and documented gap disposition.

## 8. Evidence references

- `docs/Project_Proposal.pdf`, proposed functions and technology plan, pp. 9–14.
- `docs/requirements/Automated Test Tracking System.docx`, sections 2–6; `Sprint 1_User requirements.xlsx`; `Diagram_1.pptx`; `Diagram_2.pptx`.
- `docs/requirements/Sprint_1_Requirements_Package.md` (approval record).
- `docs/zlum GUI Requirements and Required Application Screens.docx`, sections 2–5.
- `docs/design/Sprint_2_Design_Package.md`; `Sprint_2_Flask_Architecture_and_Connection_Plan.md`; `Sprint_2_Data_Dictionary_and_Normalization_Review.md`; `Data_Dictionary.md`.
- `database/draft_schema.sql`; `database/proposed_integrity_fixes.sql` (proposed, not confirmed applied).
- `app/utils/permissions.py`; `app/routes/`; `app/templates/`.
- `docs/testing/Defect_Log.md` (November 28, 2026); `docs/testing/screenshots/` (later GUI evidence).

## 9. Approval record

| Review item | Status |
|---|---|
| Requirements mapping | Prepared |
| Proposal function coverage | 11/11 mapped |
| Formal EER/schema review | Pending approved artifacts |
| Original GUI wireframe review | Pending artifacts |
| Gap communication and disposition | Pending confirmation |
| Ahmed Adekoya approval | Pending |
