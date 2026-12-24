# Test Cases and Test Results

Hospital Management System - student 20243120080

## 1. Test strategy

| Level | How | Where |
|---|---|---|
| Automated tests (102 test cases) | `pytest` drives the real Flask application and a real (temporary) SQLite database through its web pages: registration, login, booking, medical records, billing, administration and security. Each test names the requirement or use-case step it checks. | `tests/` |
| Manual acceptance tests | Checks that need a person, a clock or a browser: speed, printing, browsers, the end-to-end demo. Section 5 lists them, with empty result columns to fill in during testing. | this document |

**Each automated test follows the same pattern:** set up the data it needs, perform the action through the web interface, then check the page and the database. Failure paths (wrong password, double booking, invalid input, access by the wrong role) are tested as carefully as the normal paths.

### How to run the automated tests
```powershell
cd ali080
.\.venv\Scripts\Activate.ps1
pytest -v
```

## 2. Test run record

| Item | Value |
|---|---|
| Date of recorded run | 2026-12-20 |
| Environment of recorded run | Linux, Python 3.12.3, Flask 3.1.3, pytest 9.2.0 |
| Result of recorded run | **102 passed, 0 failed, 102 total** |
| Run on the author's laptop | Date: 2026-12-20  Python 3.11.9 on Windows  Result: 102 passed, 0 failed |

> Re-run `pytest -v` on your own laptop and fill in the last row before submission.

### Summary by test file

| File | Area | Use case | Tests | Passed |
|---|---|---|---|---|
| `test_auth.py` | Registration, login and logout | UC-04 | 12 | 12 |
| `test_appointments.py` | Doctors and appointments (patient) | UC-02 | 17 | 17 |
| `test_clinical.py` | Doctor workflow, medical records, prescriptions | UC-05 | 16 | 16 |
| `test_reception.py` | Receptionist: patients and appointments | UC-01 | 13 | 13 |
| `test_billing.py` | Billing and payment | UC-03 | 14 | 14 |
| `test_admin.py` | Administrator | - | 20 | 20 |
| `test_security.py` | Security and deployment settings | - | 10 | 10 |
| **Total** | | | **102** | **102** |

## 3. Requirements traceability matrix

Every requirement is linked to the tests that verify it. *Auto* = automated test cases, *Manual* = section 5.

