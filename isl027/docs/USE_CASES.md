# Use Cases and User Stories

**Project:** LabReserve Academic - University Laboratory Equipment Reservation and Maintenance Management System

**Project Type:** Software Engineering Final Project

## 1. Overview

This document describes how users interact with LabReserve Academic. It explains the main system operations, the conditions required to perform them and the expected outcomes.

The use cases focus on the essential laboratory management workflows. User stories describe the system requirements from the perspective of its different users.

The functional requirement identifiers used in this document correspond to REQUIREMENTS.md.

## 2. System Actors

| Actor | Description | Main Activities |
| --- | --- | --- |
| Student | A university student who needs laboratory equipment for academic activities. | Browse equipment, submit reservations, cancel eligible bookings, view history and report issues. |
| Teacher | A university teacher who requires equipment for teaching or research. | Reserve equipment, manage personal reservations and report equipment issues. |
| Lab Staff | A laboratory employee responsible for equipment and daily laboratory operations. | Review eligible requests, manage equipment, record checkout and return, resolve maintenance reports and submit personal reservations. |
| Admin | An administrator responsible for supervising the system. | Manage user access, review reservations, manage equipment, supervise circulation and resolve maintenance reports. |

All four actors can sign in, manage their available profile settings, view personal notifications and change the interface theme.

## 3. Use Case Diagram

The UML use case diagram represents the interactions between the four main actors and the LabReserve Academic system.

The system boundary includes authentication, equipment management, reservation management, circulation, maintenance, notifications and account administration.

The diagram is maintained in the following files:

- [Draw.io source](uml/LabReserve_Design.Drawio)
- [Use Case Diagram](uml/exports/LabReserve_Design-01%20-%20Use%20Case%20Diagram.drawio.png)

The detailed use cases below provide additional information about the main interactions represented in the system model.

## 4. Detailed Use Cases

### UC-01: User Authentication

| Attribute | Description |
| --- | --- |
| Use Case ID | UC-01 |
| Primary Actors | Student, Teacher, Lab Staff, Admin |
| Description | Allows a registered user to sign in and access the system according to their assigned role. |
| Trigger | The user opens the login page and submits their credentials. |
| Preconditions | The user has a registered email or university ID and a valid password. The account is active for successful authentication. |
| Related Requirements | FR-01, FR-02, FR-04, FR-05, FR-06 |

#### Main Success Flow

1. The user opens the login page.
2. The user selects their account type.
3. The user enters a registered email address or university ID.
4. The user enters their password.
5. The system validates the submitted information.
6. The system checks the account role, password and activation status.
7. The system establishes an authenticated session.
8. The user is redirected to the appropriate dashboard.

#### Alternative Flows

**A1: Register a new account**

1. The user opens the registration page.
2. The user selects Student, Teacher or Lab Staff.
3. The user enters their name, email or university ID, password and password confirmation.
4. The system validates the submitted information.
5. A Student account is activated automatically.
6. A Teacher or Lab Staff account remains inactive until approved by an administrator.

**A2: Recover a forgotten password**

1. The user opens the password recovery page from the local application.
2. The user provides a registered email or university ID.
3. The user enters and confirms a new password.
4. The system checks whether the account is active and eligible for recovery.
5. The system updates the password hash and redirects the user to sign in.

**A3: Bind an additional identity**

1. An authenticated user opens their profile settings.
2. The user provides a missing email address or university ID.
3. The user confirms their current password.
4. The system validates and saves the additional identity.

#### Exception Flows

- Incorrect credentials or an incorrect account type prevent authentication.
- Inactive accounts cannot sign in.
- Duplicate email addresses or university IDs are rejected.
- Invalid registration information or mismatched passwords are rejected.
- Password recovery is unavailable to inactive accounts and administrators.
- An existing registered identity cannot be replaced through profile binding.

#### Postconditions

- Successful authentication creates an active user session.
- The user receives access according to their current role.
- Failed authentication does not grant access to protected functions.

---

### UC-02: Equipment Reservation

