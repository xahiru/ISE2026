"""Create the database and add demo data. Run once:  python seed.py
WARNING: this deletes any existing data."""
from datetime import date, datetime, timedelta

from werkzeug.security import generate_password_hash

from app import create_app
from db import get_db, init_db

app = create_app()

with app.app_context():
    init_db()
    db = get_db()

    def add_user(username, password, role):
        cur = db.execute(
            "INSERT INTO users (username, password_hash, role) VALUES (?, ?, ?)",
            (username, generate_password_hash(password), role))
        return cur.lastrowid

    add_user("admin", "Admin@123", "admin")
    add_user("reception", "Reception@123", "receptionist")

    doctors = [
        ("dr.sara", "Doctor@123", "Dr. Sara Ahmed", "Cardiology", 200),
        ("dr.ali", "Doctor@123", "Dr. Ali Hassan", "General Medicine", 100),
        ("dr.lina", "Doctor@123", "Dr. Lina Karim", "Pediatrics", 150),
    ]
    doctor_ids = {}
    for username, password, name, specialty, fee in doctors:
        uid = add_user(username, password, "doctor")
        doctor_ids[username] = db.execute(
            "INSERT INTO doctors (user_id, full_name, specialty, consultation_fee) "
            "VALUES (?, ?, ?, ?)", (uid, name, specialty, fee)).lastrowid

    uid = add_user("patient1", "Patient@123", "patient")
    p1 = db.execute("INSERT INTO patients (user_id, full_name, date_of_birth, gender, phone) "
                    "VALUES (?, ?, ?, ?, ?)",
                    (uid, "Demo Patient", "2000-01-01", "Female", "13800000000")).lastrowid
    uid = add_user("patient2", "Patient@123", "patient")
    db.execute("INSERT INTO patients (user_id, full_name, date_of_birth, gender, phone) "
               "VALUES (?, ?, ?, ?, ?)", (uid, "Second Patient", "1985-06-15", "Male", "13800000001"))

    # demo visits for patient1: one waiting today, one completed a week ago
    today = date.today()
    db.execute("INSERT INTO appointments (patient_id, doctor_id, appt_date, time_slot, status) "
               "VALUES (?, ?, ?, '09:00', 'booked')", (p1, doctor_ids["dr.sara"], today.isoformat()))
    past = today - timedelta(days=7)
    appt = db.execute("INSERT INTO appointments (patient_id, doctor_id, appt_date, time_slot, status) "
                      "VALUES (?, ?, ?, '10:00', 'completed')",
                      (p1, doctor_ids["dr.ali"], past.isoformat())).lastrowid
    rec = db.execute("INSERT INTO medical_records (appointment_id, patient_id, doctor_id, diagnosis, notes, created_at) "
                     "VALUES (?, ?, ?, ?, ?, ?)",
                     (appt, p1, doctor_ids["dr.ali"], "Seasonal flu",
                      "Rest and fluids. Return if fever lasts more than 3 days.",
                      f"{past.isoformat()} 10:20")).lastrowid
    db.execute("INSERT INTO bills (appointment_id, consultation_fee, other_charges, amount) "
               "VALUES (?, 100, 0, 100)", (appt,))
    for med, dose, dur in [("Paracetamol", "500 mg, 3 times a day", "5 days"),
                           ("Vitamin C", "1 tablet daily", "7 days")]:
        db.execute("INSERT INTO prescriptions (record_id, medicine, dosage, duration) VALUES (?, ?, ?, ?)",
                   (rec, med, dose, dur))

    db.commit()

print("Database created at:", app.config["DATABASE"])
print("Demo logins (username / password):")
print("  admin      / Admin@123")
print("  reception  / Reception@123")
print("  dr.sara    / Doctor@123   (also dr.ali, dr.lina)")
print("  patient1   / Patient@123   (also patient2)")
