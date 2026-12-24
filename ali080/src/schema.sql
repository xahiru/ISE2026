-- Database schema (matches docs/uml/database-design.md)
PRAGMA foreign_keys = ON;

DROP TABLE IF EXISTS audit_log;
DROP TABLE IF EXISTS bills;
DROP TABLE IF EXISTS prescriptions;
DROP TABLE IF EXISTS medical_records;
DROP TABLE IF EXISTS appointments;
DROP TABLE IF EXISTS doctors;
DROP TABLE IF EXISTS patients;
DROP TABLE IF EXISTS users;

CREATE TABLE users (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    username        TEXT NOT NULL UNIQUE,
    password_hash   TEXT NOT NULL,            -- NFR-01: never plain text
    role            TEXT NOT NULL CHECK (role IN ('admin','doctor','receptionist','patient')),
    failed_attempts INTEGER NOT NULL DEFAULT 0,
    locked_until    TEXT,                     -- ISO datetime, NULL when not locked
    is_active       INTEGER NOT NULL DEFAULT 1
);

CREATE TABLE patients (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,   -- the unique patient ID (FR-06, FR-27)
    user_id       INTEGER UNIQUE REFERENCES users(id),
    full_name     TEXT NOT NULL,
    date_of_birth TEXT,
    gender        TEXT,
    phone         TEXT,
    address       TEXT
);

CREATE TABLE doctors (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id          INTEGER UNIQUE REFERENCES users(id),
    full_name        TEXT NOT NULL,
    specialty        TEXT NOT NULL,
    consultation_fee REAL NOT NULL DEFAULT 0
);

CREATE TABLE appointments (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    patient_id INTEGER NOT NULL REFERENCES patients(id),
    doctor_id  INTEGER NOT NULL REFERENCES doctors(id),
    appt_date  TEXT NOT NULL,
    time_slot  TEXT NOT NULL,
    status     TEXT NOT NULL DEFAULT 'booked' CHECK (status IN ('booked','cancelled','completed'))
);

-- FR-10 / NFR-12: one *booked* appointment per doctor, date and time slot
CREATE UNIQUE INDEX one_booking_per_slot
    ON appointments (doctor_id, appt_date, time_slot) WHERE status = 'booked';

CREATE TABLE medical_records (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    appointment_id INTEGER REFERENCES appointments(id),
    patient_id     INTEGER NOT NULL REFERENCES patients(id),
    doctor_id      INTEGER NOT NULL REFERENCES doctors(id),
    diagnosis      TEXT NOT NULL,
    notes          TEXT,
    created_at     TEXT NOT NULL
);

CREATE TABLE prescriptions (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    record_id INTEGER NOT NULL REFERENCES medical_records(id),
    medicine  TEXT NOT NULL,
    dosage    TEXT NOT NULL,
    duration  TEXT NOT NULL
);

CREATE TABLE bills (
    id                INTEGER PRIMARY KEY AUTOINCREMENT,
    appointment_id    INTEGER NOT NULL UNIQUE REFERENCES appointments(id),   -- one bill per visit
    consultation_fee  REAL NOT NULL DEFAULT 0,
    other_charges     REAL NOT NULL DEFAULT 0,
    other_note        TEXT,
    amount            REAL NOT NULL,                                         -- fee + other charges
    status            TEXT NOT NULL DEFAULT 'unpaid' CHECK (status IN ('unpaid','paid')),
    payment_method    TEXT,
    payment_reference TEXT,
    paid_at           TEXT
);

CREATE TABLE audit_log (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id    INTEGER REFERENCES users(id),
    action     TEXT NOT NULL,
    patient_id INTEGER REFERENCES patients(id),
    timestamp  TEXT NOT NULL
);
