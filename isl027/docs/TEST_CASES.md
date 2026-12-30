# Software Testing and Test Cases

**Project:** LabReserve Academic - University Laboratory Equipment Reservation and Maintenance Management System

**Project Type:** Software Engineering Final Project

## 1. Testing Objectives

The main purpose of testing is to verify that the application operates according to its functional requirements and business rules.

Testing focuses on:

- Correct behaviour of the main laboratory management functions.
- Protection against unauthorized operations.
- Prevention of conflicting equipment reservations.
- Correct reservation status transitions.
- Accurate maintenance and notification records.
- Consistency between interface behaviour and server-side validation.
- Preservation of existing functionality after application changes.
- Compatibility with the local MySQL environment.

## 2. Testing Environment

| Component | Environment |
| --- | --- |
| Operating System | Windows |
| Programming Language | Python 3.11 |
| Application Framework | Flask |
| Automated Testing | Flask test client and Python assertions |
| Functional Test Database | Temporary in-memory SQLite database |
| Application Database | MySQL 8 |
| Browser | Google Chrome |
| Development Environment | Visual Studio Code and PowerShell |
| Runtime Verification Date | 12 December 2026 |
| Final Source Review | 13 December 2026 |

Automated functional tests use temporary databases and independently prepared test accounts. This prevents test operations from modifying the application's existing MySQL records.

MySQL connectivity and schema inspection are performed separately using the local application configuration.

## 3. Testing Methods

### 3.1 Functional Testing

Functional testing verifies whether the application performs its intended operations, including authentication, reservations, approval, circulation and maintenance management.

### 3.2 Negative Testing

Negative testing checks how the application responds to invalid input, unauthorized access, conflicting reservations and invalid status transitions.

### 3.3 Integration Testing

Integration testing examines interactions between application routes, database models, authentication, reservation records and notifications.

### 3.4 Regression Testing

Regression testing is performed after application changes to identify unexpected effects on previously working functionality.

### 3.5 Interface Testing

Interface testing examines navigation, reservation details, checkout button availability, error messages and theme selection.

Automated interface checks inspect rendered HTML. Visual appearance and browser interaction are reviewed separately.

### 3.6 Database Verification

Database verification checks the MySQL connection, required tables and available schema columns.

## 4. Test Preparation

The automated test environment contains:

- One Student account.
- One Teacher account.
- Two Lab Staff accounts.
- One Admin account.
- One sample laboratory.
- One sample equipment item.
- Separate authenticated test clients.
- A temporary SQLite database.
- Valid CSRF tokens for normal form submissions.

Additional reservation and maintenance records are created during testing according to each test scenario.

The application database is not used for destructive automated tests.

## 5. Functional Test Cases

Each test case represents a specific scenario or a related group of assertions.

PASS indicates that the recorded verification supports the stated result. PARTIAL indicates that only part of the scenario has been verified. NOT TESTED indicates that dedicated final verification evidence is not available.

### 5.1 Authentication and Account Settings

