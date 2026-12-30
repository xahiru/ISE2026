# Requirements Engineering

**Project:** LabReserve Academic - University Laboratory Equipment Reservation and Maintenance Management System

**Project Type:** Software Engineering Final Project

## 1. System Background

University laboratories provide equipment for teaching, practical sessions, experiments and research activities. Students and teachers often need to reserve the same equipment at different times, while laboratory staff are responsible for managing availability, equipment condition and borrowing records.

When these activities are managed through paper records, spreadsheets or informal communication, it can become difficult to coordinate reservations and maintain accurate information. LabReserve Academic brings these activities together in a centralized web-based system with clearly defined user responsibilities.

## 2. Problem Statement

The project addresses the following problems that can arise in laboratory equipment management:

- Conflicting reservations for the same equipment.
- Limited visibility of equipment availability and maintenance status.
- Inefficient communication between borrowers and laboratory staff.
- Inconsistent approval, checkout and return records.
- Difficulty tracking equipment issues and their resolution.
- Lack of clearly defined access permissions.
- Difficulty reviewing previous reservations and decisions.

A centralized system can reduce these problems by maintaining consistent records and enforcing reservation and access rules.

## 3. Project Objectives

The objectives of LabReserve Academic are to:

1. Provide a structured equipment reservation process.
2. Prevent overlapping reservations for the same equipment.
3. Establish clear responsibilities for different user roles.
4. Maintain accurate approval, checkout and return records.
5. Restrict equipment usage when maintenance is required.
6. Improve communication through in-system notifications.
7. Provide an accessible and consistent web interface.
8. Develop a maintainable prototype suitable for academic demonstration.

## 4. Project Scope

### 4.1 In Scope

The project includes:

- User registration, authentication and account management.
- Role-based access for Students, Teachers, Lab Staff and Administrators.
- Equipment catalogue, search and filtering.
- Equipment registration and information updates.
- Reservation creation, approval, rejection and cancellation.
- Reservation details and checkout eligibility information.
- Equipment checkout and return.
- Maintenance reporting and resolution.
- User-specific notifications and reservation history.
- Persistent browser theme preferences.
- Relational database management.

### 4.2 Out of Scope

The following features are outside the current project scope:

- Integration with official university identity systems.
- Email verification, OTP and external recovery services.
- Mobile applications.
- Online payment and financial transactions.
- RFID, QR code and physical equipment tracking.
- Automated maintenance prediction.
- Automated overdue penalties or reservation expiry processing.
- Cloud deployment and production-scale infrastructure.

These boundaries keep the project focused on its essential academic requirements.

## 5. Stakeholder Analysis

Stakeholders are individuals or groups who use, manage or are affected by the system.

| Stakeholder | Responsibilities and Interests | Main Needs | System Access |
| --- | --- | --- | --- |
| Student | Borrow laboratory equipment for practical work. | Equipment availability, simple reservations and clear booking decisions. | Student account |
| Teacher | Reserve equipment for teaching and research activities. | Reliable scheduling and access to personal reservation records. | Teacher account |
| Lab Staff | Coordinate equipment usage, circulation and maintenance. | Reservation management, equipment status and maintenance records. | Lab Staff account |
| Administrator | Supervise system operations and user access. | Account control, reservation oversight and administrative management. | Admin account |
| University Laboratory Management | Oversee laboratory resource utilization and operating procedures. | Consistent records and responsible equipment management. | Indirect stakeholder |

The four account-based stakeholders are direct system actors. University laboratory management is an indirect stakeholder and does not require a separate account type in this prototype.

## 6. Requirements Elicitation

Requirements were identified and refined using the following approaches.

### 6.1 Assignment Document Analysis

The course project guidelines provided the initial requirements for system functionality, stakeholder identification, software modelling, documentation and implementation.

### 6.2 Scenario-Based Analysis

Typical laboratory scenarios were examined, including equipment reservation, approval, collection, return and maintenance reporting. These scenarios helped identify the actions required from each user role.

### 6.3 Stakeholder and Role Analysis