| Attribute | Description |
| --- | --- |
| Use Case ID | UC-02 |
| Primary Actors | Student, Teacher, Lab Staff |
| Supporting Actors | Lab Staff and Admin as authorized reviewers |
| Description | Allows an eligible borrower to reserve laboratory equipment for a specified time interval. |
| Trigger | The borrower selects an equipment item and submits a reservation request. |
| Preconditions | The borrower is authenticated and has permission to reserve equipment. The selected equipment exists. |
| Related Requirements | FR-02, FR-03, FR-09, FR-11, FR-13, FR-14, FR-19 |

#### Main Success Flow

1. The borrower opens the equipment catalogue.
2. The borrower selects the required equipment.
3. The borrower enters the reservation start and end times.
4. The system validates the selected time interval.
5. The system checks the equipment condition and existing reservation intervals.
6. The system creates a reservation with Pending status.
7. The system notifies the appropriate reviewers.
8. The reservation appears in the borrower's dashboard.

#### Alternative Flows

**A1: Search for suitable equipment**

The borrower filters equipment by name, category, laboratory or current availability before selecting an item.

**A2: Lab Staff reservation**

When the borrower is a member of Lab Staff, the system records the request as a staff reservation and notifies eligible administrators.

**A3: Cancel a reservation**

The borrower may cancel their own Pending or Approved reservation. The system changes its status to Cancelled, records the completion time and generates the relevant notifications.

#### Exception Flows

- A reservation with an invalid or past start time is rejected.
- The end time must be later than the start time.
- Overlapping intervals for the same equipment are rejected when an existing reservation is Pending, Approved or Out.
- Equipment under maintenance cannot be reserved.
- An administrator cannot create a borrower reservation.
- A borrower cannot cancel another user's reservation or a reservation that is already checked out.

#### Postconditions

- A successful request is stored with Pending status.
- Eligible reviewers receive a notification.
- The borrower can view the reservation details.
- An invalid request does not create a reservation.

---

### UC-03: Reservation Approval and Rejection

| Attribute | Description |
| --- | --- |
| Use Case ID | UC-03 |
| Primary Actors | Lab Staff, Admin |
| Supporting Actors | Student, Teacher and Lab Staff as borrowers |
| Description | Allows an authorized reviewer to evaluate and approve or reject a reservation request. |
| Trigger | A reviewer selects a decision for a Pending reservation. |
| Preconditions | The reviewer is authenticated and authorized to review the selected reservation. The reservation has Pending status. |
| Related Requirements | FR-02, FR-03, FR-12, FR-14, FR-19 |

#### Main Success Flow

1. The reviewer opens the dashboard.
2. The system displays the reservation requests that the reviewer is permitted to manage.
3. The reviewer examines the borrower, equipment and reservation schedule.
4. The reviewer selects Approve.
5. The system validates the reviewer's permissions.
6. The system checks the reservation time, equipment condition and conflicting bookings.
7. The system changes the reservation status to Approved.
8. The reviewer identity is recorded.
9. The borrower receives an approval notification.

#### Alternative Flows

**A1: Reject a reservation**

1. The reviewer selects Reject.
2. The system validates the reviewer's authority and reservation status.
3. The reservation status changes to Rejected.
4. The system records the reviewer and completion time.
5. The borrower receives a rejection notification.

**A2: Review a staff reservation**

A Lab Staff reservation is reviewed by an administrator rather than another member of Lab Staff.

#### Exception Flows

- A reviewer cannot approve or reject their own reservation.
- Lab Staff cannot review another staff reservation.
- A reservation that is no longer Pending cannot be reviewed again.
- Approval is rejected if the reservation start time has already arrived.
- Approval is rejected if the equipment is under maintenance or a scheduling conflict exists.
- An invalid decision is rejected without changing the reservation.

#### Postconditions

- The reservation has either Approved or Rejected status.
- The reviewer identity is stored.
- The borrower receives the corresponding notification.
- An approved reservation becomes eligible for checkout only when the checkout conditions are satisfied.

---

### UC-04: Equipment Checkout and Return

