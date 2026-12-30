"""Test cases for the administrator screens.
Each test names the requirement it checks."""
import pytest
from werkzeug.security import generate_password_hash

from conftest import login, register
from db import get_db


def add_user(app, username, role, password):
    with app.app_context():
        db = get_db()
        uid = db.execute("INSERT INTO users (username, password_hash, role) VALUES (?, ?, ?)",
                         (username, generate_password_hash(password), role)).lastrowid
        db.commit()
    return uid


@pytest.fixture
def admin(app):
    add_user(app, "boss", "admin", "Admin@123")
    c = app.test_client()
    login(c, "boss", "Admin@123")
    return c


def user_id(app, username):
    with app.app_context():
        return get_db().execute("SELECT id FROM users WHERE username = ?", (username,)).fetchone()["id"]


def test_admin_login_lands_on_overview(app):                             # FR-02
    add_user(app, "boss", "admin", "Admin@123")
    c = app.test_client()
    assert login(c, "boss", "Admin@123").headers["Location"].endswith("/admin/")


def test_only_admin_can_open_admin_pages(app, admin):                    # NFR-02
    register(app.test_client())
    add_user(app, "recep", "receptionist", "Reception@123")
    add_user(app, "doc", "doctor", "Doctor@123")
    others = []
    patient = app.test_client(); login(patient); others.append(patient)
    for name, pw in (("recep", "Reception@123"), ("doc", "Doctor@123")):
        c = app.test_client(); login(c, name, pw); others.append(c)
    for c in others:
        for url in ("/admin/", "/admin/users", "/admin/doctors", "/admin/audit", "/admin/users/new"):
            assert c.get(url).status_code == 403


def test_admin_pages_require_login(client):                              # NFR-02
    for url in ("/admin/", "/admin/users", "/admin/doctors", "/admin/audit"):
        response = client.get(url)
        assert response.status_code == 302 and "/login" in response.headers["Location"]


def test_overview_report_shows_totals(app, admin):                       # FR-25
    register(app.test_client())
    with app.app_context():
        db = get_db()
        duid = db.execute("INSERT INTO users (username, password_hash, role) VALUES ('d', 'x', 'doctor')").lastrowid
        did = db.execute("INSERT INTO doctors (user_id, full_name, specialty, consultation_fee) "
                         "VALUES (?, 'Dr. Report', 'General', 50)", (duid,)).lastrowid
        pid = db.execute("SELECT id FROM patients").fetchone()["id"]
        a1 = db.execute("INSERT INTO appointments (patient_id, doctor_id, appt_date, time_slot, status) "
                        "VALUES (?, ?, '2030-01-01', '09:00', 'completed')", (pid, did)).lastrowid
        a2 = db.execute("INSERT INTO appointments (patient_id, doctor_id, appt_date, time_slot, status) "
                        "VALUES (?, ?, '2030-01-02', '09:00', 'completed')", (pid, did)).lastrowid
        db.execute("INSERT INTO bills (appointment_id, consultation_fee, amount, status) VALUES (?, 50, 50, 'paid')", (a1,))
        db.execute("INSERT INTO bills (appointment_id, consultation_fee, amount, status) VALUES (?, 70, 70, 'unpaid')", (a2,))
        db.commit()
    page = admin.get("/admin/").data
    assert b"Dr. Report" in page and b"50.00" in page and b"70.00" in page


def test_create_receptionist_account_and_login(app, admin):              # FR-04
    admin.post("/admin/users/new", data={"username": "newrecep", "password": "Secret123", "role": "receptionist"})
    c = app.test_client()
    assert login(c, "newrecep", "Secret123").headers["Location"].endswith("/reception/")


def test_new_account_password_is_hashed(app, admin):                     # NFR-01
    admin.post("/admin/users/new", data={"username": "newadmin", "password": "Secret123", "role": "admin"})
    with app.app_context():
        h = get_db().execute("SELECT password_hash FROM users WHERE username = 'newadmin'").fetchone()[0]
    assert h != "Secret123" and h.startswith(("scrypt:", "pbkdf2:"))


def test_account_validation(app, admin):                                 # NFR-07
    page = admin.post("/admin/users/new", data={"username": "ab", "password": "short", "role": "receptionist"}).data
    assert b"Username must be" in page and b"at least 8 characters" in page
    page = admin.post("/admin/users/new", data={"username": "valid.name", "password": "Secret123", "role": "patient"}).data
    assert b"choose a role" in page                                       # patients/doctors not creatable here
    admin.post("/admin/users/new", data={"username": "dup", "password": "Secret123", "role": "admin"})
    page = admin.post("/admin/users/new", data={"username": "dup", "password": "Secret123", "role": "admin"}).data
    assert b"already taken" in page


def test_deactivated_user_cannot_log_in(app, admin):                     # FR-04
    add_user(app, "recep", "receptionist", "Reception@123")
    uid = user_id(app, "recep")
    admin.post(f"/admin/users/{uid}/active", data={"active": "0"})
    c = app.test_client()
    assert b"Invalid username or password" in login(c, "recep", "Reception@123").data
    admin.post(f"/admin/users/{uid}/active", data={"active": "1"})
    assert login(app.test_client(), "recep", "Reception@123").status_code == 302


def test_logged_in_user_is_cut_off_when_deactivated(app, admin):         # FR-04
    add_user(app, "recep", "receptionist", "Reception@123")
    c = app.test_client(); login(c, "recep", "Reception@123")
    assert c.get("/reception/").status_code == 200
    admin.post(f"/admin/users/{user_id(app, 'recep')}/active", data={"active": "0"})
    response = c.get("/reception/")
    assert response.status_code == 302 and "/login" in response.headers["Location"]


