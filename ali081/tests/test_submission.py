"""Isolated acceptance tests for the submitted application (no real records)."""

import re
from datetime import timedelta

import pytest
from flask_migrate import upgrade

from mediflow import create_app
from mediflow.models import (
    Appointment,
    DoctorProfile,
    DoctorSlot,
    Invoice,
    Payment,
    User,
)
from mediflow.routes.auth import create_account
from mediflow.utils.time import clinic_today

PASSWORD = "Demo-only-password-2026"


@pytest.fixture()
def app(tmp_path):
    # Always use a new temporary SQLite database, never a local MySQL database.
    app = create_app(
        "testing",
        load_env=False,
        environ={"TEST_DATABASE_URL": f"sqlite:///{tmp_path / 'test.sqlite'}"},
    )
    with app.app_context():
        upgrade()
        create_account("Demo Admin", "admin@example.test", PASSWORD, "administrator")
    yield app


def submit(client, path, data, form_path=None):
    page = client.get(form_path or path)
    assert page.status_code == 200, (path, page.status_code)
    token = re.search(rb'name="csrf_token"\s+value="([^"]+)"', page.data)
    assert token, path
    return client.post(path, data={**data, "csrf_token": token[1].decode()})


def login(client, email, password=PASSWORD):
    response = submit(client, "/login", {"email": email, "password": password})
    assert response.status_code == 302
    assert client.get("/dashboard", follow_redirects=True).status_code == 200


def staff(client, name, role, **extra):
    return submit(
        client,
        "/hospital/staff",
        {
            "action": "create",
            "full_name": name,
            "email": f"{name}@example.test",
            "password": PASSWORD,
            "confirm_password": PASSWORD,
            "role": role,
            **extra,
        },
    )


def register(client, name):
    assert (
        submit(
            client,
            "/register",
            {
                "full_name": name,
                "email": f"{name}@example.test",
                "password": PASSWORD,
                "confirm": PASSWORD,
            },
        ).status_code
        == 302
    )
    login(client, f"{name}@example.test")


def test_public_and_security(app):
    client = app.test_client()
    for url in ("/", "/login", "/register", "/health", "/static/css/mediflow.css"):
        assert client.get(url).status_code == 200
    assert client.get("/hospital/staff").status_code == 302
    assert client.post("/register", data={}).status_code == 400
    assert (
        submit(
            client,
            "/register",
            {
                "role": "administrator",
                "full_name": "Fake admin",
                "email": "fake@example.test",
                "password": PASSWORD,
                "confirm": PASSWORD,
            },
        ).status_code
        == 400
    )
    assert client.get("/does-not-exist").status_code == 404
    assert "Content-Security-Policy" in client.get("/").headers


def test_staff_management(app):
    admin = app.test_client()
    login(admin, "admin@example.test")
    assert submit(admin, "/hospital/departments", {"name": "General"}).status_code == 302
    assert (
        staff(admin, "invalid", "doctor", department_id=999, specialty="Demo").status_code == 400
    )
    assert staff(admin, "doctor", "doctor", department_id=1, specialty="Demo").status_code == 302
    assert staff(admin, "desk", "receptionist").status_code == 302
    assert staff(admin, "desk", "receptionist").status_code == 400
    assert staff(admin, "other", "administrator").status_code == 400
    page = admin.get("/hospital/staff?role=doctor&q=doctor")
    assert page.status_code == 200 and b"doctor@example.test" in page.data
    assert b"desk@example.test" not in page.data
    with app.app_context():
        assert User.query.filter_by(email="invalid@example.test").first() is None
        doctor = User.query.filter_by(email="doctor@example.test").one()
        assert doctor.doctor_profile.specialty == "Demo"
        assert doctor.password_hash != PASSWORD
        uid = doctor.id
    path = f"/hospital/staff/{uid}/edit"
    assert (
        submit(
            admin,
            path,
            {
                "full_name": "Updated doctor",
                "email": "doctor@example.test",
                "department_id": 1,
                "specialty": "General",
            },
        ).status_code
        == 302
    )
    assert (
        submit(
            admin,
            f"/hospital/staff/{uid}/reset-password",
            {
                "password": "New-demo-password-2026",
                "confirm_password": "New-demo-password-2026",
            },
            form_path=path,
        ).status_code
        == 302
    )
    doctor_client = app.test_client()
    login(doctor_client, "doctor@example.test", "New-demo-password-2026")
    assert doctor_client.get("/hospital/staff").status_code == 403
    assert (
        submit(admin, "/hospital/staff", {"action": "toggle", "user_id": uid}).status_code == 302
    )
    assert doctor_client.get("/dashboard").status_code == 302
    assert b"doctor@example.test" in admin.get("/hospital/staff?status=inactive").data


