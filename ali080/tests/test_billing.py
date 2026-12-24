"""Test cases for billing (UC-03 Generate and Pay Bill).
Each test names the requirement it checks."""
from datetime import date

import pytest
from werkzeug.security import generate_password_hash

from conftest import login, register
from db import get_db

TODAY = date.today().isoformat()


@pytest.fixture
def staff(app):
    """A receptionist, a doctor with fee 200 and a doctor with fee 0."""
    with app.app_context():
        db = get_db()
        for username, role in (("recep", "receptionist"),):
            db.execute("INSERT INTO users (username, password_hash, role) VALUES (?, ?, ?)",
                       (username, generate_password_hash("Reception@123"), role))
        ids = {}
        for username, name, fee in (("dr.a", "Dr. Alpha", 200), ("dr.free", "Dr. Free", 0)):
            uid = db.execute("INSERT INTO users (username, password_hash, role) VALUES (?, ?, 'doctor')",
                             (username, generate_password_hash("Doctor@123"))).lastrowid
            ids[username] = db.execute(
                "INSERT INTO doctors (user_id, full_name, specialty, consultation_fee) VALUES (?, ?, 'General', ?)",
                (uid, name, fee)).lastrowid
        db.commit()
    return ids


@pytest.fixture
def reception(app, staff):
    c = app.test_client()
    login(c, "recep", "Reception@123")
    return c


def make_bill(app, client, doctor_username="dr.a", doctor_id=None):
    """Patient 'Test Patient' has a visit today; the doctor records it; returns the bill id."""
    register(client)
    with app.app_context():
        db = get_db()
        pid = db.execute("SELECT id FROM patients WHERE full_name = 'Test Patient'").fetchone()["id"]
        appt = db.execute("INSERT INTO appointments (patient_id, doctor_id, appt_date, time_slot, status) "
                          "VALUES (?, ?, ?, '09:00', 'booked')", (pid, doctor_id, TODAY)).lastrowid
        db.commit()
    doctor = app.test_client()
    login(doctor, doctor_username, "Doctor@123")
    doctor.post(f"/doctor/visit/{appt}", data={"diagnosis": "Checkup"})
    with app.app_context():
        return get_db().execute("SELECT id FROM bills WHERE appointment_id = ?", (appt,)).fetchone()["id"]


@pytest.fixture
def bill(app, client, staff):
    return make_bill(app, client, "dr.a", staff["dr.a"])


def row(app, bill_id):
    with app.app_context():
        return dict(get_db().execute("SELECT * FROM bills WHERE id = ?", (bill_id,)).fetchone())


def test_bill_created_automatically_with_doctors_fee(app, bill):         # FR-19
    b = row(app, bill)
    assert b["consultation_fee"] == 200 and b["amount"] == 200 and b["status"] == "unpaid"


def test_other_charges_are_added_to_total(app, reception, bill):         # UC-03 (fee plus other charges)
    reception.post(f"/reception/bills/{bill}/edit",
                   data={"consultation_fee": "200", "other_charges": "35.50", "other_note": "Blood test"})
    b = row(app, bill)
    assert b["amount"] == 235.5 and b["other_note"] == "Blood test"


def test_invalid_amounts_rejected(app, reception, bill):                 # NFR-07
    page = reception.post(f"/reception/bills/{bill}/edit",
                          data={"consultation_fee": "-5", "other_charges": "0"}, follow_redirects=True).data
    assert b"valid amounts" in page
    page = reception.post(f"/reception/bills/{bill}/edit",
                          data={"consultation_fee": "abc", "other_charges": "0"}, follow_redirects=True).data
    assert b"valid amounts" in page
    assert row(app, bill)["amount"] == 200


def test_payment_success_marks_bill_paid(app, reception, bill):          # FR-20, UC-03 step 6
    page = reception.post(f"/reception/bills/{bill}/pay", data={"method": "card"}, follow_redirects=True).data
    assert b"Payment accepted" in page
    b = row(app, bill)
    assert b["status"] == "paid" and b["payment_reference"].startswith("PAY-") and b["paid_at"]
    assert b["payment_method"] == "card"


