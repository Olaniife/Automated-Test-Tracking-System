# Automated Test Tracking System: Final Report

**Course:** CSCI 695 Advanced Database Systems  |  **Submission date:** December 6, 2026

## 1. Overview
The system lets a software team store projects, test cases and test environments, record each test execution and its result, log defects found by failed runs, and follow every defect from report to closure. It has four roles (Administrator, Test Manager, Tester, Developer), search, six reports with CSV export, and three predefined transactions.

## 2. Requirements
Requirements, acceptance criteria and sample data are in `docs/requirements/` (Sprint 1). Requirement coverage on the final build is in [Final Acceptance Test Report](../testing/Final_Acceptance_Test_Report.md), section 2.

## 3. Database design
MySQL 8.0 database `automated_test_tracking`: 12 tables in Third Normal Form, with foreign keys, UNIQUE and CHECK constraints, triggers that keep status categories and defect dates valid, 3 stored procedures and 4 views. See [Data Dictionary](../design/Data_Dictionary.md), [EER model and relational schema](../design/Sprint_2_EER_Model_and_Relational_Schema.md) and [database design documentation](../design/Sprint_3_Database_Design_Documentation.md). Schema: `database/draft_schema.sql` and `database/proposed_integrity_fixes.sql`.

## 4. Application and GUI
Flask 3 with SQLAlchemy, Flask-WTF forms and Bootstrap templates. Architecture: [Flask architecture plan](../design/Sprint_2_Flask_Architecture_and_Connection_Plan.md). Wireframes and navigation flow: `docs/test_tracker_wireframes.pdf`, `docs/Sprint_2_GUI_Navigation_Flow.png`. Screenshots of the final build: `docs/testing/screenshots/`. Operating instructions: [User Guide](../design/Sprint_4_User_Guide_and_Functions_Documentation.md).

## 5. Advanced operations
Searches and filters, six reports (failed tests, unresolved defects, repeated failures, execution history, results by environment, project status), the transactions Record test run, Retest fix and Hand over defects, and the views and stored procedures. Details: [Sprint 5 operations](../design/Sprint_5_Operations_Reports_and_Test_Results.md).

## 6. Testing
| Suite | Result on the final build |
|---|---|
| Functional (141) | 141 passed |
| System (60) | 60 passed |
| Developers' pytest (404) | 404 passed |
| Database (93) | 92 passed, 1 failed (DEF-002, an application-enforced rule) |

Reports: [Final acceptance](../testing/Final_Acceptance_Test_Report.md), [Sprint 4](../testing/Sprint_4_Functional_Test_Results.md), [Sprint 5](../testing/Sprint_5_System_Test_Report.md), [defect log](../testing/Defect_Log.md).

## 7. Deployment
`docker compose up -d --build db app`, then load `database/sample_data.sql`. Steps in [Technical Demo Steps](Technical_Demo_Steps.md) and the README.

## 8. Known limitations
DEF-002 (the database accepts a defect on a non-failed execution; the application refuses it), no sign-in lockout, no security headers, project-level access scope is not restricted, and no manual cross-browser testing.

## 9. Team
Olaniife (Ahmed Adekoya), Syed Aziz, Kendrick Kwiwongbaye, Zulaykha Malik, Luma Fisher, Abhishek Adile. Responsibilities: `docs/Project_Responsibilities.xlsx`.