def test_complete_hospital_workflow(app):
    admin, doctor, desk, patient, other = [app.test_client() for _ in range(5)]
    login(admin, "admin@example.test")
    assert submit(admin, "/hospital/departments", {"name": "General"}).status_code == 302
    assert staff(admin, "doctor", "doctor", department_id=1, specialty="Demo").status_code == 302
    assert staff(admin, "desk", "receptionist").status_code == 302
    login(doctor, "doctor@example.test")
    login(desk, "desk@example.test")
    register(patient, "patient")
    register(other, "other")
    assert submit(patient, "/hospital/my-profile", {"phone": "000"}).status_code == 302
    assert submit(other, "/hospital/my-profile", {"phone": ""}).status_code == 302
    assert submit(desk, "/hospital/patients", {"full_name": "Walk-in demo"}).status_code == 302
    with app.app_context():
        doctor_id = DoctorProfile.query.one().id
        day = clinic_today() + timedelta(days=2)
    assert (
        submit(
            doctor,
            "/hospital/availability",
            {
                "doctor_id": doctor_id,
                "starts_at": f"{day}T09:00",
                "ends_at": f"{day}T10:00",
            },
        ).status_code
        == 302
    )
    with app.app_context():
        slots = DoctorSlot.query.order_by(DoctorSlot.starts_at).all()
        assert len(slots) == 2
        slot_id = slots[0].id
    for c, urls in (
        (admin, ["/hospital/doctors", "/hospital/availability", "/billing/"]),
        (doctor, ["/hospital/doctors", "/appointments/", "/clinical/"]),
        (desk, ["/hospital/patients", "/appointments/", "/billing/"]),
        (
            patient,
            [
                "/hospital/doctors",
                "/hospital/availability",
                "/appointments/",
                "/clinical/",
                "/billing/",
            ],
        ),
    ):
        for url in urls:
            assert c.get(url).status_code == 200, url
    assert submit(patient, "/appointments/", {"slot_id": slot_id}).status_code == 302
    assert submit(other, "/appointments/", {"slot_id": slot_id}).status_code == 400
    with app.app_context():
        aid = Appointment.query.one().id
    assert submit(other, f"/appointments/{aid}/cancel", {}, "/appointments/").status_code == 403
    assert submit(patient, f"/appointments/{aid}/cancel", {}, "/appointments/").status_code == 302
    assert submit(patient, "/appointments/", {"slot_id": slot_id}).status_code == 302
    with app.app_context():
        aid = Appointment.query.filter_by(status="booked").one().id
    assert submit(desk, f"/appointments/{aid}/check-in", {}, "/appointments/").status_code == 302
    assert other.get(f"/clinical/{aid}").status_code == 404
    assert (
        submit(
            doctor,
            f"/clinical/{aid}",
            {
                "symptoms": "Fictional symptom",
                "diagnosis": "Demo diagnosis",
                "notes": "Demo note",
                "medication": ["Demo medication"],
                "instructions": ["Demo instructions"],
            },
        ).status_code
        == 302
    )
    assert b"Demo diagnosis" in patient.get(f"/clinical/{aid}").data
    assert other.get(f"/clinical/{aid}").status_code == 404
    with app.app_context():
        invoice = Invoice.query.one()
        iid = invoice.id
        assert str(invoice.amount) == "100.00"
    assert submit(other, f"/billing/{iid}/pay", {}, "/billing/").status_code == 404
    assert submit(patient, f"/billing/{iid}/pay", {}, "/billing/").status_code == 302
    assert submit(patient, f"/billing/{iid}/pay", {}, "/billing/").status_code == 409
    with app.app_context():
        assert Payment.query.count() == 1
    result = app.test_cli_runner().invoke(args=["audit-data"])
    assert result.exit_code == 0, result.output
    assert "PASS" in result.output
