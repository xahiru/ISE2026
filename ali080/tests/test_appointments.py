"""Test cases for doctors and appointments (patient side).
Each test names the requirement it checks."""
from datetime import date, timedelta

import pytest
from werkzeug.security import generate_password_hash

from appointments import SLOTS
from conftest import login, register
from db import get_db


@pytest.fixture
def doctors(app):
    """Two doctors with different specialties."""
    with app.app_context():
        db = get_db()
        ids = []
        for username, name, specialty, fee in [("dr.a", "Dr. Alpha", "Cardiology", 200),
                                               ("dr.b", "Dr. Beta", "Pediatrics", 150)]:
            uid = db.execute("INSERT INTO users (username, password_hash, role) VALUES (?, ?, 'doctor')",
                             (username, generate_password_hash("Doctor@123"))).lastrowid
            ids.append(db.execute(
                "INSERT INTO doctors (user_id, full_name, specialty, consultation_fee) VALUES (?, ?, ?, ?)",
                (uid, name, specialty, fee)).lastrowid)
        db.commit()
    return ids


@pytest.fixture
def patient(client):
    register(client)
    login(client)
    return client


TOMORROW = (date.today() + timedelta(days=1)).isoformat()
NEXT_WEEK = (date.today() + timedelta(days=7)).isoformat()


def book(client, doctor_id, appt_date=TOMORROW, slot="09:00"):
    return client.post("/appointments/book",
                       data={"doctor_id": doctor_id, "date": appt_date, "slot": slot},
                       follow_redirects=True)


def test_doctors_list_and_filter(patient, doctors):                  # FR-30
    page = patient.get("/doctors").data
    assert b"Dr. Alpha" in page and b"Dr. Beta" in page
    filtered = patient.get("/doctors?specialty=Cardiology").data
    assert b"Dr. Alpha" in filtered and b"Dr. Beta" not in filtered


def test_available_slots_are_shown(patient, doctors):                # sequence steps 8-14
    page = patient.get(f"/appointments/book?doctor_id={doctors[0]}&date={TOMORROW}").data
    assert b"09:00" in page and b"16:30" in page
    assert b"12:00" not in page                                       # lunch break


def test_book_appointment_success(patient, doctors):                 # FR-09
    page = book(patient, doctors[0]).data
    assert b"Appointment confirmed" in page
    assert TOMORROW.encode() in patient.get("/appointments").data


def test_booked_slot_no_longer_offered(patient, doctors):            # FR-10
    book(patient, doctors[0], slot="10:00")
    page = patient.get(f"/appointments/book?doctor_id={doctors[0]}&date={TOMORROW}").data
    assert b'value="10:00"' not in page
    assert b'value="09:00"' in page


def test_double_booking_rejected_for_other_patient(app, patient, doctors):   # FR-10, NFR-12
    book(patient, doctors[0], slot="09:30")
    other = app.test_client()
    register(other, username="second", phone="13911111111")
    login(other, username="second")
    page = book(other, doctors[0], slot="09:30").data
    assert b"just taken" in page
    with app.app_context():
        count = get_db().execute(
            "SELECT COUNT(*) FROM appointments WHERE doctor_id = ? AND appt_date = ? "
            "AND time_slot = '09:30' AND status = 'booked'", (doctors[0], TOMORROW)).fetchone()[0]
    assert count == 1


def test_same_time_with_different_doctor_is_allowed(patient, doctors):       # FR-10
    book(patient, doctors[0], slot="11:00")
    page = book(patient, doctors[1], slot="11:00").data
    assert b"Appointment confirmed" in page


def test_past_date_rejected(patient, doctors):                       # input validation
    yesterday = (date.today() - timedelta(days=1)).isoformat()
    page = book(patient, doctors[0], appt_date=yesterday).data
    assert b"valid date" in page


def test_invalid_slot_rejected(patient, doctors):                    # input validation
    page = book(patient, doctors[0], slot="12:00").data
    assert b"valid date" in page or b"time slot" in page


