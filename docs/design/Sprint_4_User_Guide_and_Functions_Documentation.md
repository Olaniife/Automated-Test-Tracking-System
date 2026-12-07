# Sprint 4 — User Guide and Functions Documentation

**Project:** Automated Test Tracking System  
**GitHub issue:** #25  
**Owner:** Luma Fisher  
**Reviewer:** Ahmed Adekoya  
**Status:** Draft for technical review

## 1. Purpose and scope

This guide explains how authorized users access and operate the Automated Test Tracking System through its browser-based interface. The application tracks test cases, executions, results and defects; it does not execute automated tests itself. It uses Flask, MySQL, HTML, CSS and Bootstrap. Instructions follow the approved Sprint 1 requirements and the Sprint 4 backend documentation, with later repository screenshots used as supporting evidence. The screenshots were captured for the team's November 28, 2026 testing documentation and may include Sprint 5 controls. Technical confirmation of the final build is pending.

## 2. Access and permissions

1. Open the application address supplied by the project team. For the local development deployment, open `http://localhost:5000` after the application and database have been started.
2. Enter your username or email and password on the Sign in screen.
3. Select **Sign in**. A valid active account opens the Dashboard (or the protected page originally requested).
4. To leave the application, select **Sign out** in the navigation bar. Do not share your credentials.

![Figure 1. Sign-in screen.](../testing/screenshots/01_login_page.png)

The following permissions summarize the implemented role checks and the Sprint 1 permissions baseline. View access does not permit editing.

| Function | Administrator | Test Manager | Tester | Developer |
|---|---|---|---|---|
| Manage users and roles | Manage | No access | No access | No access |
| Environments | Manage | View | View | View |
| Projects and team assignments | Manage | Manage | View | View |
| Test cases | Manage | View | Manage | View |
| Executions and results | Record | Monitor | Record | View |
| Create defects | Yes | No | Yes | No |
| Assign defects | Yes | Yes | No | No |
| Update defect resolution | Any defect | Monitor | No | Assigned defects only |
| Search and reports (Sprint 5) | Search, view, export | Search, view, export | Search, view | Search, view |

The Users menu is available only to Administrators. The application also checks authorization on protected routes; hiding a button is not the only access control. Developers can update resolution only for defects assigned to them. Project-level visibility restrictions beyond role permissions have not been confirmed.

## 3. Dashboard and navigation

After signing in, use the top navigation menu to open Dashboard, Projects, Test cases, Executions, Defects, Environments and, for Administrators, Users. Search and Reports appear in the later build (Sprint 5). The menu shows the signed-in user's name and role. On narrow screens, use the menu toggle.

The Dashboard displays counts of projects, test cases, executions and unresolved defects, a result-status summary, and recent executions. Select a summary card or a linked execution ID to open the related records. Developers also see their assigned defects. Quick-action buttons depend on the user's role; in the later build they include Record test run, New test case and New project where permitted.

![Figure 2. Administrator dashboard in the later build.](../testing/screenshots/03_dashboard_administrator.png)

Use the navigation menu or breadcrumb links to return to a list. Select a record's name or ID to open its details. The main workflow is Projects → Test cases → Executions and results → Defects. Environments and user accounts provide supporting records.

## 4. Application functions and instructions

### 4.1 User management (Administrator)

1. Select Users, then New user.
2. Enter First name, Last name, Username, Email, Role, Password and Confirm password. A new account requires a password of at least eight characters. Usernames must contain 3–50 characters using letters, numbers, dots, dashes or underscores.
3. Select Save. The account is created and the application displays a confirmation.
4. To update an account, select the user's name and Edit. Leave password blank to keep the existing password. Select Save.
5. To disable access without removing history, open the user record, select Deactivate and confirm. Use Reactivate to restore access. An Administrator cannot deactivate their own account or remove their own Administrator role.

The Users list displays account information and supports name, username or email search, Role and Account status filters. Duplicate usernames and emails are rejected. Screenshot: [Users list](../testing/screenshots/13_users_list.png).

### 4.2 Project management (Administrator or Test Manager)

