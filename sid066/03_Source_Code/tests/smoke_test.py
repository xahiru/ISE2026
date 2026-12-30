"""End-to-end smoke test for the Hospital Management System.

Run:  python tests/smoke_test.py
It uses Flask's test client, so no browser or running server is needed.
Each run starts from a fresh database.
"""
import os
import sys
import tempfile
from datetime import date, timedelta

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "vendor"))

from app import create_app  # noqa: E402
from app.db import get_db  # noqa: E402

PASS, FAIL = 0, 0


def check(label, condition, extra=""):
    global PASS, FAIL
    if condition:
        PASS += 1
        print(f"  PASS  {label}")
    else:
        FAIL += 1
        print(f"  FAIL  {label}  {extra}")


def login(client, username, password):
    return client.post("/login", data={"username": username, "password": password},
                       follow_redirects=True)


def logout(client):
    return client.get("/logout", follow_redirects=True)


def main():
    db_path = os.path.join(tempfile.gettempdir(), "hms_test.db")
    if os.path.exists(db_path):
        os.remove(db_path)
    app = create_app({"DATABASE": db_path, "TESTING": True, "SECRET_KEY": "test-key"})
    client = app.test_client()

    print("\n1. Authentication and access control")
    r = client.get("/")
    check("unauthenticated user is redirected to login", r.status_code == 302)
    r = login(client, "admin", "wrong-password")
    check("wrong password is rejected", b"Wrong username or password" in r.data)
    r = login(client, "admin", "admin123")
    check("administrator can sign in", b"Hospital overview" in r.data)
    r = client.get("/admin/users")
    check("administrator can open staff accounts", r.status_code == 200)
    logout(client)

    print("\n2. Reception: patient registration")
    r = login(client, "reception1", "recep123")
    check("receptionist can sign in", b"Reception desk" in r.data)
    r = client.get("/reception/patients/new")
    check("registration form loads", r.status_code == 200)
    r = client.post("/reception/patients/new", data={
        "full_name": "Test Patient",
        "phone": "13900001111",
        "date_of_birth": "1992-02-02",
        "gender": "Female",
        "blood_group": "O+",
        "address": "Test Street 1",
        "emergency_contact": "Friend 13900002222",
        "username": "testpatient",
        "password": "test123",
    }, follow_redirects=True)
    check("patient registered", b"Test Patient" in r.data)
    with app.app_context():
        db = get_db()
        p = db.execute("SELECT * FROM patients WHERE full_name = 'Test Patient'").fetchone()
        check("patient row created with a code", p is not None and p["patient_code"].startswith("P-"))
        check("patient portal account linked", p["user_id"] is not None)
        patient_id = p["id"]

    print("\n3. Reception: appointment booking")
    day = (date.today() + timedelta(days=3)).isoformat()
    r = client.get("/reception/appointments/new")
    check("booking form loads", r.status_code == 200)
    r = client.get(f"/reception/api/slots?doctor_id=1&date={day}")
    slots = r.get_json()["slots"]
    check("availability API returns slots", r.status_code == 200 and len(slots) > 0)
    slot = slots[0]
    r = client.post("/reception/appointments/new", data={
        "patient_id": patient_id, "doctor_id": 1, "appointment_date": day,
        "time_slot": slot, "reason": "Persistent headache",
    }, follow_redirects=True)
    check("appointment booked", b"Appointment booked successfully" in r.data)

    r = client.get(f"/reception/api/slots?doctor_id=1&date={day}")
    check("booked slot disappears from availability", slot not in r.get_json()["slots"])

    r = client.post("/reception/appointments/new", data={
        "patient_id": patient_id, "doctor_id": 1, "appointment_date": day,
        "time_slot": slot, "reason": "Duplicate attempt",
    }, follow_redirects=True)
    check("double booking is refused",
          b"time slot was just booked" in r.data or b"already taken" in r.data)
    with app.app_context():
        db = get_db()
        n = db.execute("SELECT COUNT(*) FROM appointments WHERE doctor_id = 1"
                       " AND appointment_date = ? AND time_slot = ?", (day, slot)).fetchone()[0]
        check("only one appointment row exists for the slot", n == 1, f"got {n}")
        appt_id = db.execute("SELECT id FROM appointments WHERE appointment_date = ?"
                             " AND time_slot = ?", (day, slot)).fetchone()["id"]

    r = client.post(f"/reception/appointments/{appt_id}/checkin", follow_redirects=True)
    check("patient checked in", b"checked in" in r.data.lower())
    logout(client)

    print("\n4. Doctor: consultation, prescription and automatic billing")
    r = login(client, "dr.ali", "doctor123")
    check("doctor can sign in", b"Dr. Ali Hassan" in r.data or b"Good day" in r.data)
    r = client.get(f"/doctor/queue?date={day}")
    check("queue shows the checked-in patient", b"Test Patient" in r.data)
    r = client.get(f"/doctor/consult/{appt_id}")
    check("consultation form loads with patient history", r.status_code == 200)
    r = client.post(f"/doctor/consult/{appt_id}", data={
        "diagnosis": "Tension headache",
        "notes": "BP normal, advised rest and hydration",
        "follow_up_date": (date.today() + timedelta(days=10)).isoformat(),
        "medicine_id[]": ["1", "6"],
        "dosage[]": ["500 mg", "400 mg"],
        "frequency[]": ["Twice daily", "Three times daily"],
        "duration_days[]": ["5", "3"],
        "quantity[]": ["10", "9"],
        "instructions": "Take after meals",
    }, follow_redirects=True)
    check("consultation completed", b"Consultation saved" in r.data)
    with app.app_context():
        db = get_db()
        rec = db.execute("SELECT * FROM medical_records WHERE appointment_id = ?",
                         (appt_id,)).fetchone()
        check("medical record saved", rec is not None and rec["diagnosis"] == "Tension headache")
        bill = db.execute("SELECT * FROM bills WHERE appointment_id = ?", (appt_id,)).fetchone()
        check("bill generated automatically", bill is not None)
        expected = round(120.0 + 0.80 * 10 + 1.10 * 9, 2)
        check("bill total = consultation + medicines",
              bill is not None and abs(bill["total_amount"] - expected) < 0.001,
              f"expected {expected}, got {bill['total_amount'] if bill else None}")
        bill_id = bill["id"]
        appt = db.execute("SELECT status FROM appointments WHERE id = ?", (appt_id,)).fetchone()
        check("appointment marked Completed", appt["status"] == "Completed")
        stock = db.execute("SELECT stock FROM medicines WHERE id = 1").fetchone()["stock"]
        check("medicine stock reduced", stock < 500, f"stock={stock}")

    print("\n5. Reception: payment")
    logout(client)
    login(client, "reception1", "recep123")
    r = client.get(f"/reception/bills/{bill_id}")
    check("bill page opens", r.status_code == 200 and b"Tension" not in r.data)
    r = client.post(f"/reception/bills/{bill_id}/pay", follow_redirects=True)
    check("payment recorded", b"Payment of" in r.data)
    with app.app_context():
        db = get_db()
        st = db.execute("SELECT status FROM bills WHERE id = ?", (bill_id,)).fetchone()["status"]
        check("bill status is Paid", st == "Paid")

    print("\n6. Patient portal")
    logout(client)
    r = login(client, "testpatient", "test123")
    check("patient signs in", b"Hello, Test Patient" in r.data)
    r = client.get("/patient/prescriptions")
    check("prescription is visible to the patient", b"Paracetamol" in r.data)
    r = client.get("/patient/bills")
    check("bill is visible to the patient", b"Paid" in r.data)
    r = client.get("/patient/appointments/new")
    check("patient booking form loads", r.status_code == 200)
    day2 = (date.today() + timedelta(days=5)).isoformat()
    r = client.get(f"/reception/api/slots?doctor_id=2&date={day2}")
    slot2 = r.get_json()["slots"][-1]
    r = client.post("/patient/appointments/new", data={
        "doctor_id": 2, "appointment_date": day2, "time_slot": slot2,
        "reason": "Stomach pain"},
        follow_redirects=True)
    check("patient books own appointment", b"Appointment booked" in r.data)

    print("\n7. Role-based security")
    r = client.get("/admin/users")
    check("patient blocked from staff pages (403)", r.status_code == 403)
    r = client.get("/reception/patients")
    check("patient blocked from patient register (403)", r.status_code == 403)
    r = client.get("/doctor/queue")
    check("patient blocked from doctor area (403)", r.status_code == 403)
    logout(client)
    login(client, "dr.mei", "doctor123")
    r = client.get("/doctor/queue?date=" + (date.today() + timedelta(days=1)).isoformat())
    check("doctor sees own queue only", b"John Smith" in r.data)
    r = client.get("/admin/users")
    check("doctor blocked from admin area (403)", r.status_code == 403)
    logout(client)

    print("\n8. Administrator tools")
    login(client, "admin", "admin123")
    r = client.get("/admin/reports")
    check("reports page renders", r.status_code == 200 and b"Visits and revenue" in r.data)
    r = client.post("/admin/departments", data={"name": "Neurology", "description": "Test"},
                    follow_redirects=True)
    check("department added", b"Neurology" in r.data)
    r = client.post("/admin/medicines", data={"name": "Test Drug", "unit": "tablet",
                                              "unit_price": "2.5", "stock": "10"},
                    follow_redirects=True)
    check("medicine added", b"Test Drug" in r.data)
    r = client.post("/admin/users/new", data={
        "username": "dr.test", "password": "secret1", "full_name": "Dr. Test",
        "role": "doctor", "department_id": "1", "specialization": "Testing",
        "consultation_fee": "55", "room": "T-1"}, follow_redirects=True)
    check("new doctor account created", b"dr.test" in r.data)
    r = client.post("/admin/medicines/1/stock", data={"amount": "50"}, follow_redirects=True)
    check("stock restock works", b"Stock updated" in r.data)
    r = client.get("/nonexistent-page")
    check("404 page renders nicely", r.status_code == 404 and b"does not exist" in r.data)

    print(f"\n{'=' * 46}\nRESULT: {PASS} passed, {FAIL} failed\n{'=' * 46}")
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())
