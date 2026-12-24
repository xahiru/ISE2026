# Functional Requirements

Priority: **M** = Must, **S** = Should, **C** = Could

## 1. Authentication and Access Control
| ID | Requirement | Role | Priority |
|---|---|---|---|
| FR-01 | The system shall let users log in with a username and password. | All | M |
| FR-02 | The system shall show each user only the screens allowed for their role. | All | M |
| FR-03 | The system shall let users log out. | All | M |
| FR-04 | The system shall let the administrator create, edit, and deactivate user accounts. | Admin | M |

## 2. Patient Management
| ID | Requirement | Role | Priority |
|---|---|---|---|
| FR-05 | The system shall let a receptionist register a new patient (name, age, gender, phone, address). | Receptionist | M |
| FR-06 | The system shall assign each patient a unique patient ID. | System | M |
| FR-07 | The system shall let staff search patients by name or ID. | Receptionist, Doctor | M |
| FR-08 | The system shall let a receptionist edit patient details. | Receptionist | S |

## 3. Appointment Management
| ID | Requirement | Role | Priority |
|---|---|---|---|
| FR-09 | The system shall let a receptionist or patient book an appointment with a doctor for a date and time slot. | Receptionist, Patient | M |
| FR-10 | The system shall prevent two appointments for the same doctor at the same time slot. | System | M |
| FR-11 | The system shall let a user cancel an appointment. | Receptionist, Patient | M |
| FR-12 | The system shall let a user reschedule an appointment. | Receptionist, Patient | M |
| FR-13 | The system shall let a doctor view their appointments for the day. | Doctor | M |

## 4. Medical Records
| ID | Requirement | Role | Priority |
|---|---|---|---|
| FR-14 | The system shall let a doctor record a diagnosis and notes for a visit. | Doctor | M |
| FR-15 | The system shall let a doctor view a patient's full medical history. | Doctor | M |
| FR-16 | The system shall let a patient view their own medical records (read-only). | Patient | M |

## 5. Prescriptions
| ID | Requirement | Role | Priority |
|---|---|---|---|
| FR-17 | The system shall let a doctor create a prescription (medicine, dosage, duration) linked to a visit. | Doctor | M |
| FR-18 | The system shall let a patient view their prescriptions. | Patient | M |

## 6. Billing
| ID | Requirement | Role | Priority |
|---|---|---|---|
| FR-19 | The system shall generate a bill automatically for a visit (consultation fee plus other charges). | System | M |
| FR-20 | The system shall let a receptionist mark a bill as paid (simulated payment). | Receptionist | M |
| FR-21 | The system shall let a patient view their bills and payment status. | Patient | S |
| FR-22 | The system shall let staff print a bill. | Receptionist | C |

## 7. Administration and Audit
| ID | Requirement | Role | Priority |
|---|---|---|---|
| FR-23 | The system shall let the administrator manage doctors (add, edit, set specialty). | Admin | M |
| FR-24 | The system shall record who accessed or changed patient records and when. | System | S |
| FR-25 | The system shall let the administrator view a simple summary report (patients, appointments, revenue). | Admin | C |

## 8. Patient Portal
| ID | Requirement | Role | Priority |
|---|---|---|---|
| FR-26 | The system shall let a new patient create their own account (name, email/username, password, phone). | Patient | M |
| FR-27 | The system shall link each patient account to a unique patient ID. | System | M |
| FR-28 | The system shall show a patient dashboard with upcoming appointments, recent prescriptions and unpaid bills. | Patient | M |
| FR-29 | The system shall let a patient view and edit their own profile (contact details). | Patient | M |
| FR-30 | The system shall let a patient browse doctors by specialty, showing each doctor's ID and available time slots. | Patient | M |
| FR-31 | The system shall let a patient reschedule or cancel their own appointments. | Patient | M |
| FR-32 | The system shall let a patient reset a forgotten password. | Patient | S |
| FR-33 | The system shall prevent a patient from viewing any other patient's data. | System | M |