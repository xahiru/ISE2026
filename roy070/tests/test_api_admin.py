"""Administrator workflow integration tests against PostgreSQL."""

from decimal import Decimal
import pytest
from app.database import SessionLocal
from app.models import Account, User


def _login_admin(client):
    result = client.post("/api/auth/login", json={
        "email": "admin@example.com",
        "password": "Admin-FINN-Password-2026",
    })
    assert result.status_code == 200
    return result


def test_admin_can_approve_only_email_verified_registration(client, monkeypatch):
    registered = client.post("/api/auth/register", json={
        "full_name": "New Customer",
        "email": "new.customer@example.com",
        "password": "New-Customer-Password-2026",
    })
    assert registered.status_code == 201
    user_id = registered.json()["id"]

    _login_admin(client)
    blocked = client.post(f"/api/admin/registrations/{user_id}/approve")
    assert blocked.status_code == 409

    from app.routers import auth
    monkeypatch.setattr(auth, "verify_firebase_id_token", lambda token: {
        "email": "new.customer@example.com",
        "uid": "new-customer-firebase",
        "email_verified": True,
        "auth_time": 1,
    })
    verified = client.post("/api/auth/verify-email", json={
        "firebase_id_token": "test-firebase-token-for-new-customer",
    })
    assert verified.status_code == 200
    approved = client.post(f"/api/admin/registrations/{user_id}/approve")
    assert approved.status_code == 200
    assert approved.json()["status"] == "active"

    with SessionLocal() as db:
        customer = db.get(User, user_id)
        account = db.query(Account).filter(Account.owner_id == user_id).one()
        assert customer.status == "active"
        assert account.balance == Decimal("0.00")

    client.post("/api/auth/logout")
    login = client.post("/api/auth/login", json={
        "email": "new.customer@example.com",
        "password": "New-Customer-Password-2026",
    })
    assert login.status_code == 200


def test_admin_can_reject_pending_registration(client):
    registered = client.post("/api/auth/register", json={
        "full_name": "Rejected Customer",
        "email": "rejected.customer@example.com",
        "password": "Rejected-Customer-Password-2026",
    })
    assert registered.status_code == 201
    user_id = registered.json()["id"]
    _login_admin(client)

    response = client.post(f"/api/admin/registrations/{user_id}/reject")
    assert response.status_code == 200
    assert response.json()["status"] == "rejected"

    client.post("/api/auth/logout")
    login = client.post("/api/auth/login", json={
        "email": "rejected.customer@example.com",
        "password": "Rejected-Customer-Password-2026",
    })
    assert login.status_code == 403


def test_admin_can_freeze_and_unfreeze_account(client):
    with SessionLocal() as db:
        account = db.query(Account).filter(Account.account_number == "622200000000000001").one()
        account_id = account.id

    _login_admin(client)
    frozen = client.post(f"/api/admin/accounts/{account_id}/freeze")
    assert frozen.status_code == 200
    assert frozen.json()["status"] == "frozen"

    unfrozen = client.post(f"/api/admin/accounts/{account_id}/unfreeze")
    assert unfrozen.status_code == 200
    assert unfrozen.json()["status"] == "active"


def test_admin_can_update_limits_and_read_persisted_values(client):
    _login_admin(client)
    invalid = client.put("/api/admin/limits", json={
        "per_transaction_limit": "1000.00",
        "daily_limit": "5000.00",
        "email_verification_threshold": "1200.00",
    })
    assert invalid.status_code == 422

    valid = client.put("/api/admin/limits", json={
        "per_transaction_limit": "15000.00",
        "daily_limit": "30000.00",
        "email_verification_threshold": "900.00",
    })
    assert valid.status_code == 200
    current = client.get("/api/admin/limits")
    assert current.status_code == 200
    assert current.json()["per_transaction_limit"] == "15000.00"
    assert current.json()["daily_limit"] == "30000.00"
    assert current.json()["email_verification_threshold"] == "900.00"


def test_admin_audit_chain_and_reconciliation_are_available(client):
    _login_admin(client)
    events = client.get("/api/admin/audit")
    chain = client.get("/api/admin/audit/verify")
    reconciliation = client.get("/api/admin/reconciliation")
    assert events.status_code == 200
    assert chain.status_code == 200
    assert chain.json()["valid"] is True
    assert reconciliation.status_code == 200
    assert reconciliation.json()["balanced"] is True


def test_customer_cannot_read_admin_accounts_or_audit(client):
    login = client.post("/api/auth/login", json={
        "email": "alice@example.com",
        "password": "Alice-FINN-Password-2026",
    })
    assert login.status_code == 200
    assert client.get("/api/admin/accounts").status_code == 403
    assert client.get("/api/admin/audit").status_code == 403


@pytest.mark.parametrize("limit", [0, -1, 1000])
def test_audit_limit_is_bounded_for_admin(client, limit):
    _login_admin(client)
    response = client.get(f"/api/admin/audit?limit={limit}")
    assert response.status_code == 200
    assert len(response.json()["items"]) <= 500