1. Select Projects → New project.
2. Enter Project name, Start date and Status. Add Description and End date if applicable.
3. Select Save, then open the project from the Projects list to review its details and linked test cases.
4. Select Edit to update the project. To assign a team member, select Team members, choose the person, enter an optional Responsibility and select Add. Use Remove to remove an assignment when appropriate.
5. Delete is available to project managers and Administrators; a project containing test cases cannot be deleted. Change its status instead.

Use Search project name and Status to filter the list. Project names must be unique, and an end date cannot precede the start date.

![Figure 3. Projects list and filters.](../testing/screenshots/04_projects_list.png)

### 4.3 Test environment management (Administrator)

1. Select Environments → New environment.
2. Enter Environment name and Operating system. Add Browser, Software version and Configuration if applicable.
3. Keep Active selected if the environment should be available for new executions. Select Save.
4. Use Edit to change environment details or clear Active. Use Delete only for unused environments; environments referenced by executions must be retained.

All roles can view the environments list. Duplicate environment names are rejected. Screenshot: [Environments list](../testing/screenshots/12_environments_list.png).

### 4.4 Test case management (Administrator or Tester)

1. Select Test cases → New test case (or open a project and select New test case).
2. Select Project and enter Test case ID, Title, Description and steps, Expected result, Priority and Status.
3. Select Save. The test case ID must be unique within the selected project.
4. Open a test case by selecting its ID. Review its details and Execution history. Select Edit to update its information.
5. Select Delete only if removal is appropriate. A case with execution history is marked Inactive instead of being physically deleted. Inactive cases cannot be used for new executions.

Filter the list by ID/title, Project, Status and Priority. Screenshots: [Test cases list](../testing/screenshots/06_test_cases_list.png) and [Test case detail and history](../testing/screenshots/07_test_case_detail.png).

### 4.5 Test executions and results (Administrator or Tester)

1. Open Executions. In the current build, select Start execution, result later to use the original separate-entry workflow.
2. Select an active Test case and Environment, enter Execution date and time, and add optional Configuration notes. The date cannot be in the future. The signed-in user is recorded as the tester.
3. Select Save. The execution is recorded and its result can be entered separately.
4. Open the execution details and select Record result. Choose Passed, Failed, Blocked or Skipped, enter Actual result and add optional Notes. Select Save.
5. Review the execution and result details. Before a result is recorded, the execution can be edited. After recording a result, create a new execution for another run; do not overwrite the historical result.

The Executions list can be filtered by Project, Environment, Result (including Not recorded) and date range in the current build. Administrators can delete an execution only if it has no linked defects; deletion also removes its result. Use this action cautiously. The later Record test run button combines execution, result and optional failure defect in one transaction (Sprint 5).

![Figure 4. Executions list in the later build.](../testing/screenshots/08_executions_list.png)

### 4.6 Defect management and resolution

Create a defect (Administrator or Tester):

1. Open Executions and select an execution with a Failed result.
2. Select Create defect. Enter Title, Description, Severity and Priority, then select Save.
3. Review the new defect and its linked execution. The application refuses defect creation for an execution that did not fail.

Assign a defect (Administrator or Test Manager):

1. Select Defects and open the defect ID.
2. Select Assign or Reassign, choose an active Developer and select Save. Open or Reopened defects become Assigned when assigned. Closed defects must be reopened before reassignment.

Update a defect (Administrator or assigned Developer):

1. Open Defects and select Assigned to me to find your work if appropriate.
2. Open the defect and select Update status. Choose an allowed Status, enter Corrective action and Resolution notes, and select Save.
3. Developers can move their assigned defects to In Progress or Resolved. Administrators can perform closure or reopening in the original workflow. A corrective action is required before marking a defect Resolved or Closed, and a developer must be assigned before choosing Assigned or In Progress.

The Defects list supports title search, Project, Severity, Priority, Status and Assigned to filters. The details page shows the linked execution, reporter, assignee, status and corrective-action information. Administrators can delete defects; users should retain records needed for traceability. Sprint 5 adds Retest fix as a verification workflow.

![Figure 5. Defect detail in the later build.](../testing/screenshots/11_defect_detail.png)

Additional screenshots: [Defects list](../testing/screenshots/10_defects_list.png) and [Developer update form](../testing/screenshots/22_developer_update_defect_form.png).

## 5. Forms, controls and validation

