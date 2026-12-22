-- Hospital Management System (MediCare HMS) database schema
-- SQLite 3

PRAGMA foreign_keys = ON;

CREATE TABLE users (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    username      TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    role          TEXT NOT NULL CHECK (role IN ('admin', 'doctor', 'receptionist', 'patient')),
    full_name     TEXT NOT NULL,
    email         TEXT,
    phone         TEXT,
    is_active     INTEGER NOT NULL DEFAULT 1,
    created_at    TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
);

CREATE TABLE departments (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    name        TEXT NOT NULL UNIQUE,
    description TEXT
);

CREATE TABLE doctors (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id          INTEGER NOT NULL UNIQUE REFERENCES users (id) ON DELETE CASCADE,
    department_id    INTEGER NOT NULL REFERENCES departments (id),
    specialization   TEXT,
    consultation_fee REAL NOT NULL DEFAULT 50.0,
    room             TEXT
);

CREATE TABLE patients (
    id                 INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id            INTEGER UNIQUE REFERENCES users (id) ON DELETE SET NULL,
    patient_code       TEXT NOT NULL UNIQUE,
    full_name          TEXT NOT NULL,
    date_of_birth      TEXT,
    gender             TEXT CHECK (gender IN ('Male', 'Female', 'Other')),
    blood_group        TEXT,
    phone              TEXT,
    address            TEXT,
    emergency_contact  TEXT,
    registered_at      TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
);

CREATE TABLE medicines (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    name       TEXT NOT NULL UNIQUE,
    unit       TEXT NOT NULL DEFAULT 'tablet',
    unit_price REAL NOT NULL DEFAULT 0,
    stock      INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE appointments (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    patient_id       INTEGER NOT NULL REFERENCES patients (id) ON DELETE CASCADE,
    doctor_id        INTEGER NOT NULL REFERENCES doctors (id),
    appointment_date TEXT NOT NULL,
    time_slot        TEXT NOT NULL,
    reason           TEXT,
    status           TEXT NOT NULL DEFAULT 'Booked'
                     CHECK (status IN ('Booked', 'Checked-In', 'Completed', 'Cancelled')),
    created_by       TEXT NOT NULL DEFAULT 'patient',
    created_at       TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
);

-- One live appointment per doctor / date / slot. Cancelled rows free the slot again.
CREATE UNIQUE INDEX ux_appointment_slot
    ON appointments (doctor_id, appointment_date, time_slot)
    WHERE status IN ('Booked', 'Checked-In', 'Completed');

CREATE TABLE medical_records (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    appointment_id INTEGER NOT NULL UNIQUE REFERENCES appointments (id) ON DELETE CASCADE,
    patient_id     INTEGER NOT NULL REFERENCES patients (id) ON DELETE CASCADE,
    doctor_id      INTEGER NOT NULL REFERENCES doctors (id),
    visit_date     TEXT NOT NULL,
    diagnosis      TEXT NOT NULL,
    notes          TEXT,
    follow_up_date TEXT,
    created_at     TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
);

CREATE TABLE prescriptions (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    record_id    INTEGER NOT NULL UNIQUE REFERENCES medical_records (id) ON DELETE CASCADE,
    instructions TEXT,
    created_at   TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
);

CREATE TABLE prescription_items (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    prescription_id INTEGER NOT NULL REFERENCES prescriptions (id) ON DELETE CASCADE,
    medicine_id     INTEGER NOT NULL REFERENCES medicines (id),
    dosage          TEXT NOT NULL,
    frequency       TEXT NOT NULL,
    duration_days   INTEGER NOT NULL DEFAULT 1,
    quantity        INTEGER NOT NULL DEFAULT 1
);

CREATE TABLE bills (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    patient_id     INTEGER NOT NULL REFERENCES patients (id) ON DELETE CASCADE,
    appointment_id INTEGER UNIQUE REFERENCES appointments (id) ON DELETE SET NULL,
    consultation_fee REAL NOT NULL DEFAULT 0,
    medicine_total REAL NOT NULL DEFAULT 0,
    total_amount   REAL NOT NULL DEFAULT 0,
    status         TEXT NOT NULL DEFAULT 'Unpaid' CHECK (status IN ('Unpaid', 'Paid')),
    issued_at      TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
    paid_at        TEXT,
    paid_by        TEXT
);

CREATE TABLE bill_items (
    id       INTEGER PRIMARY KEY AUTOINCREMENT,
    bill_id  INTEGER NOT NULL REFERENCES bills (id) ON DELETE CASCADE,
    description TEXT NOT NULL,
    amount   REAL NOT NULL DEFAULT 0
);

CREATE TABLE notifications (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id    INTEGER NOT NULL REFERENCES users (id) ON DELETE CASCADE,
    message    TEXT NOT NULL,
    is_read    INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
);

CREATE INDEX ix_appointments_date ON appointments (appointment_date, status);
CREATE INDEX ix_records_patient ON medical_records (patient_id);
CREATE INDEX ix_bills_patient ON bills (patient_id, status);
