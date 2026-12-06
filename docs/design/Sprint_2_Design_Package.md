# Sprint 2 Design Package

## Project Information

**Project:** Automated Test Tracking System  
**Course:** CSCI 695 – Advanced Database Systems  
**Sprint:** Sprint 2 – System and Database Design  
**Sprint Period:** September 14–October 4, 2026  
**Design Package Coordinator:** Ahmed Adekoya  

## Purpose

This design package contains the database, application, graphical user interface, normalization, and requirements materials developed during Sprint 2. It provides a central location for tracking, reviewing, and approving the system-design deliverables before database and application implementation begins.

## Sprint 2 Deliverables

| Deliverable | Owner | Reviewer | Status | File or Link |
|---|---|---|---|---|
| Updated backlog and compiled design package | Ahmed Adekoya | Luma Fisher | In Progress | This document |
| EER model, database schema, keys, relationships, and business rules | Syed Aziz | Abhishek Adile | Merged (PR #35), reviewer approval pending | [EER Model and Relational Schema](Sprint_2_EER_Model_and_Relational_Schema.md) |
| Flask application architecture and database-connection plan | Kendrick Kwiwongbaye | Syed Aziz | Reviewed and approved by Ahmed Adekoya.| [Flask Architecture and Connection Plan](Sprint_2_Flask_Architecture_and_Connection_Plan.md) |
| GUI wireframes and navigation flow | Zulaykha Malik | Luma Fisher | Pending Submission | Link will be added |
| Requirements traceability record and design decisions | Luma Fisher | Ahmed Adekoya | Reviewed and approved | [Requirements Traceability and Design Decisions](Sprint_2_Requirements_Traceability_and_Design_Decisions.md) |
| Data dictionary and Third Normal Form review | Abhishek Adile | Syed Aziz | Reviewed and approved by Syed Aziz (PR #33) | [Data Dictionary and Normalization Review](Sprint_2_Data_Dictionary_and_Normalization_Review.md), [Data Dictionary](Data_Dictionary.md) |

## Proposed Technology Stack

| Component | Technology | Purpose |
|---|---|---|
| Relational database | MySQL | Stores projects, users, test cases, test executions, results, and defects |
| Backend framework | Flask | Provides application routes, validation, business logic, and database operations |
| Object-relational mapping | Flask-SQLAlchemy | Connects Flask application models and operations to the MySQL database |
| Frontend | HTML, CSS, and Bootstrap | Provides the functional graphical user interface |
| Version control and task tracking | GitHub | Stores project files and tracks sprint assignments, reviews, and progress |

## Design Decisions

The following decisions guide the Sprint 2 design:

1. The system will track automated test cases and results but will not execute automated tests.
2. MySQL will serve as the relational database management system.
3. Flask and Flask-SQLAlchemy will support application and database connectivity.
4. The database design will be normalized through Third Normal Form.
5. The GUI will support the creation, retrieval, updating, and reporting of project information.
6. Each sprint deliverable must be reviewed before it is marked Completed.

## Current Dependencies and Outstanding Items

- The database schema depends on the approved EER model and business rules.
- The data dictionary and normalization review depend on the proposed database entities and attributes.
- The Flask architecture depends on the approved database structure and application requirements.
- The GUI wireframes must correspond with the approved user roles, system functions, and database operations.
- File links will be added as members submit their deliverables.
- Reviewer approval must be documented on the corresponding GitHub issue.

## Approval Record

| Deliverable | Reviewer Decision | Review Date | Comments |
|---|---|---|---|
| Updated backlog and design package | Pending | — | — |
| EER model and schema design | Submitted for review | — | GitHub issue #9 |
| Flask architecture | Pending | — | — |
| GUI wireframes | Pending | — | — |
| Requirements traceability record | Pending | — | — |
| Data dictionary and normalization review | Pending | — | — |

## Completion Standard

The Sprint 2 design package will be considered complete when:

- All required deliverables have been uploaded or linked.
- Each deliverable has been reviewed by the assigned reviewer.
- Required corrections have been completed.
- The GitHub backlog reflects the correct task statuses.
- Outstanding design conflicts or dependencies have been resolved or documented.