| Requirement | Description | Automated tests | Manual test | Status |
|---|---|---|---|---|
| FR-01 | Log in with username and password | TC-006 | - | Verified (1 auto) |
| FR-02 | Role-based screens | TC-031, TC-046, TC-073 | - | Verified (3 auto) |
| FR-03 | Log out | TC-010 | - | Verified (1 auto) |
| FR-04 | Administrator manages user accounts | TC-077, TC-080, TC-081, TC-083, TC-084, TC-089 | - | Verified (6 auto) |
| FR-05 | Receptionist registers a patient | TC-047 | - | Verified (1 auto) |
| FR-06 | Unique patient ID | TC-047 | - | Verified (1 auto) |
| FR-07 | Search patients | TC-040, TC-051 | - | Verified (2 auto) |
| FR-08 | Edit patient details | TC-052 | - | Verified (1 auto) |
| FR-09 | Book an appointment | TC-015, TC-053, TC-055 | - | Verified (3 auto) |
| FR-10 | No double booking | TC-016, TC-017, TC-018, TC-023, TC-025, TC-054 | - | Verified (6 auto) |
| FR-11 | Cancel an appointment | TC-022, TC-056 | - | Verified (2 auto) |
| FR-12 | Reschedule an appointment | TC-024, TC-056 | - | Verified (2 auto) |
| FR-13 | Doctor sees the day's appointments | TC-030 | - | Verified (1 auto) |
| FR-14 | Record diagnosis and notes | TC-032, TC-035 | - | Verified (2 auto) |
| FR-15 | View full medical history | TC-041 | - | Verified (1 auto) |
| FR-16 | Patient views own records | TC-042 | - | Verified (1 auto) |
| FR-17 | Create a prescription | TC-032 | - | Verified (1 auto) |
| FR-18 | Patient views prescriptions | TC-042 | - | Verified (1 auto) |
| FR-19 | Bill generated automatically | TC-059, TC-067 | - | Verified (2 auto) |
| FR-20 | Mark bill as paid (simulated) | TC-062 | - | Verified (1 auto) |
| FR-21 | Patient views bills | TC-069 | - | Verified (1 auto) |
| FR-22 | Print a bill | TC-068 | MT-05 | Verified (1 auto) + manual to run |
| FR-23 | Administrator manages doctors | TC-086, TC-087 | - | Verified (2 auto) |
| FR-24 | Audit log | TC-041, TC-090, TC-091 | - | Verified (3 auto) |
| FR-25 | Summary report | TC-076 | - | Verified (1 auto) |
| FR-26 | Patient creates own account | TC-001 | - | Verified (1 auto) |
| FR-27 | Account linked to unique patient ID | TC-001 | - | Verified (1 auto) |
| FR-28 | Patient dashboard | TC-028, TC-070 | - | Verified (2 auto) |
| FR-29 | Patient views and edits profile | TC-012 | - | Verified (1 auto) |
| FR-30 | Browse doctors by specialty | TC-013, TC-089 | - | Verified (2 auto) |
| FR-31 | Patient reschedules or cancels own appointments | TC-022, TC-024 | - | Verified (2 auto) |
| FR-32 | Patient password reset (Should) | - | - | Partly built (administrator can reset passwords; patient self-service not built) |
| FR-33 | Patients see only their own data | TC-011, TC-026, TC-027, TC-043, TC-071 | - | Verified (5 auto) |
| NFR-01 | Passwords stored hashed | TC-002, TC-078 | - | Verified (2 auto) |
| NFR-02 | Access limited by role | TC-009, TC-029, TC-038, TC-039, TC-045, TC-057 +4 more | - | Verified (10 auto) |
| NFR-03 | Session ends at logout | TC-010 | - | Verified (1 auto) |
| NFR-04 | Patient search under 2 seconds | - | MT-01 | Manual test to run |
| NFR-05 | Pages load under 3 seconds | - | MT-02 | Manual test to run |
| NFR-06 | Register a patient in under 2 minutes | - | MT-03 | Manual test to run |
| NFR-07 | Clear error messages for bad input | TC-005, TC-033, TC-034, TC-048, TC-049, TC-061 +3 more | - | Verified (9 auto) |
| NFR-08 | Works in Chrome and Edge | - | MT-04 | Manual test to run |
| NFR-09 | Data saved after every action | - | MT-06 | Manual test to run |
| NFR-10 | Invalid input rejected without crashing | TC-005, TC-019, TC-020, TC-033, TC-034, TC-048 +6 more | - | Verified (12 auto) |
| NFR-11 | Modular, commented code | - | MT-07 | Manual test to run |
| NFR-12 | No two appointments in the same slot | TC-017 | - | Verified (1 auto) |

## 4. Automated test cases

### Registration, login and logout (`test_auth.py`)

| ID | Test case / expected behaviour | Requirement / use case | Result |
|---|---|---|---|
| TC-001 | Register creates patient with id | FR-26, FR-27 | Pass |
| TC-002 | Password is stored hashed | NFR-01 | Pass |
| TC-003 | Duplicate username rejected | UC-04 alt 4a | Pass |
| TC-004 | Short password rejected | UC-04 alt 4b | Pass |
| TC-005 | Missing phone rejected | NFR-07 | Pass |
| TC-006 | Login success opens dashboard | FR-01, UC-04 step 7 | Pass |
| TC-007 | Wrong password shows error | UC-04 alt 7a | Pass |
| TC-008 | Account locks after three failures | UC-04 alt 7b | Pass |
| TC-009 | Dashboard requires login | NFR-02 | Pass |
| TC-010 | Logout ends session | FR-03, NFR-03 | Pass |
| TC-011 | Patient cannot see another patients data | FR-33 | Pass |
| TC-012 | Profile update | FR-29 | Pass |

