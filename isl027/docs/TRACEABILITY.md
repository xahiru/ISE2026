# Requirements Traceability Matrix

**Project:** LabReserve Academic - University Laboratory Equipment Reservation and Maintenance Management System

**Project Type:** Software Engineering Final Project

## 1. Purpose

The Requirements Traceability Matrix connects the system requirements with use cases, user stories, implementation modules and test cases.

Its purpose is to ensure that the application addresses the defined requirements and that important system functions can be traced throughout the project documentation.

The matrix also helps identify inconsistencies when requirements, implementation or system models are changed.

## 2. Reference Documents

| Document | Purpose |
| --- | --- |
| [Requirements Engineering](REQUIREMENTS.md) | Functional requirements, non-functional requirements and business rules |
| [Use Cases and User Stories](USE_CASES.md) | System interactions and acceptance criteria |
| [Software Testing](TEST_CASES.md) | Test procedures, expected results and verification evidence |
| [Project Management](PROJECT_MANAGEMENT.md) | Project scope, planning and quality management |
| [Project README](../README.md) | Application overview and installation instructions |

Requirement, use case, user story and test case identifiers are consistent with their respective documents.

Test execution results are maintained in TEST_CASES.md to avoid duplicating verification records.

## 3. Functional Requirements Traceability

The following matrix connects each functional requirement with its corresponding system interaction, implementation and verification scenarios.

Implementation paths are relative to the application directory.

| Requirement | Functionality | Use Case / User Story | Implementation | Test Cases |
| --- | --- | --- | --- | --- |
| FR-01 | Login and logout | UC-01, US-01 | auth.py, dashboard.py, users.py, templates/auth.html | TC-01, TC-03, TC-10, TC-11 |
| FR-02 | Role-based access control | UC-01 to UC-06, US-09, US-13 | __init__.py, users.py, auth.py, protected routes | TC-02, TC-05, TC-06, TC-15, TC-30, TC-37, TC-38, TC-50, TC-64 |
| FR-03 | Reservation conflict and maintenance restrictions | UC-02, UC-03, UC-05, US-03, US-14 | booking.py, reservations.py, review.py | TC-28, TC-31, TC-35, TC-65 |
| FR-04 | User registration and account activation | UC-01, UC-06, US-01, US-05 | auth.py, users.py, admin.py | TC-08, TC-17 |
| FR-05 | Profile identity binding | UC-01, US-16 | auth.py, users.py, templates/profile.html | TC-07, TC-10 |
| FR-06 | Local password recovery | UC-01, US-16 | auth.py, users.py, templates/auth.html | TC-09 |
| FR-07 | Administrator role and account management | UC-06, US-13 | admin.py, users.py, templates/users.html | TC-12, TC-13, TC-14, TC-15, TC-16, TC-17, TC-18, TC-19, TC-20 |
| FR-08 | Administrator password reset | UC-06, US-16 | admin.py, auth.py, users.py | TC-21 |
| FR-09 | Equipment catalogue and filtering | UC-02, US-02 | equipment.py, inventory.py, templates/catalog.html | TC-22, TC-23, TC-24, TC-25 |
| FR-10 | Equipment creation and updates | US-11 | equipment.py, inventory.py, templates/edit.html | TC-26 |
| FR-11 | Reservation creation | UC-02, US-03, US-05, US-12 | reservations.py, booking.py | TC-27, TC-29, TC-32, TC-35, TC-65 |
| FR-12 | Reservation approval and rejection | UC-03, US-09, US-12, US-14 | review.py, booking.py, users.py | TC-30, TC-31, TC-32, TC-33 |
| FR-13 | Reservation cancellation | UC-02, US-04 | reservations.py, booking.py | TC-34 |
| FR-14 | Reservation details and reviewer information | UC-02, UC-03, UC-04, US-04, US-05, US-06 | booking.py, dashboard.py, templates/home.html | TC-36, TC-37, TC-46 |
| FR-15 | Equipment checkout | UC-04, US-10 | booking.py, circulation.py, dashboard.py, templates/home.html | TC-38, TC-39, TC-40, TC-41, TC-42, TC-43, TC-44 |
| FR-16 | Equipment return | UC-04, US-10 | circulation.py, booking.py | TC-45 |
| FR-17 | Equipment issue reporting | UC-05, US-08 | maintenance.py, inventory.py, users.py | TC-47 |
| FR-18 | Maintenance resolution | UC-05, US-11 | maintenance.py, inventory.py, templates/issues.html | TC-48, TC-49, TC-50 |
| FR-19 | User notifications and read operations | UC-02, UC-03, UC-04, UC-05, US-07, US-08 | users.py, reservations.py, review.py, circulation.py, maintenance.py, dashboard.py | TC-51, TC-52, TC-53, TC-54 |
| FR-20 | Completed reservation history | UC-04, US-15 | dashboard.py, booking.py, templates/home.html | TC-46, TC-55, TC-56, TC-57 |
| FR-21 | Role-specific dashboards | US-15 | dashboard.py, templates/home.html, templates/base.html | TC-04 |
| FR-22 | Theme selection and persistence | US-16 | templates/base.html, static/style.css | TC-58, TC-59 |

