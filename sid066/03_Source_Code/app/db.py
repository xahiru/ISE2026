"""Database access helpers and demo data seeding."""
import os
import sqlite3
from datetime import date, timedelta

import click
from flask import current_app, g
from werkzeug.security import generate_password_hash

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SCHEMA_PATH = os.path.join(BASE_DIR, "schema.sql")


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(
            current_app.config["DATABASE"],
            detect_types=sqlite3.PARSE_DECLTYPES,
        )
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


def close_db(e=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    """Create all tables from schema.sql (drops the old file content)."""
    db = get_db()
    with open(SCHEMA_PATH, "r", encoding="utf-8") as fh:
        db.executescript(fh.read())
    db.commit()


def new_db():
    """Delete the database file, rebuild the schema and load demo data."""
    path = current_app.config["DATABASE"]
    if os.path.exists(path):
        os.remove(path)
    db = sqlite3.connect(path)
    db.row_factory = sqlite3.Row
    with open(SCHEMA_PATH, "r", encoding="utf-8") as fh:
        db.executescript(fh.read())
    seed(db)
    db.commit()
    db.close()


def add_user(db, username, password, role, full_name, email="", phone=""):
    cur = db.execute(
        "INSERT INTO users (username, password_hash, role, full_name, email, phone)"
        " VALUES (?, ?, ?, ?, ?, ?)",
        (username, generate_password_hash(password), role, full_name, email, phone),
    )
    return cur.lastrowid


def seed(db):
    """Insert demo users, departments, doctors, patients, medicines and visits."""
    today = date.today()
    iso = lambda d: d.isoformat()

    # ---------- departments ----------
    departments = [
        ("General Medicine", "First point of contact for common illnesses"),
        ("Cardiology", "Heart and blood vessel conditions"),
        ("Pediatrics", "Medical care for children under 16"),
        ("Orthopaedics", "Bones, joints and sports injuries"),
        ("Dermatology", "Skin, hair and nail conditions"),
        ("ENT", "Ear, nose and throat conditions"),
    ]
    db.executemany("INSERT INTO departments (name, description) VALUES (?, ?)", departments)

    # ---------- staff ----------
    add_user(db, "admin", "admin123", "admin", "Hospital Administrator", "admin@medicare.local", "13800000001")
    add_user(db, "reception1", "recep123", "receptionist", "Zhang Wei", "reception@medicare.local", "13800000002")

    doctor_rows = [
        ("dr.ali", "doctor123", "Dr. Ali Hassan", "Cardiology", "Interventional cardiologist", 120.0, "C-201"),
        ("dr.mei", "doctor123", "Dr. Mei Ling", "General Medicine", "Internal medicine", 60.0, "A-105"),
        ("dr.omar", "doctor123", "Dr. Omar Farouk", "Pediatrics", "Paediatrician", 80.0, "B-302"),
        ("dr.priya", "doctor123", "Dr. Priya Nair", "Dermatology", "Dermatologist", 70.0, "D-110"),
        ("dr.liang", "doctor123", "Dr. Liang Bo", "Orthopaedics", "Orthopaedic surgeon", 100.0, "B-205"),
    ]
    dept_id = {r["name"]: r["id"] for r in db.execute("SELECT id, name FROM departments")}
    for username, pwd, name, dept, spec, fee, room in doctor_rows:
        uid = add_user(db, username, pwd, "doctor", name, f"{username}@medicare.local", "13900000000")
        db.execute(
            "INSERT INTO doctors (user_id, department_id, specialization, consultation_fee, room)"
            " VALUES (?, ?, ?, ?, ?)",
            (uid, dept_id[dept], spec, fee, room),
        )

    # ---------- patients ----------
    patients = [
        ("patient1", "patient123", "Li Na", "P-2026-0001", "1995-04-12", "Female", "A+",
         "No. 12 Wenhua Road, Kunming", "13811112222", "Wang Li 13811113333"),
        ("patient2", "patient123", "John Smith", "P-2026-0002", "1988-09-30", "Male", "O-",
         "No. 8 Cuihu South Road, Kunming", "13822223333", "Mary Smith 13822224444"),
        ("patient3", "patient123", "Chen Yu", "P-2026-0003", "2015-01-08", "Male", "B+",
         "No. 45 Dongfeng West Road, Kunming", "13833334444", "Chen Jie 13833335555"),
    ]
    patient_ids = {}
    for username, pwd, name, code, dob, gender, blood, addr, phone, emg in patients:
        db.execute(
            "INSERT INTO patients (patient_code, full_name, date_of_birth, gender, blood_group,"
            " phone, address, emergency_contact) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (code, name, dob, gender, blood, phone, addr, emg),
        )
        pid = db.execute("SELECT last_insert_rowid() AS id").fetchone()["id"]
        uid = add_user(db, username, pwd, "patient", name, f"{username}@mail.local", phone)
        db.execute("UPDATE patients SET user_id = ? WHERE id = ?", (uid, pid))
        patient_ids[name] = pid

    # walk-in patients without a portal account
    db.execute(
        "INSERT INTO patients (patient_code, full_name, date_of_birth, gender, blood_group,"
        " phone, address, emergency_contact) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        ("P-2026-0004", "Walk-in Patient", "1979-11-02", "Male", "AB+",
         "13844445555", "Kunming Railway Station area", "Front desk"),
    )
    db.execute(
        "INSERT INTO patients (patient_code, full_name, date_of_birth, gender, blood_group,"
        " phone, address, emergency_contact) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        ("P-2026-0005", "Zhao Min", "1985-06-21", "Female", "B-",
         "13855556666", "No. 3 Jingming Road, Kunming", "Li Qiang 13855557777"),
    )

    # ---------- medicines ----------
    meds = [
        ("Paracetamol 500mg", "tablet", 0.80, 500),
        ("Amoxicillin 250mg", "capsule", 1.50, 300),
        ("Omeprazole 20mg", "capsule", 2.20, 200),
        ("Amlodipine 5mg", "tablet", 1.80, 240),
        ("Salbutamol Inhaler", "inhaler", 28.00, 40),
        ("Ibuprofen 400mg", "tablet", 1.10, 350),
        ("Cetirizine 10mg", "tablet", 0.90, 400),
        ("Vitamin D3", "tablet", 0.60, 600),
        ("Cough Syrup 100ml", "bottle", 12.50, 90),
        ("Hydrocortisone Cream", "tube", 9.40, 60),
    ]
    db.executemany(
        "INSERT INTO medicines (name, unit, unit_price, stock) VALUES (?, ?, ?, ?)", meds
    )

    doctor_id = {}
    for r in db.execute(
        "SELECT d.id, u.full_name FROM doctors d JOIN users u ON u.id = d.user_id"
    ):
        doctor_id[r["full_name"]] = r["id"]
    med_id = {r["name"]: r["id"] for r in db.execute("SELECT id, name FROM medicines")}

    # ---------- one completed visit from yesterday ----------
    yesterday = iso(today - timedelta(days=1))
    db.execute(
        "INSERT INTO appointments (patient_id, doctor_id, appointment_date, time_slot, reason,"
        " status, created_by) VALUES (?, ?, ?, ?, ?, 'Completed', 'receptionist')",
        (patient_ids["Li Na"], doctor_id["Dr. Ali Hassan"], yesterday, "09:30",
         "Chest pain when climbing stairs"),
    )
    appt = db.execute("SELECT last_insert_rowid() AS id").fetchone()["id"]
    db.execute(
        "INSERT INTO medical_records (appointment_id, patient_id, doctor_id, visit_date, diagnosis,"
        " notes, follow_up_date) VALUES (?, ?, ?, ?, ?, ?, ?)",
        (appt, patient_ids["Li Na"], doctor_id["Dr. Ali Hassan"], yesterday,
         "Stable angina, stage 1 hypertension",
         "BP 145/92. ECG shows no acute change. Reduce salt, walk 30 minutes daily.",
         iso(today + timedelta(days=14))),
    )
    rec = db.execute("SELECT last_insert_rowid() AS id").fetchone()["id"]
    db.execute(
        "INSERT INTO prescriptions (record_id, instructions) VALUES (?, ?)",
        (rec, "Take after meals. Return immediately if chest pain lasts more than 15 minutes."),
    )
    pres = db.execute("SELECT last_insert_rowid() AS id").fetchone()["id"]
    db.executemany(
        "INSERT INTO prescription_items (prescription_id, medicine_id, dosage, frequency,"
        " duration_days, quantity) VALUES (?, ?, ?, ?, ?, ?)",
        [
            (pres, med_id["Amlodipine 5mg"], "5 mg", "Once daily", 30, 30),
            (pres, med_id["Paracetamol 500mg"], "500 mg", "Twice daily", 5, 10),
        ],
    )
    db.execute(
        "INSERT INTO bills (patient_id, appointment_id, consultation_fee, medicine_total,"
        " total_amount, status, issued_at) VALUES (?, ?, 120.0, 62.0, 182.0, 'Paid', ?)",
        (patient_ids["Li Na"], appt, yesterday + " 10:15:00"),
    )
    bill = db.execute("SELECT last_insert_rowid() AS id").fetchone()["id"]
    db.executemany(
        "INSERT INTO bill_items (bill_id, description, amount) VALUES (?, ?, ?)",
        [
            (bill, "Consultation - Dr. Ali Hassan", 120.0),
            (bill, "Amlodipine 5mg x30", 54.0),
            (bill, "Paracetamol 500mg x10", 8.0),
        ],
    )
    db.execute("UPDATE bills SET paid_at = datetime('now'), paid_by = 'reception1' WHERE id = ?", (bill,))

    # ---------- today's clinic ----------
    today_iso = iso(today)
    walkin_id = db.execute("SELECT id FROM patients WHERE patient_code = 'P-2026-0004'"
                           ).fetchone()["id"]
    zhao_id = db.execute("SELECT id FROM patients WHERE patient_code = 'P-2026-0005'"
                         ).fetchone()["id"]
    db.executemany(
        "INSERT INTO appointments (patient_id, doctor_id, appointment_date, time_slot, reason,"
        " status, created_by) VALUES (?, ?, ?, ?, ?, ?, ?)",
        [
            (patient_ids["John Smith"], doctor_id["Dr. Mei Ling"], today_iso, "09:00",
             "Fever and sore throat", "Checked-In", "receptionist"),
            (patient_ids["Chen Yu"], doctor_id["Dr. Omar Farouk"], today_iso, "10:30",
             "Ear pain, possible infection", "Booked", "patient"),
            (walkin_id, doctor_id["Dr. Mei Ling"], today_iso, "11:00",
             "Blood pressure check", "Booked", "receptionist"),
            (patient_ids["Li Na"], doctor_id["Dr. Priya Nair"], today_iso, "15:00",
             "Skin rash on both arms", "Booked", "patient"),
            (zhao_id, doctor_id["Dr. Ali Hassan"], today_iso, "16:00",
             "Headache and dizziness since yesterday", "Checked-In", "receptionist"),
        ],
    )

    # ---------- upcoming appointments ----------
    tomorrow = iso(today + timedelta(days=1))
    day2 = iso(today + timedelta(days=2))
    upcoming = [
        (patient_ids["John Smith"], doctor_id["Dr. Mei Ling"], tomorrow, "10:00",
         "Fever and sore throat for three days", "Booked", "patient"),
        (patient_ids["Chen Yu"], doctor_id["Dr. Omar Farouk"], tomorrow, "11:30",
         "Routine vaccination check", "Booked", "receptionist"),
        (patient_ids["Li Na"], doctor_id["Dr. Ali Hassan"], day2, "14:00",
         "Follow-up for blood pressure", "Booked", "patient"),
    ]
    db.executemany(
        "INSERT INTO appointments (patient_id, doctor_id, appointment_date, time_slot, reason,"
        " status, created_by) VALUES (?, ?, ?, ?, ?, ?, ?)",
        upcoming,
    )
    db.execute(
        "INSERT INTO notifications (user_id, message) VALUES"
        " ((SELECT id FROM users WHERE username = 'patient1'),"
        "  'Your appointment with Dr. Ali Hassan is confirmed for " + day2 + " at 14:00.')"
    )


@click.command("init-db")
def init_db_command():
    """CLI: flask init-db  (rebuild database and load demo data)."""
    new_db()
    click.echo("Database rebuilt with demo data.")


def init_app(app):
    app.teardown_appcontext(close_db)
    app.cli.add_command(init_db_command)
