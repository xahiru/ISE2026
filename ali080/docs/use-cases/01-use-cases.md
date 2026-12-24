# Use Cases and User Stories

## 1. System Actors
| Actor | Description |
|---|---|
| Patient | Books appointments, views own records, prescriptions and bills |
| Receptionist | Registers patients, manages appointments, records payments |
| Doctor | Views history, records diagnoses, writes prescriptions |
| Administrator | Manages users and doctors, views reports |
| Payment Service (external, simulated) | Confirms a payment |

## 2. Use Case Diagram
See `use-case-diagram.png` in this folder.

Use cases: Login, Register Patient Account, View Dashboard, Edit Profile, Browse Doctors, Register Patient (by receptionist), Search Patient, Book Appointment, Reschedule/Cancel Appointment, Record Diagnosis, Write Prescription, View Medical History, View Prescriptions, Generate Bill, Pay Bill, View Bills, Manage Users, Manage Doctors.

## 3. Detailed Use Cases

### UC-01 Register Patient
- **Description:** A receptionist adds a new patient to the system.
- **Actors:** Receptionist
- **Related requirements:** FR-05, FR-06
- **Preconditions:** Receptionist is logged in.
- **Main success scenario:**
  1. Receptionist selects "Register Patient".
  2. System shows the registration form.
  3. Receptionist enters name, age, gender, phone and address.
  4. System validates the data.
  5. System generates a unique patient ID and saves the record.
  6. System shows a confirmation with the patient ID.
- **Alternative / exception flows:**
  - 4a. Required field missing or invalid: system shows an error and the receptionist corrects it.
  - 4b. Patient already exists (same name and phone): system warns and offers to open the existing record.
- **Postconditions:** The patient record is saved and searchable.

### UC-02 Book Appointment
- **Description:** A patient or receptionist books a time slot with a doctor.
- **Actors:** Receptionist, Patient
- **Related requirements:** FR-09, FR-10, FR-11
- **Preconditions:** User is logged in; the patient is registered.
- **Main success scenario:**
  1. User selects "Book Appointment".
  2. User chooses a doctor and a date.
  3. System shows the available time slots.
  4. User selects a slot and confirms.
  5. System checks the slot is still free.
  6. System saves the appointment and shows a confirmation.
- **Alternative / exception flows:**
  - 3a. No free slots: system suggests another date.
  - 5a. Slot taken meanwhile: system shows an error and returns to step 3.
- **Postconditions:** The appointment is saved and appears in the doctor's schedule.

### UC-03 Generate and Pay Bill
- **Description:** The system creates a bill for a visit, and the receptionist records payment.
- **Actors:** Receptionist, Payment Service (simulated)
- **Related requirements:** FR-19, FR-20
- **Preconditions:** The visit is completed; the receptionist is logged in.
- **Main success scenario:**
  1. Receptionist opens the patient's completed visit.
  2. System calculates the bill (consultation fee plus other charges).
  3. Receptionist reviews the bill and selects "Pay".
  4. System sends the payment to the simulated payment service.
  5. Payment service confirms success.
  6. System marks the bill as paid and shows a receipt.
- **Alternative / exception flows:**
  - 5a. Payment fails: system shows the error, and the bill stays unpaid.
  - 2a. Visit has no charges entered: system asks for the consultation fee first.
- **Postconditions:** The bill status is "Paid" and a receipt is available.

### UC-04 Patient Registers and Logs In
- **Description:** A new patient creates an account and logs in to the patient portal.
- **Actors:** Patient
- **Related requirements:** FR-01, FR-26, FR-27, FR-33
- **Preconditions:** The patient has no account yet.
- **Main success scenario:**
  1. Patient opens the system and selects "Register".
  2. System shows the registration form.
  3. Patient enters name, username, password, phone and date of birth.
  4. System validates the data and checks the username is unique.
  5. System creates the account and a unique patient ID.
  6. Patient returns to the login page and enters username and password.
  7. System verifies the credentials and opens the patient dashboard.
- **Alternative / exception flows:**
  - 4a. Username already taken: system shows an error and asks for another.
  - 4b. Weak or missing password: system shows what is required.
  - 7a. Wrong username or password: system shows "Invalid login" and allows a retry.
  - 7b. Three failed attempts: system temporarily locks the login for a few minutes.
- **Postconditions:** The patient is logged in and sees only their own data.

### UC-05 View Patient Dashboard
- **Description:** A logged-in patient sees a summary of their care.
- **Actors:** Patient
- **Related requirements:** FR-28, FR-29, FR-30, FR-31, FR-33
- **Preconditions:** Patient is logged in.
- **Main success scenario:**
  1. Patient opens the dashboard.
  2. System loads the patient's upcoming appointments, recent prescriptions and unpaid bills.
  3. System displays them with links to book, reschedule, cancel, or view details.
  4. Patient selects an item to open more detail.
- **Alternative / exception flows:**
  - 2a. No data yet: system shows "No upcoming appointments" with a Book Appointment button.
  - 2b. Session expired: system redirects to the login page.
- **Postconditions:** No data is changed, and only the patient's own records were shown.

## 4. User Stories
| ID | User story | Acceptance criteria |
|---|---|---|
| US-01 | As a receptionist, I want to register a new patient quickly so that queues stay short. | Form saves with only required fields; a unique ID is shown; takes under 2 minutes. |
| US-02 | As a patient, I want to book an appointment online so that I don't need to queue. | Only free slots are shown; I receive a confirmation; double-booking is rejected. |
| US-03 | As a doctor, I want to see a patient's medical history so that I can diagnose accurately. | History is listed newest first; only visible to doctors. |
| US-04 | As a doctor, I want to write a prescription so that the patient has clear instructions. | Includes medicine, dosage and duration; linked to the visit. |
| US-05 | As a patient, I want to view my bills so that I know what I owe. | Shows amount and paid/unpaid status; only my bills are visible. |
| US-06 | As an administrator, I want to manage user accounts so that only authorised people have access. | I can create, edit and deactivate accounts. |
| US-07 | As a new patient, I want to create my own account so that I can use the system without visiting the hospital. | Registration works with valid data; duplicate usernames are rejected; I get a unique patient ID. |
| US-08 | As a patient, I want a dashboard so that I can see my appointments, prescriptions and bills at a glance. | Shows only my data; lists upcoming appointments and unpaid bills. |
| US-09 | As a patient, I want to browse doctors by specialty so that I can pick the right one. | Doctors show specialty, ID and free slots. |
| US-10 | As a patient, I want to reschedule or cancel my appointment so that I can change plans. | Slot is freed after cancelling; confirmation is shown. |
| US-11 | As a patient, I want to be sure nobody else can see my records so that my privacy is protected. | Other patients' data cannot be opened, even by changing the web address. |