| ID | Requirement | Preconditions | Test Procedure | Expected Result | Actual Result | Status |
| --- | --- | --- | --- | --- | --- | --- |
| TC-01 | FR-01 | Active accounts exist for all four roles. | Sign in separately using each test account and its assigned role. | Valid credentials establish authenticated sessions. | All five test accounts returned successful login redirects. | PASS |
| TC-02 | FR-02 | No authenticated session exists. | Open the protected dashboard. | The guest is redirected to login. | HTTP 302 redirect returned. | PASS |
| TC-03 | FR-01 | The user is already authenticated. | Open the login page again. | The user is redirected away from the guest page. | Redirect verified for all five accounts. | PASS |
| TC-04 | FR-21 | Test users are authenticated. | Open dashboard, history, notifications, equipment and profile pages. | Authorized pages load successfully. | HTTP 200 returned for every tested account and page. | PASS |
| TC-05 | FR-02 | Student and Teacher accounts are authenticated. | Access the user administration and maintenance management pages respectively. | Restricted operations are denied. | Both requests returned HTTP 403. | PASS |
| TC-06 | FR-02 | Lab Staff and Admin accounts are authenticated. | Open maintenance management as Lab Staff and user management as Admin. | Authorized management pages load successfully. | Both requests returned HTTP 200. | PASS |
| TC-07 | FR-05 | A Student account has no registered email. | Submit a valid email and current password through profile settings. | The missing email is bound to the account. | HTTP 200 returned and the stored email was verified. | PASS |
| TC-08 | FR-04 | Registration page is available. | Register Student, Teacher and Lab Staff accounts and attempt duplicate registration. | Students become active, other accounts require approval, and duplicate identities are rejected. | Student activation, Teacher/Lab Staff approval requirements and duplicate identity checks passed. | PASS |
| TC-09 | FR-06 | An eligible active non-Admin account exists. | Submit a valid registered identity and matching new passwords from the local recovery page. | The account password is updated according to recovery rules. | Local recovery and password change passed for the tested eligible account. | PASS |
| TC-10 | FR-01, FR-05 | An account is available with a registered email or a missing university ID. | Verify email-based login and bind a missing university ID. | Valid email login and identity binding succeed. | Email login and missing university ID binding passed; earlier identity checks also passed. | PASS |
| TC-11 | FR-01 | An authenticated browser session exists. | Select Logout and inspect the redirected page. | The user returns to the login page. | Browser logs recorded POST /logout with HTTP 302 followed by GET /login with HTTP 200. | PASS |

### 5.2 Administrator Management

| ID | Requirement | Preconditions | Test Procedure | Expected Result | Actual Result | Status |
| --- | --- | --- | --- | --- | --- | --- |
| TC-12 | FR-07 | An Admin and a non-Admin account exist. | Attempt to promote the account without activating it. | Inactive promotion is rejected and the previous role is preserved. | HTTP 400 returned and Teacher role remained unchanged. | PASS |
| TC-13 | FR-07 | An active non-Admin account exists. | Promote the account to Admin with activation enabled. | The account becomes an active administrator. | Admin role, active status and access to user management were verified. | PASS |
| TC-14 | FR-07 | Two administrator accounts exist. | Change the other administrator to Teacher. | Administrator permissions are removed. | Demotion was saved successfully. | PASS |
| TC-15 | FR-02, FR-07 | A demoted administrator retains an existing session. | Attempt to open user management and promote another account. | Former administrator privileges are denied. | Both restricted requests returned HTTP 403. | PASS |
| TC-16 | FR-07 | Another active administrator exists. | Deactivate the other administrator and inspect its existing session. | Account becomes inactive and protected access is denied. | Deactivation persisted and the session received HTTP 403. | PASS |
| TC-17 | FR-07 | An inactive administrator exists. | Reactivate the account through user management. | The account becomes active again. | Reactivation was saved and verified. | PASS |
| TC-18 | FR-07 | The acting administrator is authenticated. | Attempt to deactivate or demote the acting administrator's own account. | The administrator retains their own active access. | Both operations returned HTTP 403 and the account remained active. | PASS |
| TC-19 | FR-07 | Another administrator exists. | Change the target role separately to Student, Teacher and Lab Staff. | Each valid role change is saved. | All three role transitions passed. | PASS |
| TC-20 | FR-07 | A target account exists. | Submit an unsupported role value. | The invalid role is rejected without changing the account. | HTTP 400 returned and the original role remained unchanged. | PASS |
| TC-21 | FR-08 | Admin can manage another account. | Submit a valid replacement password and verify it against the stored account. | The replacement password is accepted by password verification. | Password reset returned HTTP 302 and password verification succeeded. | PASS |

### 5.3 Equipment Management