| Control | How to use it |
|---|---|
| New / Add | Open a form or add a related record. |
| Edit / Save | Update permitted fields and submit the form. |
| Cancel | Return without submitting changes. |
| Filter / Clear | Apply selected list filters or reset them. |
| Record links | Open record details or related history. |
| Delete / Remove / Deactivate | Confirm the action; availability and restrictions depend on the record and role. |
| Status badges | Identify the current status or result at a glance. |

If a form is rejected, read the field error or alert, correct the input and submit again. A successful save normally displays a confirmation and returns the user to an appropriate detail or list page. A rejected save does not confirm a change.

| Message or situation | User response |
|---|---|
| Invalid username/email or password. | Check credentials and retry. |
| This account has been deactivated. Please contact an Administrator. | Contact an Administrator. |
| This field is required. | Complete the highlighted field. |
| The end date cannot be before the start date. | Correct the project dates. |
| This test case ID is already used in the selected project. | Enter a unique ID for that project. |
| The passwords do not match. | Re-enter the matching passwords. |
| A defect can only be created from an execution whose result is Failed. | Open a failed execution instead. |
| 403 Forbidden | Return to an allowed screen; request an appropriate role if needed. |
| 404 Not Found | Check the record or link and return to the list. |

![Figure 6. Project form showing a validation error.](../testing/screenshots/05_project_form_validation_errors.png)

Other examples: [Wrong password](../testing/screenshots/02_login_wrong_password.png), [Tester forbidden from Users](../testing/screenshots/20_tester_forbidden_users_page.png), [Not found page](../testing/screenshots/23_not_found_page.png).

## 6. Functions scheduled for later sprints and known limitations

The Sprint 4 backend record identifies FR-01 through FR-11 and FR-14 as implemented, with list-level filtering for FR-12. Full cross-record search and the six reports (FR-13) were scheduled for Sprint 5. The later repository includes these features and three predefined transactions: Record test run, Retest fix and Hand over defects. Detailed instructions for those operations belong in issue #31. Their appearance in the screenshots does not establish that they existed at the Sprint 4 deadline.

The team's November 28 functional test report records 141 of 141 functional tests passing, and 404 developer tests passing. These are the team's reported results, not independently executed tests for this guide. In the final build (December 6, 2026) the database triggers, four views and three stored procedures are in place; the only open database gap is that a defect can be linked to a non-failed execution when SQL is used directly (DEF-002), which the application refuses. Authentication observations include absence of sign-in lockout and security headers. Project-specific access scope remains a clarification item. Use the application forms rather than direct SQL for normal user operations.

Before finalizing the guide for issue #44, confirm the final application URL, screen labels, permissions, screenshots and outstanding limitations with Kendrick, Syed and Zulaykha. Ahmed's review is pending.

## 7. References

- [Sprint 1 requirements package](../requirements/Sprint_1_Requirements_Package.md) and [acceptance criteria](../requirements/Sprint_1_Acceptance_Criteria_Test_Scenarios_and_Sample_Data.md).
- GUI Requirements and Required Application Screens (`docs/zlum GUI Requirements and Required Application Screens.docx`).
- [Sprint 4 backend application logic and test results](../setup/Sprint_4_Backend_Application_Logic_and_Test_Results.md).
- [Sprint 4 functional test results and screenshots](../testing/Sprint_4_Functional_Test_Results.md).
- [Sprint 5 search, reports and transactions documentation](../setup/Sprint_5_Search_Reports_and_Transactions_Test_Results.md).
- [Defect log](../testing/Defect_Log.md).
- Application source: `app/templates/`, `app/forms/`, `app/routes/`, `app/utils/permissions.py`.


## 8. Predefined transactions (final build)

- **Record test run** (Tester or Administrator): select **Record test run** on the Dashboard, Executions list or a test case. Choose the test case and environment, enter the result, and optionally tick the option to create a defect for a failed run. Everything is saved together or nothing is saved.
- **Retest fix**: on a Resolved defect select **Retest**. A Passed retest closes the defect; a Failed retest reopens it. The retest is recorded as a new execution.
- **Hand over defects** (Administrator): on a Developer's user page select **Hand over to another Developer** to move their open defects to another active Developer.