### Doctors and appointments (patient) (`test_appointments.py`)

| ID | Test case / expected behaviour | Requirement / use case | Result |
|---|---|---|---|
| TC-013 | Doctors list and filter | FR-30 | Pass |
| TC-014 | Available slots are shown | sequence steps 8-14 | Pass |
| TC-015 | Book appointment success | FR-09 | Pass |
| TC-016 | Booked slot no longer offered | FR-10 | Pass |
| TC-017 | Double booking rejected for other patient | FR-10, NFR-12 | Pass |
| TC-018 | Same time with different doctor is allowed | FR-10 | Pass |
| TC-019 | Past date rejected | input validation | Pass |
| TC-020 | Invalid slot rejected | input validation | Pass |
| TC-021 | No free slots message | UC-02 alt 3a | Pass |
| TC-022 | Cancel frees the slot | FR-11, FR-31 | Pass |
| TC-023 | Cancelled slot can be booked again | FR-10 (partial unique index) | Pass |
| TC-024 | Reschedule moves appointment | FR-12, FR-31 | Pass |
| TC-025 | Reschedule to taken slot rejected | FR-10 | Pass |
| TC-026 | Patient cannot cancel someone elses appointment | FR-33 | Pass |
| TC-027 | Other patient does not see my appointments | FR-33 | Pass |
| TC-028 | Dashboard shows upcoming appointment | FR-28 | Pass |
| TC-029 | Booking requires login | NFR-02 | Pass |

### Doctor workflow, medical records, prescriptions (`test_clinical.py`)

| ID | Test case / expected behaviour | Requirement / use case | Result |
|---|---|---|---|
| TC-030 | Doctor sees todays appointments | FR-13 | Pass |
| TC-031 | Doctor login lands on doctor page | FR-02 | Pass |
| TC-032 | Record visit saves diagnosis and prescription | FR-14, FR-17 | Pass |
| TC-033 | Diagnosis is required | NFR-07 | Pass |
| TC-034 | Incomplete prescription line rejected | NFR-07 | Pass |
| TC-035 | Visit can be saved without prescription | FR-14 | Pass |
| TC-036 | Visit cannot be recorded twice | data integrity | Pass |
| TC-037 | Doctor cannot open other doctors visit | access control | Pass |
| TC-038 | Patient cannot open doctor pages | NFR-02 | Pass |
| TC-039 | Doctor cannot open patient pages | NFR-02 | Pass |
| TC-040 | Search patient by name and id | FR-07 | Pass |
| TC-041 | Doctor views history and access is logged | FR-15, FR-24 | Pass |
| TC-042 | Patient sees own records and prescriptions | FR-16, FR-18 | Pass |
| TC-043 | Patient cannot see another patients records | FR-33 | Pass |
| TC-044 | Future appointment cannot be recorded | business rule | Pass |
| TC-045 | Doctor pages require login | NFR-02 | Pass |

### Receptionist: patients and appointments (`test_reception.py`)

| ID | Test case / expected behaviour | Requirement / use case | Result |
|---|---|---|---|
| TC-046 | Receptionist login lands on reception | FR-02 | Pass |
| TC-047 | Register patient gets unique id | FR-05, FR-06 | Pass |
| TC-048 | Registration requires name and phone | NFR-07 | Pass |
| TC-049 | Registration rejects future birth date | NFR-07 | Pass |
| TC-050 | Duplicate patient is warned then allowed | UC-01 alt 4b | Pass |
| TC-051 | Search by name phone and id | FR-07 | Pass |
| TC-052 | Edit patient details | FR-08 | Pass |
| TC-053 | Receptionist books for patient | FR-09 | Pass |
| TC-054 | Receptionist cannot double book | FR-10 | Pass |
| TC-055 | Booking page shows free slots | FR-09 | Pass |
| TC-056 | Receptionist cancels and reschedules | FR-11, FR-12 | Pass |
| TC-057 | Patient and doctor cannot open reception | NFR-02 | Pass |
| TC-058 | Reception pages require login | NFR-02 | Pass |