The responsibilities of Students, Teachers, Lab Staff and Administrators were considered separately. This helped establish appropriate permissions and identify operations that require administrative supervision.

### 6.4 Business Rule Analysis

Reservation conflicts, account activation, approval authority, equipment condition and valid status transitions were analysed to identify restrictions and exception cases.

### 6.5 Prototype Review

The requirements were refined by reviewing the working prototype and examining its behaviour during development and testing. This process helped identify improvements such as reservation details, checkout eligibility messages and administrator access protection.

No formal stakeholder interviews or questionnaire surveys are claimed. The requirements are based on the academic brief, representative laboratory scenarios and prototype review.

## 7. Requirements Analysis

The identified requirements were organized into authentication, equipment management, reservation management, circulation, maintenance, notifications and administrative functions.

The main relationships between these functions are:

| Function | Dependency |
| --- | --- |
| Authentication | Registered identity and an active account |
| Reservation | Authenticated borrower, equipment and a valid time interval |
| Approval | Pending reservation and an authorized reviewer |
| Checkout | Approved reservation, active time interval and working equipment |
| Return | Reservation currently checked out |
| Maintenance resolution | Existing open maintenance report |
| Notifications | Relevant system event and associated recipient |
| History | Completed reservation and permitted user access |

### 7.1 Business Rules

| ID | Business Rule |
| --- | --- |
| BR-01 | Every account must have at least one registered identity: an email address or university ID. |
| BR-02 | Student accounts are activated automatically. Teacher and Lab Staff accounts require administrator approval. |
| BR-03 | Students, Teachers and Lab Staff may create reservations. Administrators do not create borrower reservations. |
| BR-04 | A reservation must start in the future and end after its start time. |
| BR-05 | Pending, Approved and Out reservations must not have overlapping intervals for the same equipment. Adjacent intervals are permitted. |
| BR-06 | Equipment under maintenance cannot be reserved, approved or checked out. |
| BR-07 | Lab Staff may review eligible Student and Teacher requests. Staff reservation requests require Admin review. |
| BR-08 | A reviewer cannot approve or reject their own reservation. |
| BR-09 | Only Pending reservations may be approved or rejected. Approval requires the reservation start time to remain in the future. |
| BR-10 | Borrowers may cancel only their own Pending or Approved reservations. |
| BR-11 | Checkout is permitted only for Approved reservations during their scheduled interval, provided the equipment is not under maintenance or already checked out. |
| BR-12 | Only Lab Staff and Admin may record checkout and return. Only Out reservations may be returned. |
| BR-13 | Equipment remains under maintenance while any associated maintenance report is open. |
| BR-14 | Completed reservation history normally displays records from the previous 30 days. Legacy records without completion dates remain visible. |
| BR-15 | Notifications may only be viewed or marked as read by their intended recipient. |
| BR-16 | Administrators may manage other accounts but cannot remove or deactivate their own administrator access. Promotion to Admin requires an active account. |

### 7.2 Reservation Status Transitions

| Current Status | Operation | Resulting Status |
| --- | --- | --- |
| New reservation | Submit request | Pending |
| Pending | Approve | Approved |
| Pending | Reject | Rejected |
| Pending | Cancel | Cancelled |
| Approved | Cancel | Cancelled |
| Approved | Check out | Out |
| Out | Return | Returned |

Returned, Rejected and Cancelled are completed states. An expired Approved reservation is no longer eligible for checkout but is not automatically assigned a new status.

### 7.3 Role-Based Access Matrix

| Operation | Student | Teacher | Lab Staff | Admin |
| --- | --- | --- | --- | --- |
| Browse equipment | Yes | Yes | Yes | Yes |
| Create reservation | Yes | Yes | Yes | No |
| View personal reservations | Yes | Yes | Yes | N/A |
| Cancel own eligible reservation | Yes | Yes | Yes | No |
| Review eligible borrower requests | No | No | Yes | Yes |
| Review Lab Staff requests | No | No | No | Yes |
| Record checkout and return | No | No | Yes | Yes |
| Report equipment issues | Yes | Yes | Yes | Yes |
| Resolve maintenance reports | No | No | Yes | Yes |
| Add or update equipment | No | No | Yes | Yes |
| Manage user access | No | No | No | Yes |
| View personal notifications | Yes | Yes | Yes | Yes |
| Manage profile and theme | Yes | Yes | Yes | Yes |

