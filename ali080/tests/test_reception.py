"""Test cases for the receptionist screens (UC-01 Register Patient, booking for patients).
Each test names the requirement it checks."""
from datetime import date, timedelta

import pytest
from werkzeug.security import generate_password_hash

from conftest import login, register
from db import get_db

TOMORROW = (date.today() + timedelta(days=1)).isoformat()
NEXT_WEEK = (date.today() + timedelta(days=7)).isoformat()

PATIENT_FORM = {"full_name": "Walk In", "date_of_birth": "1990-03-03", "gender": "Male",
                "phone": "13700000000", "address": "Kunming"}


@pytest.fixture
def staff(app):
    """A receptionist and one doctor."""
    with app.app_context():
        db = get_db()
        uid = db.execute("INSERT INTO users (username, password_hash, role) VALUES (?, ?, 'receptionist')",
                         ("recep", generate_password_hash("Reception@123"))).lastrowid
        duid = db.execute("INSERT INTO users (username, password_hash, role) VALUES (?, ?, 'doctor')",
                          ("dr.a", generate_password_hash("Doctor@123"))).lastrowid
        doc = db.execute("INSERT INTO doctors (user_id, full_name, specialty, consultation_fee) "
                         "VALUES (?, 'Dr. Alpha', 'Cardiology', 200)", (duid,)).lastrowid
        db.commit()
    return doc


@pytest.fixture
def reception(app, staff):
    c = app.test_client()
    login(c, "recep", "Reception@123")
    return c


def new_patient(reception, **extra):
    return reception.post("/reception/patients/new", data=dict(PATIENT_FORM, **extra), follow_redirects=True)


def patient_id(app, name="Walk In"):
    with app.app_context():
        return get_db().execute("SELECT id FROM patients WHERE full_name = ?", (name,)).fetchone()["id"]


def test_receptionist_login_lands_on_reception(app, staff):             # FR-02
    c = app.test_client()
    assert login(c, "recep", "Reception@123").headers["Location"].endswith("/reception/")


def test_register_patient_gets_unique_id(app, reception):                # FR-05, FR-06
    page = new_patient(reception).data
    assert b"Patient registered" in page and b"Patient ID" in page
    new_patient(reception, full_name="Second Walk In", phone="13711111111")
    assert patient_id(app) != patient_id(app, "Second Walk In")


def test_registration_requires_name_and_phone(app, reception):           # NFR-07
    page = new_patient(reception, full_name="", phone="").data
    assert b"Full name is required" in page and b"Phone number is required" in page
    with app.app_context():
        assert get_db().execute("SELECT COUNT(*) FROM patients").fetchone()[0] == 0


def test_registration_rejects_future_birth_date(reception):              # NFR-07
    assert b"cannot be in the future" in new_patient(reception, date_of_birth="2999-01-01").data


def test_duplicate_patient_is_warned_then_allowed(app, reception):       # UC-01 alt 4b
    new_patient(reception)
    page = new_patient(reception).data
    assert b"already exists" in page
    with app.app_context():
        assert get_db().execute("SELECT COUNT(*) FROM patients").fetchone()[0] == 1
    new_patient(reception, force="1")
    with app.app_context():
        assert get_db().execute("SELECT COUNT(*) FROM patients").fetchone()[0] == 2


def test_search_by_name_phone_and_id(app, reception):                    # FR-07
    new_patient(reception)
    pid = patient_id(app)
    for q in ("Walk", "13700", str(pid)):
        assert b"Walk In" in reception.get(f"/reception/patients?q={q}").data
    assert b"No patients found" in reception.get("/reception/patients?q=Nobody").data


def test_edit_patient_details(app, reception):                           # FR-08
    new_patient(reception)
    pid = patient_id(app)
    reception.post(f"/reception/patients/{pid}/edit", data=dict(PATIENT_FORM, phone="13999999999",
                                                                 address="New Street"))
    page = reception.get(f"/reception/patients/{pid}").data
    assert b"13999999999" in page and b"New Street" in page


def test_receptionist_books_for_patient(app, reception, staff):          # FR-09
    new_patient(reception)
    pid = patient_id(app)
    page = reception.post(f"/reception/patients/{pid}/book",
                          data={"doctor_id": staff, "date": TOMORROW, "slot": "09:00"},
                          follow_redirects=True).data
    assert b"Appointment booked" in page and b"09:00" in page


def test_receptionist_cannot_double_book(app, reception, staff):         # FR-10
    new_patient(reception)
    new_patient(reception, full_name="Other Person", phone="13722222222")
    a, b = patient_id(app), patient_id(app, "Other Person")
    reception.post(f"/reception/patients/{a}/book", data={"doctor_id": staff, "date": TOMORROW, "slot": "10:00"})
    page = reception.post(f"/reception/patients/{b}/book",
                          data={"doctor_id": staff, "date": TOMORROW, "slot": "10:00"},
                          follow_redirects=True).data
    assert b"just taken" in page


def test_booking_page_shows_free_slots(app, reception, staff):           # FR-09
    new_patient(reception)
    pid = patient_id(app)
    page = reception.get(f"/reception/patients/{pid}/book?doctor_id={staff}&date={TOMORROW}").data
    assert b"Walk In" in page and b'value="09:00"' in page


def test_receptionist_cancels_and_reschedules(app, reception, staff):    # FR-11, FR-12
    new_patient(reception)
    pid = patient_id(app)
    reception.post(f"/reception/patients/{pid}/book", data={"doctor_id": staff, "date": TOMORROW, "slot": "11:00"})
    with app.app_context():
        appt = get_db().execute("SELECT id FROM appointments").fetchone()["id"]
    page = reception.post(f"/reception/appointments/{appt}/reschedule",
                          data={"date": NEXT_WEEK, "slot": "13:00"}, follow_redirects=True).data
    assert b"Appointment moved" in page and NEXT_WEEK.encode() in page
    page = reception.post(f"/reception/appointments/{appt}/cancel", follow_redirects=True).data
    assert b"Appointment cancelled" in page
    with app.app_context():
        assert get_db().execute("SELECT status FROM appointments").fetchone()["status"] == "cancelled"


def test_patient_and_doctor_cannot_open_reception(app, staff):           # NFR-02
    register(app.test_client())
    patient = app.test_client(); login(patient)
    doctor = app.test_client(); login(doctor, "dr.a", "Doctor@123")
    for c in (patient, doctor):
        assert c.get("/reception/").status_code == 403
        assert c.get("/reception/patients").status_code == 403
        assert c.get("/reception/bills").status_code == 403


def test_reception_pages_require_login(client):                          # NFR-02
    for url in ("/reception/", "/reception/patients", "/reception/bills", "/reception/patients/new"):
        response = client.get(url)
        assert response.status_code == 302 and "/login" in response.headers["Location"]