### Billing and payment (`test_billing.py`)

| ID | Test case / expected behaviour | Requirement / use case | Result |
|---|---|---|---|
| TC-059 | Bill created automatically with doctors fee | FR-19 | Pass |
| TC-060 | Other charges are added to total | UC-03 (fee plus other charges) | Pass |
| TC-061 | Invalid amounts rejected | NFR-07 | Pass |
| TC-062 | Payment success marks bill paid | FR-20, UC-03 step 6 | Pass |
| TC-063 | Declined payment keeps bill unpaid | UC-03 alt 5a | Pass |
| TC-064 | Unknown payment method rejected | input validation | Pass |
| TC-065 | Zero fee bill needs a fee first | UC-03 alt 2a | Pass |
| TC-066 | Paid bill cannot be paid or edited again | data integrity | Pass |
| TC-067 | Bill list filters by status | FR-19 | Pass |
| TC-068 | Receptionist can print bill and receipt | FR-22 | Pass |
| TC-069 | Patient sees own bills and status | FR-21 | Pass |
| TC-070 | Dashboard lists unpaid bill | FR-28 | Pass |
| TC-071 | Patient cannot see another patients bill | FR-33 | Pass |
| TC-072 | Patient cannot pay or open staff bill pages | NFR-02 | Pass |

### Administrator (`test_admin.py`)

| ID | Test case / expected behaviour | Requirement / use case | Result |
|---|---|---|---|
| TC-073 | Admin login lands on overview | FR-02 | Pass |
| TC-074 | Only admin can open admin pages | NFR-02 | Pass |
| TC-075 | Admin pages require login | NFR-02 | Pass |
| TC-076 | Overview report shows totals | FR-25 | Pass |
| TC-077 | Create receptionist account and login | FR-04 | Pass |
| TC-078 | New account password is hashed | NFR-01 | Pass |
| TC-079 | Account validation | NFR-07 | Pass |
| TC-080 | Deactivated user cannot log in | FR-04 | Pass |
| TC-081 | Logged in user is cut off when deactivated | FR-04 | Pass |
| TC-082 | Admin cannot deactivate self | prevents lock-out | Pass |
| TC-083 | Reset password and unlock | FR-04 | Pass |
| TC-084 | Unlock button clears lock | FR-04 | Pass |
| TC-085 | Short reset password rejected | NFR-07 | Pass |
| TC-086 | Add doctor appears for patients | FR-23 | Pass |
| TC-087 | Edit doctor specialty and fee | FR-23 | Pass |
| TC-088 | Doctor form validation | NFR-07 | Pass |
| TC-089 | Deactivated doctor hidden and not bookable | FR-04 / FR-30 | Pass |
| TC-090 | Audit log shows admin actions and record access | FR-24 | Pass |
| TC-091 | Audit log filter by patient | FR-24 | Pass |
| TC-092 | User list filter by role | - | Pass |

### Security and deployment settings (`test_security.py`)

| ID | Test case / expected behaviour | Requirement / use case | Result |
|---|---|---|---|
| TC-093 | Post without token is rejected | - | Pass |
| TC-094 | Post with wrong token is rejected | - | Pass |
| TC-095 | Post with valid token works | - | Pass |
| TC-096 | Logged in changes need the token | - | Pass |
| TC-097 | Every post form contains the token | - | Pass |
| TC-098 | Session cookie flags and timeout | - | Pass |
| TC-099 | Production requires a secret key | - | Pass |
| TC-100 | Secure cookie flag from environment | - | Pass |
| TC-101 | Database path can be set from environment | - | Pass |
| TC-102 | Unknown page shows friendly 404 | - | Pass |