def test_no_free_slots_message(app, patient, doctors):               # UC-02 alt 3a
    with app.app_context():
        db = get_db()
        pid = db.execute("INSERT INTO patients (full_name) VALUES ('Filler')").lastrowid
        for s in SLOTS:
            db.execute("INSERT INTO appointments (patient_id, doctor_id, appt_date, time_slot) "
                       "VALUES (?, ?, ?, ?)", (pid, doctors[0], NEXT_WEEK, s))
        db.commit()
    page = patient.get(f"/appointments/book?doctor_id={doctors[0]}&date={NEXT_WEEK}").data
    assert b"No free slots" in page


def test_cancel_frees_the_slot(patient, doctors, app):               # FR-11, FR-31
    book(patient, doctors[0], slot="14:00")
    with app.app_context():
        appt_id = get_db().execute("SELECT id FROM appointments").fetchone()["id"]
    page = patient.post(f"/appointments/{appt_id}/cancel", follow_redirects=True).data
    assert b"Appointment cancelled" in page
    slots = patient.get(f"/appointments/book?doctor_id={doctors[0]}&date={TOMORROW}").data
    assert b'value="14:00"' in slots


def test_cancelled_slot_can_be_booked_again(patient, doctors, app):  # FR-10 (partial unique index)
    book(patient, doctors[0], slot="14:30")
    with app.app_context():
        appt_id = get_db().execute("SELECT id FROM appointments").fetchone()["id"]
    patient.post(f"/appointments/{appt_id}/cancel")
    assert b"Appointment confirmed" in book(patient, doctors[0], slot="14:30").data


def test_reschedule_moves_appointment(patient, doctors, app):        # FR-12, FR-31
    book(patient, doctors[0], slot="15:00")
    with app.app_context():
        appt_id = get_db().execute("SELECT id FROM appointments").fetchone()["id"]
    page = patient.post(f"/appointments/{appt_id}/reschedule",
                        data={"date": NEXT_WEEK, "slot": "16:00"}, follow_redirects=True).data
    assert b"Appointment moved" in page
    with app.app_context():
        row = get_db().execute("SELECT appt_date, time_slot FROM appointments WHERE id = ?",
                               (appt_id,)).fetchone()
    assert (row["appt_date"], row["time_slot"]) == (NEXT_WEEK, "16:00")


def test_reschedule_to_taken_slot_rejected(app, patient, doctors):   # FR-10
    book(patient, doctors[0], slot="09:00")
    book(patient, doctors[0], slot="09:30")
    with app.app_context():
        appt_id = get_db().execute("SELECT id FROM appointments WHERE time_slot = '09:30'").fetchone()["id"]
    page = patient.post(f"/appointments/{appt_id}/reschedule",
                        data={"date": TOMORROW, "slot": "09:00"}, follow_redirects=True).data
    assert b"not available" in page


def test_patient_cannot_cancel_someone_elses_appointment(app, patient, doctors):   # FR-33
    book(patient, doctors[0], slot="10:30")
    with app.app_context():
        appt_id = get_db().execute("SELECT id FROM appointments").fetchone()["id"]
    other = app.test_client()
    register(other, username="intruder", phone="13933333333")
    login(other, username="intruder")
    assert other.post(f"/appointments/{appt_id}/cancel").status_code == 404
    assert other.get(f"/appointments/{appt_id}/reschedule").status_code == 404
    with app.app_context():
        status = get_db().execute("SELECT status FROM appointments WHERE id = ?", (appt_id,)).fetchone()["status"]
    assert status == "booked"


def test_other_patient_does_not_see_my_appointments(app, patient, doctors):         # FR-33
    book(patient, doctors[0], slot="13:00")
    other = app.test_client()
    register(other, username="nosy", phone="13944444444")
    login(other, username="nosy")
    assert b"13:00" not in other.get("/appointments").data


def test_dashboard_shows_upcoming_appointment(patient, doctors):     # FR-28
    book(patient, doctors[1], slot="16:30")
    page = patient.get("/dashboard").data
    assert b"Dr. Beta" in page and b"16:30" in page


def test_booking_requires_login(client, doctors):                    # NFR-02
    response = client.get("/appointments/book")
    assert response.status_code == 302 and "/login" in response.headers["Location"]