| ID | Requirement | Preconditions | Test Procedure | Expected Result | Actual Result | Status |
| --- | --- | --- | --- | --- | --- | --- |
| TC-22 | FR-09 | Sample equipment exists. | Open the equipment catalogue using each user role. | The equipment catalogue is accessible to authenticated users. | HTTP 200 returned for all five test accounts. | PASS |
| TC-23 | FR-09 | Equipment has an outstanding checkout. | Apply the Borrowed availability filter. | The checked-out equipment appears in the results. | The expected equipment was present. | PASS |
| TC-24 | FR-09 | Equipment has an open maintenance report. | Apply the Maintenance availability filter. | The affected equipment appears in the results. | The expected equipment was present. | PASS |
| TC-25 | FR-09 | Equipment records have names, categories and laboratory associations. | Apply name, category and laboratory filters individually and together. | Results match the selected filters. | Individual name, category, laboratory and combined filters passed. | PASS |
| TC-26 | FR-10 | An authorized equipment manager is authenticated. | Add equipment and update its information. | Valid changes are stored and displayed in the catalogue. | Equipment creation and update passed. | PASS |

### 5.4 Reservation Management

| ID | Requirement | Preconditions | Test Procedure | Expected Result | Actual Result | Status |
| --- | --- | --- | --- | --- | --- | --- |
| TC-27 | FR-11 | A Student account and available equipment exist. | Submit a valid future reservation interval. | A reservation is created and the user is redirected. | HTTP 302 returned and the reservation was present in the database. | PASS |
| TC-28 | FR-03 | An existing reservation occupies an equipment interval. | Submit another reservation for the same equipment and interval. | The conflicting reservation is rejected. | HTTP 409 returned. | PASS |
| TC-29 | FR-11 | An eligible borrower is authenticated. | Submit invalid reservation date values. | Invalid input is rejected. | HTTP 400 returned with the application error message. | PASS |
| TC-30 | FR-12 | A Pending reservation exists. | Attempt approval using a Teacher account. | Unauthorized review is rejected. | HTTP 403 returned. | PASS |
| TC-31 | FR-12 | A valid Pending Student reservation exists. | Approve the reservation using Lab Staff access. | The approval operation succeeds. | HTTP 302 returned and subsequent circulation checks succeeded. | PASS |
| TC-32 | FR-11, FR-12 | A Lab Staff account is authenticated. | Submit a staff reservation, then attempt review as the borrower and another staff member. | The request is created, but both staff review attempts are denied. | Creation returned HTTP 302 and both review attempts returned HTTP 403. | PASS |
| TC-33 | FR-12 | A Pending Lab Staff reservation exists. | Reject the reservation using Admin access. | The rejection operation succeeds. | HTTP 302 returned. | PASS |
| TC-34 | FR-13 | A borrower owns a Pending or Approved reservation. | Cancel an eligible reservation and attempt to cancel another user's reservation. | Eligible cancellation succeeds and unauthorized cancellation is rejected. | Pending and Approved cancellation passed; unauthorized ownership was rejected. | PASS |
| TC-35 | FR-03, FR-11 | Equipment is under maintenance or has adjacent reservation intervals. | Attempt reservation during maintenance and test adjacent valid intervals. | Maintenance restrictions are enforced and valid adjacent intervals are accepted. | Maintenance and overlapping intervals were rejected; adjacent intervals were accepted. | PASS |

### 5.5 Reservation Details and Checkout