def test_admin_cannot_deactivate_self(app, admin):                       # prevents lock-out
    uid = user_id(app, "boss")
    page = admin.post(f"/admin/users/{uid}/active", data={"active": "0"}, follow_redirects=True).data
    assert b"cannot deactivate your own account" in page
    assert admin.get("/admin/").status_code == 200


def test_reset_password_and_unlock(app, admin):                          # FR-04
    add_user(app, "recep", "receptionist", "Reception@123")
    c = app.test_client()
    for _ in range(3):
        login(c, "recep", "wrongpass1")
    assert b"Too many failed attempts" in login(c, "recep", "Reception@123").data      # locked
    uid = user_id(app, "recep")
    admin.post(f"/admin/users/{uid}/password", data={"password": "BrandNew123"})
    assert login(app.test_client(), "recep", "BrandNew123").status_code == 302          # new password works
    assert b"Invalid" in login(app.test_client(), "recep", "Reception@123").data        # old one does not


def test_unlock_button_clears_lock(app, admin):                          # FR-04
    add_user(app, "recep", "receptionist", "Reception@123")
    for _ in range(3):
        login(app.test_client(), "recep", "wrongpass1")
    admin.post(f"/admin/users/{user_id(app, 'recep')}/unlock")
    assert login(app.test_client(), "recep", "Reception@123").status_code == 302


def test_short_reset_password_rejected(app, admin):                      # NFR-07
    add_user(app, "recep", "receptionist", "Reception@123")
    page = admin.post(f"/admin/users/{user_id(app, 'recep')}/password", data={"password": "abc"},
                      follow_redirects=True).data
    assert b"at least 8 characters" in page
    assert login(app.test_client(), "recep", "Reception@123").status_code == 302


def test_add_doctor_appears_for_patients(app, admin):                    # FR-23
    admin.post("/admin/doctors/new", data={"full_name": "Dr. New", "specialty": "Dermatology",
                                           "consultation_fee": "120", "username": "dr.new", "password": "Doctor@123"})
    assert login(app.test_client(), "dr.new", "Doctor@123").headers["Location"].endswith("/doctor")
    patient = app.test_client(); register(patient); login(patient)
    page = patient.get("/doctors").data
    assert b"Dr. New" in page and b"Dermatology" in page and b"120.00" in page


def test_edit_doctor_specialty_and_fee(app, admin):                      # FR-23
    admin.post("/admin/doctors/new", data={"full_name": "Dr. New", "specialty": "Dermatology",
                                           "consultation_fee": "120", "username": "dr.new", "password": "Doctor@123"})
    with app.app_context():
        did = get_db().execute("SELECT id FROM doctors").fetchone()["id"]
    admin.post(f"/admin/doctors/{did}/edit", data={"full_name": "Dr. New", "specialty": "Cardiology",
                                                   "consultation_fee": "250.50"})
    with app.app_context():
        row = get_db().execute("SELECT specialty, consultation_fee FROM doctors WHERE id = ?", (did,)).fetchone()
    assert (row["specialty"], row["consultation_fee"]) == ("Cardiology", 250.5)


def test_doctor_form_validation(app, admin):                             # NFR-07
    page = admin.post("/admin/doctors/new", data={"full_name": "", "specialty": "", "consultation_fee": "-1",
                                                  "username": "x", "password": "y"}).data
    assert b"name is required" in page and b"Specialty is required" in page and b"valid consultation fee" in page
    with app.app_context():
        assert get_db().execute("SELECT COUNT(*) FROM doctors").fetchone()[0] == 0


def test_deactivated_doctor_hidden_and_not_bookable(app, admin):         # FR-04 / FR-30
    admin.post("/admin/doctors/new", data={"full_name": "Dr. Gone", "specialty": "General",
                                           "consultation_fee": "10", "username": "dr.gone", "password": "Doctor@123"})
    with app.app_context():
        did = get_db().execute("SELECT id FROM doctors").fetchone()["id"]
    admin.post(f"/admin/users/{user_id(app, 'dr.gone')}/active", data={"active": "0"})
    patient = app.test_client(); register(patient); login(patient)
    assert b"Dr. Gone" not in patient.get("/doctors").data
    assert b"Dr. Gone" not in patient.get("/appointments/book").data
    page = patient.post("/appointments/book", data={"doctor_id": did, "date": "2999-01-01", "slot": "09:00"},
                        follow_redirects=True).data
    with app.app_context():
        assert get_db().execute("SELECT COUNT(*) FROM appointments").fetchone()[0] == 0


def test_audit_log_shows_admin_actions_and_record_access(app, admin):    # FR-24
    admin.post("/admin/users/new", data={"username": "newrecep", "password": "Secret123", "role": "receptionist"})
    page = admin.get("/admin/audit").data
    assert b"CREATE_USER newrecep" in page and b"boss" in page


def test_audit_log_filter_by_patient(app, admin):                        # FR-24
    register(app.test_client())
    with app.app_context():
        db = get_db()
        pid = db.execute("SELECT id FROM patients").fetchone()["id"]
        uid = db.execute("SELECT id FROM users WHERE username = 'boss'").fetchone()["id"]
        db.execute("INSERT INTO audit_log (user_id, action, patient_id, timestamp) "
                   "VALUES (?, 'VIEW_RECORD', ?, '2030-01-01T10:00:00')", (uid, pid))
        db.commit()
    assert b"VIEW_RECORD" in admin.get(f"/admin/audit?patient_id={pid}").data
    assert b"VIEW_RECORD" not in admin.get("/admin/audit?patient_id=9999").data


def test_user_list_filter_by_role(app, admin):
    register(app.test_client())
    add_user(app, "recep", "receptionist", "Reception@123")
    page = admin.get("/admin/users?role=receptionist").data
    assert b"recep" in page and b"tester" not in page