| Attribute | Description |
| --- | --- |
| Use Case ID | UC-04 |
| Primary Actors | Lab Staff, Admin |
| Supporting Actors | Student, Teacher, Lab Staff as borrowers |
| Description | Records the physical collection and return of reserved laboratory equipment. |
| Trigger | An authorized manager records the equipment checkout or return. |
| Preconditions | The manager is authenticated. Checkout requires an Approved reservation, while return requires an Out reservation. |
| Related Requirements | FR-02, FR-14, FR-15, FR-16, FR-19, FR-20 |

#### Main Success Flow

1. The borrower arrives to collect the reserved equipment.
2. Lab Staff or an administrator opens the approved reservation.
3. The system displays the reservation details and checkout eligibility.
4. The manager selects Check out.
5. The system validates the reservation period and equipment condition.
6. The system confirms that no previous checkout remains outstanding for the equipment.
7. The reservation status changes from Approved to Out.
8. The checkout time is recorded.
9. The borrower receives a checkout notification.
10. When the borrower returns the equipment, the manager selects Record return.
11. The system verifies that the reservation has Out status.
12. The reservation status changes to Returned.
13. The return and completion times are recorded.
14. The borrower receives a return notification.

#### Alternative Flows

**A1: Reservation period has not started**

The system displays the reason for checkout unavailability and disables the checkout action.

**A2: Equipment is already checked out**

The system indicates that the previous borrower must return the equipment before another checkout can occur.

**A3: Review completed circulation records**

Authorized users can open the completed reservation history and view recorded checkout and return information.

#### Exception Flows

- Checkout is rejected before the reservation start time.
- Checkout is rejected at or after the reservation end time.
- Equipment under maintenance cannot be checked out.
- An outstanding checkout prevents another checkout of the same equipment.
- Students and Teachers cannot record checkout or return.
- A reservation that is not Out cannot be returned.
- The server revalidates checkout conditions when the action is submitted.

#### Postconditions

- A successful checkout creates an Out reservation with a recorded checkout time.
- A successful return creates a Returned reservation with recorded return and completion times.
- Equipment availability reflects any remaining maintenance restrictions or outstanding checkout.
- Relevant notifications are stored.

---

### UC-05: Maintenance Management

| Attribute | Description |
| --- | --- |
| Use Case ID | UC-05 |
| Primary Actors | Student, Teacher, Lab Staff, Admin |
| Supporting Actors | Lab Staff and Admin as maintenance managers |
| Description | Allows equipment issues to be reported, recorded and resolved. |
| Trigger | An authenticated user reports an issue with an equipment item. |
| Preconditions | The reporting user is authenticated and the equipment exists. Resolution requires an authorized manager and an open maintenance report. |
| Related Requirements | FR-02, FR-03, FR-17, FR-18, FR-19 |

#### Main Success Flow

1. The user selects an equipment item.
2. The user enters a description of the equipment issue.
3. The system validates the report.
4. The system creates a maintenance record with Open status.
5. The equipment status changes to Maintenance.
6. Relevant active managers receive a notification.
7. Lab Staff or an administrator reviews the maintenance record.
8. After the issue is addressed, the manager selects Resolve.
9. The system marks the report as Resolved and records the resolution time.
10. The system checks whether other open reports exist for the same equipment.
11. If no open reports remain, the equipment maintenance status is cleared.
12. The original reporter receives a resolution notification.

#### Alternative Flows

**A1: Multiple maintenance reports**

If another open report exists for the same equipment, resolving one report does not restore its operational status. The equipment remains under maintenance until all associated open reports are resolved.

**A2: Maintenance record review**

Lab Staff and administrators can review open and resolved maintenance records.

#### Exception Flows

- Empty or invalid issue descriptions are rejected.
- Maintenance cannot be reported for a nonexistent equipment item.
- Unauthorized users cannot resolve maintenance reports.
- A report that is already resolved cannot be resolved again.
- Maintenance restrictions prevent affected reservation approval and checkout operations.

#### Postconditions

- A submitted issue is stored with its reporter and equipment information.
- Equipment under maintenance remains restricted.
- Resolved reports retain their resolution records.
- The equipment becomes operationally available after all open reports are resolved, subject to any outstanding checkout.

---

### UC-06: User Account Management