| ID | Requirement | Preconditions | Test Procedure | Expected Result | Actual Result | Status |
| --- | --- | --- | --- | --- | --- | --- |
| TC-36 | FR-14 | An Approved reservation with reviewer information exists. | Open the reservation as its borrower, an Admin and authorized Lab Staff. | Reservation ID, reviewer, location, scheduled times and collection instructions are displayed. | Required detail fields were found in all three rendered views. | PASS |
| TC-37 | FR-02, FR-14 | Another borrower owns the reservation. | Attempt to locate the reservation details through the dashboard. | Another borrower's private reservation is not displayed. | Reservation detail card was absent. | PASS |
| TC-38 | FR-02, FR-15 | A borrower views an Approved reservation. | Inspect the rendered circulation controls. | Borrowers cannot perform checkout directly. | No circulation action button was rendered for the borrower. | PASS |
| TC-39 | FR-15 | An Approved reservation starts in the future. | Inspect manager and borrower views, then submit an early checkout request. | Checkout is disabled, an explanatory message appears and the server rejects early checkout. | Both manager views were disabled, the borrower message appeared and HTTP 409 was returned for the early request. | PASS |
| TC-40 | FR-15 | The reservation period has ended. | Inspect checkout eligibility as Admin, Lab Staff and borrower. | Checkout is disabled and an expired-period message appears. | Correct message and disabled manager buttons were verified. | PASS |
| TC-41 | FR-15 | The equipment is under maintenance. | Inspect checkout eligibility for the affected reservation. | Checkout is disabled and the maintenance reason is displayed. | Correct message and disabled manager buttons were verified. | PASS |
| TC-42 | FR-15 | Another borrower has not returned the equipment. | Inspect the Approved reservation during its scheduled interval. | Checkout is disabled until the previous borrower returns the item. | Correct message and disabled manager buttons were verified. | PASS |
| TC-43 | FR-15 | The reservation is Approved, its period is active and the equipment is operational. | Inspect manager and borrower views. | Checkout is enabled for managers and readiness is communicated to the borrower. | Enabled manager buttons and borrower readiness message were verified. | PASS |
| TC-44 | FR-15 | All checkout conditions are satisfied. | Submit checkout using Admin access. | The checkout succeeds and return becomes available. | HTTP 302 returned and the return button was enabled. | PASS |
| TC-45 | FR-16 | Equipment has been checked out. | Submit a return operation using Lab Staff access. | The return operation succeeds. | HTTP 302 returned and the completed history became available. | PASS |
| TC-46 | FR-14, FR-20 | A returned reservation exists. | Open the borrower's completed reservation details. | Checkout, return and completion information is displayed. | All three timestamp labels were present in the rendered history. | PASS |

### 5.6 Maintenance Management

| ID | Requirement | Preconditions | Test Procedure | Expected Result | Actual Result | Status |
| --- | --- | --- | --- | --- | --- | --- |
| TC-47 | FR-17 | Two borrowers and an equipment item exist. | Submit two maintenance reports for the same item. | Both issue reports are accepted. | Both submissions returned HTTP 302. | PASS |
| TC-48 | FR-18 | Two maintenance reports remain open for one item. | Resolve only the first report using Lab Staff access. | Equipment remains under maintenance. | Resolution succeeded and Maintenance status remained. | PASS |
| TC-49 | FR-18 | Only one open report remains. | Resolve the remaining report using Admin access. | Equipment becomes operationally available. | Resolution succeeded and Available status was verified. | PASS |
| TC-50 | FR-02, FR-18 | A normal borrower is authenticated. | Attempt to open the maintenance management page. | Restricted maintenance management access is denied. | Teacher access returned HTTP 403. | PASS |

### 5.7 Notifications and History

| ID | Requirement | Preconditions | Test Procedure | Expected Result | Actual Result | Status |
| --- | --- | --- | --- | --- | --- | --- |
| TC-51 | FR-19 | A Student submits a valid reservation. | Inspect notification recipients in the database. | Eligible active Lab Staff and Admin accounts receive notifications. | Both Lab Staff accounts and the Admin were verified as recipients. | PASS |
| TC-52 | FR-19 | A notification belongs to another account. | Attempt to mark that notification as read. | The unauthorized operation is rejected. | HTTP 404 returned. | PASS |
| TC-53 | FR-19 | The borrower has unread notifications. | Select the bulk mark-as-read operation. | All personal unread notifications become read. | HTTP 302 returned and unread notification count became zero. | PASS |
| TC-54 | FR-19 | A personal notification exists in the browser session. | Select the individual mark-as-read operation. | The request succeeds and the notification page reloads. | Individual read flag and recipient isolation checks passed. | PASS |
| TC-55 | FR-20 | A returned reservation exists. | Open the borrower's completed history. | The returned equipment is visible in personal history. | The expected equipment was present. | PASS |
| TC-56 | FR-20 | A completed reservation belongs to another borrower. | Open history using an unrelated borrower account. | The other borrower's record remains hidden. | History isolation passed. | PASS |
| TC-57 | FR-20 | Completed reservations have different completion dates. | Test records inside and outside the 30-day window and records without completion dates. | The history applies the defined visibility rules. | 30-day boundary, older records and undated legacy records passed. | PASS |