All 22 functional requirements have corresponding implementation references and verification scenarios.

The existence of a test case does not automatically indicate that every part of the requirement has passed verification. Detailed execution results are recorded in TEST_CASES.md.

## 4. Non-Functional Requirements Traceability

| Requirement | Quality Attribute | Implementation or Control | Verification Reference |
| --- | --- | --- | --- |
| NFR-01 | Security | Password hashing in users.py and password validation in auth.py | TC-21, TC-63 |
| NFR-02 | Access control | Role validation in __init__.py and active account checks in users.py and admin.py | TC-05, TC-15, TC-16, TC-64 |
| NFR-03 | Request integrity | CSRF protection configured in __init__.py and tokens included in forms | TC-60 |
| NFR-04 | Data integrity | Equipment and reservation locking in booking.py, transaction handling in database-changing routes, and database isolation configuration in config.py | TC-28, TC-39, TC-65 |
| NFR-05 | Reliability | Transaction rollback in dashboard.py and shared HTTP error handling in __init__.py | TC-61, TC-62, TC-66 |
| NFR-06 | Performance | Filtered database queries and local response-time evaluation | TC-67 |
| NFR-07 | Usability | Role-specific pages, validation messages, reservation details and checkout feedback | TC-36, TC-39, TC-43, TC-61, TC-68 |
| NFR-08 | Maintainability | Modular Flask application, shared helpers and source compilation | TC-69 |
| NFR-09 | Compatibility | Python environment, Flask dependencies, MySQL configuration and browser interface | TC-70 |
| NFR-10 | Configuration protection | Environment-based configuration, .env.example and Git ignore rules | TC-71 |
| NFR-11 | Recoverability | Persistent MySQL storage and committed database transactions | TC-72 |

All 11 non-functional requirements are associated with implementation controls or verification procedures.

Quality targets and testing limitations are defined in REQUIREMENTS.md and TEST_CASES.md.

## 5. Business Rules Traceability

| Business Rule | Rule Summary | Related Requirements | Implementation | Verification Reference |
| --- | --- | --- | --- | --- |
| BR-01 | Each account requires a registered identity. | FR-01, FR-04 | auth.py, users.py | TC-08, TC-10 |
| BR-02 | Student activation is automatic; Teacher and Lab Staff activation requires administrator approval. | FR-04, FR-07 | auth.py, admin.py | TC-08, TC-17 |
| BR-03 | Only Student, Teacher and Lab Staff may submit borrower reservations. | FR-02, FR-11 | reservations.py | TC-27, TC-32 |
| BR-04 | Reservation intervals must be valid and start in the future. | FR-11 | reservations.py | TC-27, TC-29 |
| BR-05 | Conflicting intervals are rejected for the same equipment. | FR-03 | booking.py | TC-28, TC-35, TC-65 |
| BR-06 | Maintenance restricts reservation, approval and checkout operations. | FR-03, FR-15, FR-17 | booking.py, review.py, circulation.py | TC-35, TC-41, TC-47 |
| BR-07 | Lab Staff review eligible borrower requests; staff requests require Admin review. | FR-02, FR-12 | review.py | TC-31, TC-32, TC-33 |
| BR-08 | Reviewers cannot review their own reservations. | FR-12 | review.py | TC-32 |
| BR-09 | Only Pending reservations can be reviewed, and approval requires a future start time. | FR-12 | review.py | TC-31, TC-33 |
| BR-10 | Borrowers may cancel only their own Pending or Approved reservations. | FR-13 | reservations.py | TC-34 |
| BR-11 | Checkout requires an approved reservation, an active interval and available equipment. | FR-15 | booking.py, circulation.py | TC-39, TC-40, TC-41, TC-42, TC-43, TC-44 |
| BR-12 | Only authorized managers can record circulation, and return requires Out status. | FR-02, FR-15, FR-16 | circulation.py | TC-38, TC-44, TC-45 |
| BR-13 | Equipment remains under maintenance while open reports exist. | FR-18 | maintenance.py | TC-48, TC-49 |
| BR-14 | Completed reservation history follows the 30-day visibility rule. | FR-20 | dashboard.py | TC-55, TC-56, TC-57 |
| BR-15 | Notifications are restricted to their intended recipients. | FR-19 | dashboard.py, users.py | TC-52, TC-53, TC-54 |
| BR-16 | Administrators cannot remove their own active access, and promotion to Admin requires activation. | FR-07 | admin.py | TC-12, TC-13, TC-18 |