| Attribute | Description |
| --- | --- |
| Use Case ID | UC-06 |
| Primary Actor | Admin |
| Supporting Actors | Student, Teacher, Lab Staff and other Administrators |
| Description | Allows an administrator to manage user roles, account activation and account passwords. |
| Trigger | An administrator opens the user management page and submits an account change. |
| Preconditions | The acting administrator is authenticated and has active administrator access. The target account exists. |
| Related Requirements | FR-02, FR-04, FR-07, FR-08 |

#### Main Success Flow

1. The administrator opens the user management page.
2. The system displays registered user accounts.
3. The administrator selects a target account.
4. The administrator selects the appropriate role and activation status.
5. The system validates the acting administrator's current access.
6. The system checks the selected role and account restrictions.
7. The system saves the account changes.
8. The updated information appears on the user management page.
9. Subsequent protected requests use the account's current permissions.

#### Alternative Flows

**A1: Approve a registered account**

The administrator activates an inactive Teacher or Lab Staff account, allowing that user to sign in.

**A2: Promote an account**

The administrator assigns the Admin role to another account. The account must be active when promoted.

**A3: Revoke administrator permissions**

The administrator changes another administrator's role to Student, Teacher or Lab Staff. The affected user loses administrator permissions.

**A4: Reset an account password**

The administrator provides a valid new password for a selected account. The system stores the new password as a hash.

**A5: Deactivate or reactivate an account**

The administrator changes another account's activation status. A deactivated user cannot continue accessing protected functions through an existing session.

#### Exception Flows

- A non-Admin user cannot manage accounts.
- An administrator cannot remove or deactivate their own administrator access.
- An inactive account cannot be promoted to Admin without activation.
- An invalid role selection is rejected.
- Invalid password values are rejected.
- A nonexistent account cannot be modified.

#### Postconditions

- The selected account contains the updated role or activation status.
- Updated permissions apply to subsequent protected requests.
- The acting administrator retains their own administrator access.
- A failed operation does not grant additional permissions.

## 5. User Stories and Acceptance Criteria

User stories describe what users need from the system and why each function is useful.

Acceptance criteria define the observable conditions required for a story to be considered satisfied.

### 5.1 Student Stories

| ID | User Story | Acceptance Criteria | Requirements |
| --- | --- | --- | --- |
| US-01 | As a Student, I want to register and sign in so that I can access laboratory equipment services. | A valid Student account is activated at registration. Duplicate identities and incorrect credentials are rejected. | FR-01, FR-04 |
| US-02 | As a Student, I want to search and filter equipment so that I can find suitable items. | Equipment can be filtered by name, category, laboratory and current availability. | FR-09 |
| US-03 | As a Student, I want to reserve equipment for a specific period so that I can complete my practical work. | A valid reservation becomes Pending. Invalid intervals, overlapping reservations and maintenance restrictions are enforced. | FR-03, FR-11 |
| US-04 | As a Student, I want to view and cancel eligible reservations so that I can manage my bookings. | Personal reservation details are visible. Only the user's own Pending or Approved reservations can be cancelled. | FR-13, FR-14 |

### 5.2 Teacher Stories

| ID | User Story | Acceptance Criteria | Requirements |
| --- | --- | --- | --- |
| US-05 | As a Teacher, I want to reserve equipment for teaching and research so that I can plan academic activities. | An active Teacher account can submit a valid reservation and view its approval status. | FR-04, FR-11, FR-14 |
| US-06 | As a Teacher, I want to view approved reservation details so that I know when and where to collect equipment. | The reservation displays scheduled times, equipment location, reviewer information and checkout readiness when applicable. | FR-14 |
| US-07 | As a Teacher, I want to receive booking notifications so that I can stay informed about my requests. | Relevant reservation notifications are delivered and can be marked as read. | FR-19 |
| US-08 | As a Teacher, I want to report equipment issues so that laboratory staff can address them. | A valid report creates an Open maintenance record and places the equipment under maintenance. | FR-17, FR-19 |

### 5.3 Lab Staff Stories