### 5.8 Interface and Error Handling

| ID | Requirement | Preconditions | Test Procedure | Expected Result | Actual Result | Status |
| --- | --- | --- | --- | --- | --- | --- |
| TC-58 | FR-22 | Application is running in a browser. | Change the interface theme using the theme selector. | The selected colour theme is displayed. | Theme update was confirmed during local browser review. | PASS |
| TC-59 | FR-22 | A theme has been selected. | Refresh the page and restart the application. | The browser restores the saved theme when storage is available. | Selected theme survived browser refresh and application restart (manual verification). | PASS |
| TC-60 | NFR-03 | An authenticated test client exists. | Submit a protected form without a CSRF token. | The request is rejected. | HTTP 400 returned. | PASS |
| TC-61 | NFR-05, NFR-07 | An invalid form submission is prepared. | Submit invalid reservation date values and a request without a CSRF token. | The application displays its custom error message. | The expected error message was verified in the responses. | PASS |
| TC-62 | NFR-05 | A route accepts POST requests only. | Send a GET request to the logout route. | The method restriction is preserved. | The response Allow header contained POST. | PASS |

## 6. Non-Functional Verification

| ID | Requirement | Verification Method | Actual Result | Status |
| --- | --- | --- | --- | --- |
| TC-63 | NFR-01 | Verify authentication and administrator password reset. | Password hashing and administrator reset boundaries of 7, 8, 128 and 129 characters passed. | PASS |
| TC-64 | NFR-02 | Test restricted routes, demoted administrator sessions and inactive accounts. | Unauthorized access was denied in the tested scenarios. | PASS |
| TC-65 | NFR-04 | Verify reservation conflicts and checkout restrictions using isolated SQLite tests, and concurrent overlapping reservations using an isolated MySQL schema. | Earlier conflict and checkout checks passed. Two simultaneous MySQL requests returned HTTP 409 and 302; one Pending reservation and one notification committed. InnoDB, READ COMMITTED. | PASS |
| TC-66 | NFR-05 | Review invalid operation responses and transaction failure handling. | Invalid operation checks and injected transaction failure passed: HTTP 503 and rollback verified. | PASS |
| TC-67 | NFR-06 | Measure catalogue and dashboard response times against the proposed two-second target. | 20 successful local server-side requests; dashboard maximum 71.77 ms and catalogue maximum 22.63 ms, both below 2000 ms. | PASS |
| TC-68 | NFR-07 | Inspect dashboard navigation, reservation details and checkout feedback. | Relevant pages, details and readiness messages passed. | PASS |
| TC-69 | NFR-08 | Inspect module responsibilities and compile application source files. | Earlier compilation passed. Source review and compilation on 13 December 2026 confirmed separate authentication, booking, review and circulation modules and shared booking helpers. | PASS |
| TC-70 | NFR-09 | Verify the local Python and MySQL environment. | Application operated successfully in the configured environment. | PASS |
| TC-71 | NFR-10 | Inspect environment configuration and tracked files. | No tracked .env or .venv entries were reported by the final verification command. | PASS |
| TC-72 | NFR-11 | Verify record persistence across a controlled server restart. | All six tables and 38 records retained identical SHA-256 fingerprints before and after application restart. | PASS |

## 7. MySQL Database Verification

The local MySQL connection and schema were verified on 12 December 2026: six tables, 41 columns and seven foreign keys.

| Table | Records at Verification | Columns | Result |
| --- | ---: | ---: | --- |
| users | 4 | 8 | PASS |
| laboratories | 3 | 3 | PASS |
| equipment | 15 | 6 | PASS |
| reservations | 3 | 12 | PASS |
| maintenance | 0 | 7 | PASS |
| notifications | 13 | 5 | PASS |
| Total | 38 | 41 | PASS |

The verification confirmed that all six required tables were accessible.

The record counts represent the database state at the time of inspection. They are not fixed requirements and may change during normal application usage.