Lab Staff can supervise Student and Teacher reservations and perform circulation for approved or checked-out reservations. Other staff members' pending requests and completed history are restricted. Administrators have access to all reservation records within the applicable history visibility rules.

## 8. Functional Requirements

Functional requirements describe the operations the system must provide.

| ID | Functional Requirement | Priority |
| --- | --- | --- |
| FR-01 | The system shall allow active users to authenticate using their selected role, registered email or university ID, and password, and shall allow authenticated users to log out. | Must |
| FR-02 | The system shall enforce server-side access permissions according to the four defined user roles. | Must |
| FR-03 | The system shall prevent conflicting reservation intervals for the same equipment and reject reservations for equipment under maintenance. | Must |
| FR-04 | The system shall allow Student, Teacher and Lab Staff registration, validate registration details and prevent duplicate registered identities. | Must |
| FR-05 | The system shall allow authenticated users to bind a missing email address or university ID after validating their current password. Existing identities shall remain unchanged. | Should |
| FR-06 | The system shall provide local password recovery for eligible active non-Admin accounts using a registered identity and matching new passwords. | Should |
| FR-07 | The system shall allow Administrators to activate, deactivate and change the roles of other accounts while protecting their own administrator access. | Must |
| FR-08 | The system shall allow Administrators to reset account passwords subject to password validation requirements. | Should |
| FR-09 | The system shall display equipment information and support filtering by name, category, laboratory and current availability. | Must |
| FR-10 | The system shall allow Lab Staff and Administrators to add equipment and update equipment information. | Must |
| FR-11 | The system shall allow eligible borrowers to submit equipment reservations with valid future start and end times. | Must |
| FR-12 | The system shall allow authorized reviewers to approve or reject Pending reservations and record the reviewer identity. | Must |
| FR-13 | The system shall allow borrowers to cancel their own Pending or Approved reservations. | Must |
| FR-14 | The system shall display reservation details, reviewer information, scheduled times, available timestamps and checkout eligibility within authorized views. | Must |
| FR-15 | The system shall allow Lab Staff and Administrators to check out eligible Approved reservations after validating time and equipment availability. | Must |
| FR-16 | The system shall allow Lab Staff and Administrators to record the return of checked-out equipment. | Must |
| FR-17 | The system shall allow authenticated users to report equipment issues and place affected equipment under maintenance. | Must |
| FR-18 | The system shall allow Lab Staff and Administrators to resolve open maintenance reports and restore equipment availability when no open reports remain. | Must |
| FR-19 | The system shall generate relevant reservation and maintenance notifications and allow recipients to mark their notifications as read individually or collectively. | Should |
| FR-20 | The system shall provide role-appropriate completed reservation history using the defined 30-day visibility rule. | Should |
| FR-21 | The system shall provide role-specific dashboards containing relevant statistics, reservations and management options. | Should |
| FR-22 | The system shall provide Light, Dark, Ocean Blue and Midnight Violet themes and retain the selected theme when browser storage is available. | Could |

## 9. Non-Functional Requirements

Non-functional requirements define the quality attributes and operating constraints of the system.

