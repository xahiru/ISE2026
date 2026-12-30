"""Test cases for the doctor workflow, medical records and prescriptions.
Each test names the requirement it checks."""
from datetime import date

import pytest
from werkzeug.security import generate_password_hash

from conftest import login, register
from db import get_db

TODAY = date.today().isoformat()


@pytest.fixture
def two_doctors(app):
    with app.app_context():
        db = get_db()
        ids = []
        for username, name, specialty in [("dr.a", "Dr. Alpha", "Cardiology"),
                                          ("dr.b", "Dr. Beta", "Pediatrics")]:
            uid = db.execute("INSERT INTO users (username, password_hash, role) VALUES (?, ?, 'doctor')",
                             (username, generate_password_hash("Doctor@123"))).lastrowid
            ids.append(db.execute(
                "INSERT INTO doctors (user_id, full_name, specialty, consultation_fee) VALUES (?, ?, ?, 100)",
                (uid, name, specialty)).lastrowid)
        db.commit()
    return ids


@pytest.fixture
def visit(app, client, two_doctors):
    """A patient with a booked appointment today with Dr. Alpha. Returns (patient_id, appt_id)."""
    register(client)                                       # creates 'Test Patient'
    with app.app_context():
        db = get_db()
        pid = db.execute("SELECT id FROM patients WHERE full_name = 'Test Patient'").fetchone()["id"]
        appt = db.execute("INSERT INTO appointments (patient_id, doctor_id, appt_date, time_slot, status) "
                          "VALUES (?, ?, ?, '09:00', 'booked')", (pid, two_doctors[0], TODAY)).lastrowid
        db.commit()
    return pid, appt


@pytest.fixture
def doctor(app, two_doctors):
    c = app.test_client()
    login(c, "dr.a", "Doctor@123")
    return c


def record_visit(doctor, appt_id, **extra):
    data = {"diagnosis": "Common cold", "notes": "Rest", "med_1": "Paracetamol",
            "dose_1": "500 mg", "dur_1": "5 days"}
    data.update(extra)
    return doctor.post(f"/doctor/visit/{appt_id}", data=data, follow_redirects=True)


def test_doctor_sees_todays_appointments(visit, doctor):               # FR-13
    page = doctor.get("/doctor").data
    assert b"Test Patient" in page and b"09:00" in page


def test_doctor_login_lands_on_doctor_page(app, visit):                # FR-02
    c = app.test_client()
    response = login(c, "dr.a", "Doctor@123")
    assert response.headers["Location"].endswith("/doctor")


def test_record_visit_saves_diagnosis_and_prescription(app, visit, doctor):   # FR-14, FR-17
    pid, appt = visit
    assert b"Visit recorded" in record_visit(doctor, appt).data
    with app.app_context():
        db = get_db()
        rec = db.execute("SELECT * FROM medical_records WHERE patient_id = ?", (pid,)).fetchone()
        assert rec["diagnosis"] == "Common cold"
        rx = db.execute("SELECT * FROM prescriptions WHERE record_id = ?", (rec["id"],)).fetchall()
        assert len(rx) == 1 and rx[0]["medicine"] == "Paracetamol"
        status = db.execute("SELECT status FROM appointments WHERE id = ?", (appt,)).fetchone()["status"]
        assert status == "completed"


def test_diagnosis_is_required(app, visit, doctor):                    # NFR-07
    pid, appt = visit
    page = record_visit(doctor, appt, diagnosis="").data
    assert b"Diagnosis is required" in page
    with app.app_context():
        assert get_db().execute("SELECT COUNT(*) FROM medical_records").fetchone()[0] == 0


def test_incomplete_prescription_line_rejected(app, visit, doctor):    # NFR-07
    pid, appt = visit
    page = record_visit(doctor, appt, dose_1="").data
    assert b"all required" in page
    with app.app_context():
        assert get_db().execute("SELECT COUNT(*) FROM medical_records").fetchone()[0] == 0


def test_visit_can_be_saved_without_prescription(app, visit, doctor):  # FR-14
    pid, appt = visit
    page = record_visit(doctor, appt, med_1="", dose_1="", dur_1="").data
    assert b"Visit recorded" in page


def test_visit_cannot_be_recorded_twice(visit, doctor):                # data integrity
    pid, appt = visit
    record_visit(doctor, appt)
    assert b"already been recorded" in record_visit(doctor, appt).data


def test_doctor_cannot_open_other_doctors_visit(app, visit):           # access control
    other = app.test_client()
    login(other, "dr.b", "Doctor@123")
    assert other.get(f"/doctor/visit/{visit[1]}").status_code == 404


def test_patient_cannot_open_doctor_pages(app, visit):                 # NFR-02
    c = app.test_client()
    login(c)                                                           # the patient
    assert c.get("/doctor").status_code == 403
    assert c.get("/patients").status_code == 403
    assert c.post(f"/doctor/visit/{visit[1]}", data={"diagnosis": "x"}).status_code == 403


def test_doctor_cannot_open_patient_pages(doctor):                     # NFR-02
    assert doctor.get("/records").status_code == 403
    assert doctor.get("/dashboard").status_code == 403


def test_search_patient_by_name_and_id(visit, doctor):                 # FR-07
    pid, _ = visit
    assert b"Test Patient" in doctor.get("/patients?q=Test").data
    assert b"Test Patient" in doctor.get(f"/patients?q={pid}").data
    assert b"No patients found" in doctor.get("/patients?q=Nobody").data


def test_doctor_views_history_and_access_is_logged(app, visit, doctor):   # FR-15, FR-24
    pid, appt = visit
    record_visit(doctor, appt)
    page = doctor.get(f"/patients/{pid}").data
    assert b"Common cold" in page and b"Paracetamol" in page
    with app.app_context():
        actions = [r["action"] for r in get_db().execute(
            "SELECT action FROM audit_log WHERE patient_id = ?", (pid,))]
    assert "CREATE_RECORD" in actions and "VIEW_RECORD" in actions


def test_patient_sees_own_records_and_prescriptions(app, visit, doctor):   # FR-16, FR-18
    record_visit(doctor, visit[1])
    patient = app.test_client()
    login(patient)
    assert b"Common cold" in patient.get("/records").data
    assert b"Paracetamol" in patient.get("/prescriptions").data


def test_patient_cannot_see_another_patients_records(app, visit, doctor):  # FR-33
    record_visit(doctor, visit[1])
    other = app.test_client()
    register(other, username="second", full_name="Second Patient", phone="13911111111")
    login(other, username="second")
    assert b"Common cold" not in other.get("/records").data
    assert b"Paracetamol" not in other.get("/prescriptions").data
    assert b"no medical records" in other.get("/records").data


def test_future_appointment_cannot_be_recorded(app, visit, doctor):    # business rule
    pid, _ = visit
    with app.app_context():
        db = get_db()
        doc_id = db.execute("SELECT id FROM doctors WHERE full_name = 'Dr. Alpha'").fetchone()["id"]
        future = db.execute("INSERT INTO appointments (patient_id, doctor_id, appt_date, time_slot) "
                            "VALUES (?, ?, '2999-01-01', '09:00')", (pid, doc_id)).lastrowid
        db.commit()
    assert b"in the future" in doctor.get(f"/doctor/visit/{future}", follow_redirects=True).data


def test_doctor_pages_require_login(client):                           # NFR-02
    for url in ("/doctor", "/patients", "/records", "/prescriptions"):
        response = client.get(url)
        assert response.status_code == 302 and "/login" in response.headers["Location"]