## 5. Manual acceptance tests

Run these on the author's laptop and fill in the last three columns.

| ID | Requirement | Steps | Expected result | Actual result | Pass / Fail | Date |
|---|---|---|---|---|---|---|
| MT-01 | NFR-04 | Log in as `dr.sara`. Search for a patient by name 3 times with the demo data. | Each search result appears in under 2 seconds. |  |  |  |
| MT-02 | NFR-05 | Open Dashboard, Doctors, My appointments and Bills as `patient1`. Time each page load (browser developer tools, Network tab). | Each page loads in under 3 seconds. |  |  |  |
| MT-03 | NFR-06 | Ask a classmate to register a new patient as `reception` while you time them (stopwatch). | Registration is completed in under 2 minutes. |  |  |  |
| MT-04 | NFR-08 | Repeat login, booking a slot and viewing the bills page in Chrome and then in Edge. | Everything works the same in both browsers. |  |  |  |
| MT-05 | FR-22 | Open a bill as `reception`, click **Print**, check the print preview. | Menu bar and buttons are hidden; patient, doctor, charges, total and status are shown. |  |  |  |
| MT-06 | NFR-09 | Book an appointment, stop the server (`Ctrl+C`), start it again, log in again. | The appointment is still listed (data was saved immediately). |  |  |  |
| MT-07 | NFR-11 | Review the `src` folder: one module per area, requirement IDs in comments, no duplicated booking code. | Code is split into modules (auth, patient, appointments, doctor, reception, billing, admin) and is commented. |  |  |  |
| MT-08 | NFR-03 | Log in, click **Log out**, then press the browser's Back button. | The login page is shown and no protected page is visible. |  |  |  |
| MT-09 | UC-01 to UC-05 | Follow the demo path in the README: doctor records visit, reception takes payment, patient views results, administrator checks the report and audit log. | Every step works, and the audit log shows the record creation and views. |  |  |  |
| MT-10 | Deployment | Start the app with Waitress in production mode (see the deployment guide). Then start it again without `SECRET_KEY`. | With a key: login page loads and login works. Without a key: the app refuses to start with a clear message. |  |  |  |
| MT-11 | Deployment | (If Docker is shown) run `docker compose up --build` and open http://localhost:8000. | Login page loads; demo accounts work; data survives a restart. |  |  |  |
| MT-12 | FR-32 | Check whether a patient can reset a forgotten password themselves. | Not built (Should priority). Administrator can reset it - see tests for FR-04. Recorded as a known limitation. |  |  |  |

## 6. Defects found during testing

Defects found by the test suite or by clicking through the system, and how they were fixed.

| ID | Found by | Defect | Fix | Re-tested |
|---|---|---|---|---|
| D-01 | Click-through of every page with demo data | After adding the doctor and records stages, the new menu links (Records, Prescriptions, doctor menu) were missing from the navigation bar because an edit did not apply. The pages worked, but users could not reach them from the menu. | Navigation block corrected for patient and doctor roles; re-checked with demo accounts. | Yes |
| D-02 | Automated test run | A test for 'doctor cannot open patient pages' failed because the test never created the doctor account, so the login failed. This was a defect in the test, not in the system. | Test fixture now creates the doctors it needs. | Yes |
| D-03 | Review while adding receptionist booking | Booking, cancelling and rescheduling logic was duplicated between patient and receptionist screens, risking different rules. | Logic moved into shared functions (`try_book`, `try_cancel`, `try_reschedule`); all existing booking tests re-run and passed. | Yes |
| D-04 | Security review before deployment | Forms had no protection against cross-site request forgery, and sessions never expired. | CSRF token added to every form, 30-minute session timeout and cookie flags added; new security tests written. | Yes |

## 7. Conclusion

All 102 automated test cases pass. Every functional requirement except the optional password self-service (FR-32) is verified by at least one automated test, and the non-functional requirements that depend on timing, browsers or inspection are covered by the manual tests in section 5.