| ID | Quality Attribute | Requirement | Verification Method | Priority |
| --- | --- | --- | --- | --- |
| NFR-01 | Security | Passwords shall be stored as hashes, and newly set passwords shall contain between 8 and 128 characters. | Source inspection and authentication tests | Must |
| NFR-02 | Access Control | Restricted operations shall be checked on the server. Inactive accounts shall not retain access through existing sessions. | Role and session regression tests | Must |
| NFR-03 | Request Integrity | State-changing form submissions shall require a valid CSRF token. | Valid and invalid CSRF request tests | Must |
| NFR-04 | Data Integrity | Related database changes shall use transactions, and reservation and circulation operations shall use equipment-level locking to support consistent updates. | Functional tests, source inspection and MySQL concurrency testing | Must |
| NFR-05 | Reliability | Failed database operations shall be rolled back, and invalid operations shall return appropriate error responses. | Exception and invalid-input tests | Must |
| NFR-06 | Performance | Common catalogue and dashboard requests should complete within two seconds on the local demonstration environment under normal sample-data usage. | Local response-time measurement | Should |
| NFR-07 | Usability | Users shall receive clear reservation statuses, validation feedback and checkout eligibility information. | Manual browser verification | Must |
| NFR-08 | Maintainability | Application responsibilities shall be separated into readable modules with shared validation and data-access helpers where appropriate. | Source inspection and Python compilation | Should |
| NFR-09 | Compatibility | The system shall operate using the documented Python 3.11 and MySQL 8 development environment with a modern web browser. | Local environment verification | Must |
| NFR-10 | Configuration Protection | Database credentials and secret configuration values shall remain outside version-controlled application source files. | Configuration and Git inspection | Must |
| NFR-11 | Recoverability | Reservation, maintenance and notification records shall remain in persistent MySQL storage across application restarts. | Database inspection and restart verification | Must |

The two-second response-time requirement was evaluated on 12 December 2026 using ten local server-side requests per page. Maximum response times were 71.77 ms for the dashboard and 22.63 ms for the equipment catalogue. The isolated MySQL concurrent reservation test also passed. These results apply to the tested scenarios; full fresh-install reproduction and production load testing are outside the recorded evidence.

### 9.1 Academic Security Constraint

The password recovery feature intentionally permits local password reset using a registered email or university ID without OTP or identity-ownership verification.

Recovery is restricted to loopback requests and excludes inactive and administrator accounts. However, these restrictions do not make identity-only recovery suitable for production use.

Demonstration accounts should be used instead of real institutional credentials.

## 10. Requirements Prioritization

The MoSCoW method is used to distinguish essential functionality from additional improvements and features excluded from the current release.

| Priority | Meaning | Requirements |
| --- | --- | --- |
| Must Have | Essential for the core system to operate correctly. | FR-01, FR-02, FR-03, FR-04, FR-07, FR-09 to FR-18 |
| Should Have | Important improvements that support management and usability. | FR-05, FR-06, FR-08, FR-19, FR-20, FR-21 |
| Could Have | Optional enhancements that improve the user experience. | FR-22 |
| Won't Have This Release | Functionality intentionally excluded from the current prototype. | External identity integration, OTP, mobile applications, payment services, hardware tracking and automated penalties |

Core authentication, reservation, approval, circulation and maintenance functions receive the highest priority because the system cannot meet its main objectives without them.

Profile improvements, notifications, history and dashboard summaries support usability and administrative efficiency. Theme customization is an optional enhancement rather than a dependency of core operations.

## 11. Requirements Validation

Requirements are evaluated against the following criteria:

- Clarity: each requirement describes a specific system behaviour or quality attribute.
- Relevance: each requirement supports the laboratory management objectives.
- Consistency: requirements do not contradict defined role permissions or business rules.
- Testability: requirements can be checked through functional tests, source inspection or manual verification.
- Traceability: unique requirement identifiers support links to use cases, system models, implementation modules and test cases.
- Feasibility: requirements remain within the scope of a local academic prototype.

Local verification recorded 99 audit and administrator assertions and 25 reservation assertions without reported failures. These counts include repeated checks.

Functional regression tests used isolated SQLite databases. MySQL connectivity, the six-table database structure, concurrent reservation handling and persistence across application restarts were verified separately. The recorded verification supports the defined academic prototype within the tested conditions but does not establish exhaustive coverage or production readiness.

Detailed test cases and requirement-to-implementation mappings are maintained as separate project documentation.

## 12. Requirements Baseline

This document defines the requirements baseline for the current LabReserve Academic prototype.

Future changes should be evaluated against the existing scope, business rules, implementation and test cases. Any approved change should be reflected consistently in the requirements documentation, use cases, UML diagrams and verification records.
