"""Test cases for registration, login, logout and patient access.
Each test names the requirement it checks."""
from conftest import login, register
from db import get_db


def test_register_creates_patient_with_id(client, app):            # FR-26, FR-27
    response = register(client)
    assert response.status_code == 302
    with app.app_context():
        row = get_db().execute("SELECT id FROM patients WHERE full_name = 'Test Patient'").fetchone()
        assert row is not None and row["id"] >= 1


def test_password_is_stored_hashed(client, app):                    # NFR-01
    register(client)
    with app.app_context():
        stored = get_db().execute("SELECT password_hash FROM users WHERE username = 'tester'").fetchone()
        assert stored["password_hash"] != "Secret123"
        assert stored["password_hash"].startswith(("scrypt:", "pbkdf2:"))


def test_duplicate_username_rejected(client):                       # UC-04 alt 4a
    register(client)
    response = register(client)
    assert response.status_code == 200
    assert b"already taken" in response.data


def test_short_password_rejected(client):                           # UC-04 alt 4b
    response = register(client, password="abc", confirm="abc")
    assert response.status_code == 200
    assert b"at least 8 characters" in response.data


def test_missing_phone_rejected(client):                            # NFR-07
    response = register(client, phone="")
    assert b"Phone number is required" in response.data


def test_login_success_opens_dashboard(client):                     # FR-01, UC-04 step 7
    register(client)
    response = login(client)
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/dashboard")
    assert b"Welcome, Test Patient" in client.get("/dashboard").data


def test_wrong_password_shows_error(client):                        # UC-04 alt 7a
    register(client)
    response = login(client, password="WrongPass1")
    assert response.status_code == 200
    assert b"Invalid username or password" in response.data


def test_account_locks_after_three_failures(client):                # UC-04 alt 7b
    register(client)
    for _ in range(3):
        response = login(client, password="WrongPass1")
    assert b"locked" in response.data
    # even the correct password is refused while locked
    response = login(client)
    assert response.status_code == 200
    assert b"Too many failed attempts" in response.data


def test_dashboard_requires_login(client):                          # NFR-02
    response = client.get("/dashboard")
    assert response.status_code == 302
    assert "/login" in response.headers["Location"]


def test_logout_ends_session(client):                               # FR-03, NFR-03
    register(client)
    login(client)
    client.get("/logout")
    response = client.get("/dashboard")
    assert response.status_code == 302
    assert "/login" in response.headers["Location"]


def test_patient_cannot_see_another_patients_data(client, app):     # FR-33
    register(client, username="first", full_name="First Patient")
    register(client, username="second", full_name="Second Patient", phone="13911111111")
    login(client, username="first")
    page = client.get("/dashboard").data
    assert b"First Patient" in page
    assert b"Second Patient" not in page


def test_profile_update(client):                                    # FR-29
    register(client)
    login(client)
    client.post("/profile", data={"full_name": "New Name", "phone": "13922222222", "address": "Kunming"})
    assert b"New Name" in client.get("/profile").data
