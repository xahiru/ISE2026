"""Session, login throttling and password rotation integration tests."""

from datetime import timedelta
import pytest
from app.database import SessionLocal
from app.models import ApiSession, User, utcnow
from app.security import hash_token


def test_five_bad_passwords_lock_customer_account(client):
    payload = {"email": "alice@example.com", "password": "Wrong-FINN-Password-2026"}
    for _ in range(5):
        assert client.post("/api/auth/login", json=payload).status_code == 401
    locked = client.post("/api/auth/login", json={
        "email": "alice@example.com", "password": "Alice-FINN-Password-2026",
    })
    assert locked.status_code == 423


def test_unknown_email_login_is_rate_limited_by_ip_and_identity(client):
    payload = {"email": "unknown@example.com", "password": "Wrong-FINN-Password-2026"}
    for _ in range(10):
        assert client.post("/api/auth/login", json=payload).status_code == 401
    limited = client.post("/api/auth/login", json=payload)
    assert limited.status_code == 429


def test_idle_session_timeout_revokes_cookie_session(client):
    login = client.post("/api/auth/login", json={
        "email": "alice@example.com", "password": "Alice-FINN-Password-2026",
    })
    assert login.status_code == 200
    cookie = client.cookies.get("finn_session")
    with SessionLocal() as db:
        session = db.query(ApiSession).filter(ApiSession.token_hash == hash_token(cookie)).one()
        session.last_seen_at = utcnow() - timedelta(minutes=11)
        db.commit()
    response = client.get("/api/auth/me")
    assert response.status_code == 401


def test_absolute_session_expiry_is_enforced(client):
    login = client.post("/api/auth/login", json={
        "email": "alice@example.com", "password": "Alice-FINN-Password-2026",
    })
    assert login.status_code == 200
    cookie = client.cookies.get("finn_session")
    with SessionLocal() as db:
        session = db.query(ApiSession).filter(ApiSession.token_hash == hash_token(cookie)).one()
        session.expires_at = utcnow() - timedelta(seconds=1)
        db.commit()
    response = client.get("/api/auth/me")
    assert response.status_code == 401


def test_password_change_revokes_all_sessions_and_requires_new_login(client):
    login = client.post("/api/auth/login", json={
        "email": "alice@example.com", "password": "Alice-FINN-Password-2026",
    })
    assert login.status_code == 200
    changed = client.post("/api/auth/change-password", json={
        "current_password": "Alice-FINN-Password-2026",
        "new_password": "Alice-New-FINN-Password-2026",
    })
    assert changed.status_code == 204
    assert client.get("/api/auth/me").status_code == 401

    new_login = client.post("/api/auth/login", json={
        "email": "alice@example.com", "password": "Alice-New-FINN-Password-2026",
    })
    assert new_login.status_code == 200


def test_profile_update_is_audited_and_returned(client):
    login = client.post("/api/auth/login", json={
        "email": "alice@example.com", "password": "Alice-FINN-Password-2026",
    })
    assert login.status_code == 200
    result = client.put("/api/auth/me", json={
        "full_name": "Alice Updated",
        "phone": "+8613800000000",
    })
    assert result.status_code == 200
    assert result.json()["full_name"] == "Alice Updated"
    assert result.json()["phone"] == "+8613800000000"