The business rules define the restrictions required to maintain consistent and authorized system operations.

Each rule is linked to the relevant functional requirements and implementation modules. Verification references identify the scenarios used to examine the rule.

## 6. System Model Traceability

The UML models describe the system from different perspectives. They support the requirements and provide a structured representation of the main application workflows.

| Model | Related Use Cases | Requirements | Main Purpose |
| --- | --- | --- | --- |
| Use Case Diagram | UC-01 to UC-06 | FR-01 to FR-22 | Represents actors, system functions and interaction boundaries. |
| Equipment Reservation Activity Diagram | UC-02 | FR-03, FR-09, FR-11, FR-19 | Describes the equipment selection, validation and reservation process. |
| Approval and Rejection Activity Diagram | UC-03 | FR-02, FR-03, FR-12, FR-19 | Describes reviewer authorization and reservation decisions. |
| Reservation Sequence Diagram | UC-02 | FR-03, FR-11, FR-19 | Describes interactions between the borrower, interface, application and database. |
| Approval and Notification Sequence Diagram | UC-03 | FR-12, FR-14, FR-19 | Describes reservation decisions, database updates and notification creation. |
| Class Diagram | UC-01 to UC-06 | Data-related functional requirements | Represents the main application entities and their relationships. |
| Entity-Relationship Diagram | UC-01 to UC-06 | Data-related functional requirements | Represents database tables, primary keys and foreign-key relationships. |

The six UML models are maintained in the uml directory. The database EER model was reverse engineered from the actual MySQL schema: [Workbench model](uml/LabReserve_ER_Diagram.mwb) and [SVG export](uml/exports/LabReserve_ER_Diagram.svg).

The activity and sequence diagrams focus on selected workflows. They are not intended to represent every supporting application feature.

The detailed use cases and source code provide additional information about checkout, return, maintenance, account administration and supporting functions.

## 7. Database Traceability

| Database Table | Related Requirements | Model Source | Data Responsibility |
| --- | --- | --- | --- |
| users | FR-01, FR-04, FR-05, FR-06, FR-07, FR-08 | users.py | User identities, password hashes, roles and activation status |
| laboratories | FR-09, FR-10, FR-14 | inventory.py | Laboratory names and locations |
| equipment | FR-03, FR-09, FR-10, FR-15, FR-17, FR-18 | inventory.py | Equipment details, operational condition and laboratory association |
| reservations | FR-03, FR-11, FR-12, FR-13, FR-14, FR-15, FR-16, FR-20 | booking.py | Borrowers, reviewers, schedules, reservation states and circulation timestamps |
| maintenance | FR-17, FR-18 | inventory.py | Equipment issue reports, reporters and resolution records |
| notifications | FR-19 | users.py | Notification recipients, messages, timestamps and read status |

The relational database supports the persistence of the main application records.

The database design uses existing relationships between users, equipment, laboratories, reservations, maintenance reports and notifications.

Current equipment availability is derived from operational maintenance status and outstanding checkout records. Future reservations are checked separately through reservation interval validation.

## 8. Test Case Coverage

| Verification Area | Test Case References |
| --- | --- |
| Authentication and account settings | TC-01 to TC-11 |
| Administrator management | TC-12 to TC-21 |
| Equipment management | TC-22 to TC-26 |
| Reservation management | TC-27 to TC-35 |
| Reservation details and circulation | TC-36 to TC-46 |
| Maintenance management | TC-47 to TC-50 |
| Notifications and history | TC-51 to TC-57 |
| Interface and error handling | TC-58 to TC-62 |
| Non-functional verification | TC-63 to TC-72 |

The test catalogue contains 72 documented test cases.

Each functional and non-functional requirement is associated with at least one verification scenario. The execution status and actual results are maintained in [TEST_CASES.md](TEST_CASES.md). The 12 December 2026 verification records 72/72 PASS; 0 PARTIAL; 0 NOT TESTED. This includes an isolated MySQL overlapping-reservation test, local server-side response-time checks and a database restart comparison.

Requirements coverage refers to the existence of documented relationships and verification scenarios. It does not imply complete execution coverage or the absence of software defects.

## 9. Traceability Summary

| Traceability Item | Count |
| --- | ---: |
| Functional requirements | 22 |
| Non-functional requirements | 11 |
| Business rules | 16 |
| Detailed use cases | 6 |
| User stories | 16 |
| Documented test cases | 72 |
| Main UML models | 6 |
| Relational database tables | 6 |

The matrix provides a common reference for reviewing requirements, design, implementation and testing.

When a requirement or system function changes, its related use cases, models, source modules and verification records should be reviewed together.

This approach keeps the project documentation consistent with the implemented application and supports the final technical review.
