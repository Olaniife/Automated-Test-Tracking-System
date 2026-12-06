## Sprint 4 Implementation Progress

GitHub Sprint Board snapshot taken December 6, 2026.

| Issue | Assignment | Board status |
|---|---|---|
| #21 | Develop authentication, routes, validation, and CRUD application logic | Review |
| #22 | Develop forms, tables, dashboards, and navigation screens | Ready / To Do |
| #23 | Support database functions and automation workflow implementation | Completed |
| #24 | Track completed application features and compile functional evidence | In Progress |
| #25 | Write user instructions and document implemented system functions | Review |
| #26 | Test completed functions and maintain a defect log | Ready / To Do |

The table records what the board showed on December 6. The running app already shows a dashboard, tables, and navigation, so the evidence for #22 should be checked against the card’s status. The repository’s Sprint 4 Functional Test Results and Defect Log are the starting points for checking #26.

## Feature Evidence and Requirements

| Requirement | User story | Feature | Evidence |
|---|---|---|---|
| FR-01 | US-01 | User sign-in | Signed in to the local app as an Administrator and reached the dashboard. |
| FR-02 | US-01 | Role-based access | FT-019–FT-042 checked page access across all four roles, including blocking Testers from the Users page. |
| FR-03 | US-01 | User management | FT-116–FT-131 covered creating, editing, deactivating, and reactivating users, plus duplicate username and email checks. |
| FR-04 | US-02 | Test environment management | FT-079–FT-085 covered environment management and verified that other roles could view the environment list. |
| FR-05 | US-03 | Project management and assignments | FT-052–FT-067 covered project management. See the full QA results for the individual checks. |
| FR-06 | US-05 | Test case management | FT-068–FT-078 covered test case management, including changes to test case records. |
| FR-07, FR-08, FR-09 | US-06, US-11 | Test runs, history, and results | FT-086–FT-099 covered recording runs and results, preserving recorded results, and protecting runs linked to defects from deletion. FT-140 checked that a run without a result could still be opened. |
| FR-10, FR-11 | US-07, US-08, US-09 | Defect reporting, assignment, and resolution | FT-100–FT-115 covered creating a defect from a failed run, assigning it to a developer, recording corrective action, and closing it. |
| FR-14 | Cross-cutting | Input validation | FT-092 checked that actual result text is required. FT-102–FT-103 checked invalid severity and missing defect fields. FT-118–FT-122 covered user form validation. |

[Source: Sprint 4 Functional Test Results](../testing/Sprint_4_Functional_Test_Results.md)

## Open Items

- #21 and #25 were in Review at the December 6 board snapshot.
- #22 was in Ready / To Do. The running app shows a dashboard, tables, and navigation. Confirm which deliverables the card owner has submitted for review.
- #26 was in Ready / To Do, but the Sprint 4 QA report records 141 passing functional tests and lists Kendrick’s approval as pending. Confirm the current review status before updating the card.

## Supporting Evidence

- [Application source code](../../app/) — Flask routes, application logic, and page templates.
- [Sprint 4 functional test results and screenshots](../testing/Sprint_4_Functional_Test_Results.md) — Section 5 shows the sign-in screen, dashboard, forms, and other application screens. Section 8 lists the individual test results.
- [Functional test results CSV](../testing/Functional_Test_Results.csv) — Detailed QA results.
- [Defect log](../testing/Defect_Log.md) — Issues recorded during testing.
- [Sprint 4 user guide and functions documentation](../design/Sprint_4_User_Guide_and_Functions_Documentation.md) — User instructions and documented application features.