| ID | User Story | Acceptance Criteria | Requirements |
| --- | --- | --- | --- |
| US-09 | As a member of Lab Staff, I want to review eligible reservations so that equipment usage can be controlled. | Eligible Student and Teacher requests can be approved or rejected. Self-review and staff reservation review are blocked. | FR-02, FR-12 |
| US-10 | As a member of Lab Staff, I want to record equipment checkout and return so that borrowing records remain accurate. | Checkout requires an Approved reservation and valid equipment availability. Return requires Out status. Relevant timestamps are stored. | FR-15, FR-16 |
| US-11 | As a member of Lab Staff, I want to manage equipment information and maintenance reports so that the catalogue reflects actual laboratory conditions. | Equipment information can be added or updated. Maintenance reports can be resolved, and unresolved reports retain maintenance restrictions. | FR-10, FR-18 |
| US-12 | As a member of Lab Staff, I want to reserve equipment for my own work so that I can use laboratory resources when needed. | A valid staff reservation becomes Pending and requires Admin review. | FR-11, FR-12 |

### 5.4 Administrator Stories

| ID | User Story | Acceptance Criteria | Requirements |
| --- | --- | --- | --- |
| US-13 | As an Admin, I want to manage user roles and account activation so that system access remains controlled. | Account roles and activation can be changed. Other administrators can be demoted or deactivated. The acting administrator cannot remove their own access. | FR-02, FR-07 |
| US-14 | As an Admin, I want to review staff reservation requests so that staff borrowing remains properly supervised. | Pending staff requests can be approved or rejected by an authorized administrator, subject to reservation rules. | FR-03, FR-12 |

### 5.5 Common User Stories

| ID | User Story | Acceptance Criteria | Requirements |
| --- | --- | --- | --- |
| US-15 | As an authenticated user, I want to view my relevant history and dashboard information so that I can monitor laboratory activities. | The dashboard and completed history follow the user's permissions. The history applies the 30-day visibility rule and retains undated legacy records. | FR-20, FR-21 |
| US-16 | As a user, I want to manage my account settings and interface preferences so that the application is convenient to use. | A missing identity can be bound after password validation. Eligible users can recover passwords locally. Administrators can reset account passwords. The selected theme is retained when browser storage is available. | FR-05, FR-06, FR-08, FR-22 |

## 6. Use Case Relationships

The main system operations are connected through the following dependencies.

| Use Case | Related Use Case | Relationship |
| --- | --- | --- |
| UC-02 Equipment Reservation | UC-01 User Authentication | Authentication is required before submitting a reservation. |
| UC-03 Reservation Approval and Rejection | UC-02 Equipment Reservation | A reservation must exist before it can be reviewed. |
| UC-04 Equipment Checkout and Return | UC-03 Reservation Approval and Rejection | Checkout requires an approved reservation. |
| UC-05 Maintenance Management | UC-02 and UC-04 | Maintenance status affects reservation and checkout eligibility. |
| UC-06 User Account Management | UC-01 User Authentication | Account activation and role changes determine access permissions. |

These relationships describe workflow dependencies. They do not automatically represent UML include or extend relationships.

## 7. Requirements Mapping

| Use Case or Supporting Function | Functional Requirements |
| --- | --- |
| UC-01 User Authentication | FR-01, FR-02, FR-04, FR-05, FR-06 |
| UC-02 Equipment Reservation | FR-02, FR-03, FR-09, FR-11, FR-13, FR-14, FR-19 |
| UC-03 Reservation Approval and Rejection | FR-02, FR-03, FR-12, FR-14, FR-19 |
| UC-04 Equipment Checkout and Return | FR-02, FR-14, FR-15, FR-16, FR-19, FR-20 |
| UC-05 Maintenance Management | FR-02, FR-03, FR-17, FR-18, FR-19 |
| UC-06 User Account Management | FR-02, FR-04, FR-07, FR-08 |
| Supporting equipment management | FR-10 |
| Supporting dashboards and history | FR-20, FR-21 |
| Supporting interface preferences | FR-22 |

The six detailed use cases describe the main system workflows. Supporting functions are covered by the user stories and acceptance criteria.

Together, these descriptions provide a basis for system modelling, functional testing and requirements traceability.