def test_declined_payment_keeps_bill_unpaid(app, reception, bill):       # UC-03 alt 5a
    page = reception.post(f"/reception/bills/{bill}/pay", data={"method": "card_declined"},
                          follow_redirects=True).data
    assert b"declined" in page
    assert row(app, bill)["status"] == "unpaid"


def test_unknown_payment_method_rejected(app, reception, bill):          # input validation
    reception.post(f"/reception/bills/{bill}/pay", data={"method": "bitcoin"})
    assert row(app, bill)["status"] == "unpaid"


def test_zero_fee_bill_needs_a_fee_first(app, client, reception, staff): # UC-03 alt 2a
    zero_bill = make_bill(app, client, "dr.free", staff["dr.free"])
    page = reception.post(f"/reception/bills/{zero_bill}/pay", data={"method": "cash"},
                          follow_redirects=True).data
    assert b"Enter the consultation fee" in page
    reception.post(f"/reception/bills/{zero_bill}/edit", data={"consultation_fee": "80", "other_charges": "0"})
    reception.post(f"/reception/bills/{zero_bill}/pay", data={"method": "cash"})
    assert row(app, zero_bill)["status"] == "paid"


def test_paid_bill_cannot_be_paid_or_edited_again(app, reception, bill):  # data integrity
    reception.post(f"/reception/bills/{bill}/pay", data={"method": "cash"})
    first_ref = row(app, bill)["payment_reference"]
    assert b"already paid" in reception.post(f"/reception/bills/{bill}/pay", data={"method": "cash"},
                                             follow_redirects=True).data
    assert b"cannot be changed" in reception.post(
        f"/reception/bills/{bill}/edit", data={"consultation_fee": "1", "other_charges": "0"},
        follow_redirects=True).data
    b = row(app, bill)
    assert b["amount"] == 200 and b["payment_reference"] == first_ref


def test_bill_list_filters_by_status(app, reception, bill):               # FR-19
    assert b"Test Patient" in reception.get("/reception/bills").data
    reception.post(f"/reception/bills/{bill}/pay", data={"method": "cash"})
    assert b"Test Patient" not in reception.get("/reception/bills?status=unpaid").data
    assert b"Test Patient" in reception.get("/reception/bills?status=paid").data


def test_receptionist_can_print_bill_and_receipt(app, reception, bill):   # FR-22
    assert b"Bill #" in reception.get(f"/reception/bills/{bill}/print").data
    reception.post(f"/reception/bills/{bill}/pay", data={"method": "cash"})
    page = reception.get(f"/reception/bills/{bill}/print").data
    assert b"Receipt #" in page and b"PAY-" in page


def test_patient_sees_own_bills_and_status(app, client, bill):            # FR-21
    login(client)
    page = client.get("/bills").data
    assert b"200.00" in page and b"unpaid" in page
    assert b"Bill #" in client.get(f"/bills/{bill}").data


def test_dashboard_lists_unpaid_bill(app, client, bill):                  # FR-28
    login(client)
    assert b"Unpaid bills" in client.get("/dashboard").data
    assert b"200.00" in client.get("/dashboard").data


def test_patient_cannot_see_another_patients_bill(app, client, bill):     # FR-33
    other = app.test_client()
    register(other, username="intruder", full_name="Intruder", phone="13955555555")
    login(other, username="intruder")
    assert other.get(f"/bills/{bill}").status_code == 404
    assert b"200.00" not in other.get("/bills").data


def test_patient_cannot_pay_or_open_staff_bill_pages(app, client, bill):  # NFR-02
    login(client)
    assert client.post(f"/reception/bills/{bill}/pay", data={"method": "cash"}).status_code == 403
    assert client.get(f"/reception/bills/{bill}").status_code == 403
    assert row(app, bill)["status"] == "unpaid"
