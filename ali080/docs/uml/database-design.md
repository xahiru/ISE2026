# Database Design (SQLite)

## Tables

### users
| Column | Type | Notes |
|---|---|---|
| id | INTEGER PK | |
| username | TEXT UNIQUE | login name |
| password_hash | TEXT | never plain text (NFR-01) |
| role | TEXT | admin / doctor / receptionist / patient |
| failed_attempts | INTEGER | for the 3-failures lock (UC-04) |
| locked_until | DATETIME | NULL if not locked |
| is_active | INTEGER | 1 = active, 0 = deactivated (FR-04) |

### patients
| Column | Type | Notes |
|---|---|---|
| id | INTEGER PK | the unique patient ID (FR-06, FR-27) |
| user_id | INTEGER FK -> users.id UNIQUE | NULL if registered by a receptionist with no account |
| full_name | TEXT | |
| date_of_birth | DATE | |
| gender | TEXT | |
| phone | TEXT | |
| address | TEXT | |

### doctors
| Column | Type | Notes |
|---|---|---|
| id | INTEGER PK | doctor ID shown to patients (FR-30) |
| user_id | INTEGER FK -> users.id UNIQUE | |
| full_name | TEXT | |
| specialty | TEXT | |
| consultation_fee | REAL | used for billing |

### appointments
| Column | Type | Notes |
|---|---|---|
| id | INTEGER PK | |
| patient_id | INTEGER FK -> patients.id | |
| doctor_id | INTEGER FK -> doctors.id | |
| appt_date | DATE | |
| time_slot | TEXT | e.g. 09:00 |
| status | TEXT | booked / cancelled / completed |

Rule: only one *booked* appointment per (doctor_id, appt_date, time_slot). This is enforced with a unique index and delivers FR-10 and NFR-12.

### medical_records
| Column | Type | Notes |
|---|---|---|
| id | INTEGER PK | |
| appointment_id | INTEGER FK -> appointments.id | |
| patient_id | INTEGER FK -> patients.id | |
| doctor_id | INTEGER FK -> doctors.id | |
| diagnosis | TEXT | |
| notes | TEXT | |
| created_at | DATETIME | |

### prescriptions
| Column | Type | Notes |
|---|---|---|
| id | INTEGER PK | |
| record_id | INTEGER FK -> medical_records.id | |
| medicine | TEXT | |
| dosage | TEXT | |
| duration | TEXT | |

### bills
| Column | Type | Notes |
|---|---|---|
| id | INTEGER PK | |
| appointment_id | INTEGER FK -> appointments.id UNIQUE | one bill per visit |
| consultation_fee | REAL | taken from the doctor's fee |
| other_charges | REAL | extra charges entered by the receptionist |
| other_note | TEXT | what the other charges are for |
| amount | REAL | consultation fee plus other charges |
| status | TEXT | unpaid / paid |
| payment_method | TEXT | cash / card |
| payment_reference | TEXT | reference from the payment service |
| paid_at | DATETIME | NULL until paid |

### audit_log
| Column | Type | Notes |
|---|---|---|
| id | INTEGER PK | |
| user_id | INTEGER FK -> users.id | who did it |
| action | TEXT | e.g. VIEW_RECORD, EDIT_RECORD |
| patient_id | INTEGER FK -> patients.id | whose data |
| timestamp | DATETIME | FR-24 |

## Relationships
- One user has one patient profile or one doctor profile (depending on role).
- One patient has many appointments; one doctor has many appointments.
- One appointment has at most one medical record and one bill.
- One medical record has many prescriptions.

## Access rule (FR-33)
Every patient query filters by the logged-in patient's own `patient_id`, so a patient can never open another patient's data, even by changing the URL.