The empty maintenance table does not indicate a failure. Maintenance operations were tested separately using temporary records.

## 8. Regression Testing Summary

| Test Group | Reported Assertions | Passed | Reported Failures |
| --- | ---: | ---: | ---: |
| Core application audit | 76 | 76 | 0 |
| Administrator management checks | 23 | 23 | 0 |
| Reservation-specific checks | 25 | 25 | 0 |
| Total reported assertions | 124 | 124 | 0 |

The administrator test suite reported 99 assertions, consisting of 76 audit assertions and 23 additional administrator checks.

The reservation test suite reported 25 targeted assertions and also repeated baseline authentication and access checks.

The total of 124 represents the reported assertion counters, not 124 independent test cases or the complete number of assertions executed.

### 8.1 Additional Verification - 12 December 2026

The additional isolated SQLite suite reported 11/11 targeted test cases passed. The earlier 124 reported assertions remain a separate historical result.

**Test catalogue status:** 72/72 PASS; 0 PARTIAL; 0 NOT TESTED.

| Local server-side response time | Dashboard | Equipment catalogue |
| --- | ---: | ---: |
| Requests (HTTP 200) | 10 | 10 |
| Mean (ms) | 13.32 | 8.50 |
| Median (ms) | 6.95 | 6.58 |
| Minimum (ms) | 5.32 | 5.63 |
| Maximum (ms) | 71.77 | 22.63 |
| Target (ms) | 2000 | 2000 |

TC-65 used an isolated MySQL schema with two simultaneous overlapping reservation requests. HTTP 409 and 302 were returned, with one committed Pending reservation and one notification. The temporary schema was removed after the test. An earlier setup attempt was denied because the application database account cannot create a separate schema.

TC-72 compared SHA-256 fingerprints of all 38 records across six tables before and after an application restart. The fingerprints matched exactly.

## 9. Defect Resolution

The following issues were identified and corrected during application review.

| ID | Identified Issue | Resolution | Verification |
| --- | --- | --- | --- |
| DEF-01 | Invalid operations displayed default error pages. | Introduced shared application error handling. | Custom error response checks passed. |
| DEF-02 | An account could be promoted to Admin without activation. | Added account activation validation during promotion. | Inactive promotion rejection passed. |
| DEF-03 | Approved reservations displayed limited information. | Added expandable reservation details. | Authorized detail rendering passed. |
| DEF-04 | Checkout actions appeared available before the reservation period started. | Added shared eligibility checks and explanatory messages. | Future reservation protection passed. |
| DEF-05 | Checkout availability did not clearly reflect maintenance or outstanding borrowing. | Added condition-specific checkout feedback. | Maintenance and previous borrower checks passed. |
| DEF-06 | Existing administrator roles could not be revoked. | Enabled management of other administrator accounts while protecting the acting administrator. | Promotion, demotion, activation and session checks passed. |
| DEF-07 | Incorrect separators appeared in laboratory information. | Corrected template separators. | Correction patch applied successfully. |

## 10. Verification Evidence

Automated regression tests were executed using temporary SQLite databases during development. The standalone verification scripts are not included in the final source-code submission.

The recorded results represent historical verification evidence. Independent reproduction of those automated tests requires the corresponding test utilities.

The submitted application source can be checked using:

```powershell
python -m compileall -q app config.py run.py
git diff --check
```

These commands verify Python syntax and tracked-file whitespace integrity; they do not repeat the functional regression tests.

## 11. Testing Limitations

The verification covers the documented scenarios in the local environment. The MySQL concurrency result applies to the tested simultaneous reservation scenario, not every concurrent circulation or maintenance operation. The response-time measurements are server-side Flask test-client measurements, not browser rendering, network latency or production load tests.

Full fresh-install reproduction, backup restoration and production-scale load testing are outside the recorded verification evidence. A passing test catalogue does not imply complete source-code coverage or production readiness.

## 12. Conclusion

The additional functional suite, MySQL concurrent reservation test, response-time checks and database restart comparison passed. The recorded results support the tested application workflows in the local academic environment. The test catalogue records the verification status of each scenario.
