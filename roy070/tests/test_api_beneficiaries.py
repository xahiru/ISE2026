"""Beneficiary API integration tests for FINN."""

import time
from app.database import SessionLocal
from app.models import Account


def login_alice(client):
    result = client.post("/api/auth/login", json={
        "email": "alice@example.com",
        "password": "Alice-FINN-Password-2026",
    })
    assert result.status_code == 200


def mock_alice_firebase(monkeypatch):
    from app.routers import verification
    monkeypatch.setattr(verification, "verify_firebase_id_token", lambda token: {
        "email": "alice@example.com",
        "uid": "alice-firebase-uid",
        "email_verified": True,
        "auth_time": int(time.time()),
    })


def prepare_bob(client):
    return client.post("/api/beneficiaries/prepare", json={
        "destination_account_number": "622200000000000002",
        "nickname": "Bob",
    })


def complete_bob(client, challenge, monkeypatch):
    mock_alice_firebase(monkeypatch)
    return client.post("/api/verification/complete", json={
        "operation_type": "beneficiary_add",
        "target_id": challenge["target_id"],
        "challenge_id": challenge["challenge_id"],
        "challenge_token": challenge["challenge_token"],
        "firebase_id_token": "test-firebase-id-token",
        "destination_account_number": "622200000000000002",
        "nickname": "Bob",
    })


def test_beneficiary_requires_email_verification_and_supports_lifecycle(client, monkeypatch):
    login_alice(client)
    prepared = prepare_bob(client)
    assert prepared.status_code == 200
    challenge = prepared.json()
    assert challenge["purpose"] == "beneficiary_add"

    result = complete_bob(client, challenge, monkeypatch)
    assert result.status_code == 200
    assert result.json()["status"] == "completed"

    listing = client.get("/api/beneficiaries")
    assert len(listing.json()["items"]) == 1
    beneficiary = listing.json()["items"][0]
    assert beneficiary["account_number"] == "••••0002"

    duplicate = prepare_bob(client)
    assert duplicate.status_code == 409

    updated = client.put(f"/api/beneficiaries/{beneficiary['id']}", json={
        "nickname": "Bob Updated",
    })
    assert updated.status_code == 200
    assert updated.json()["nickname"] == "Bob Updated"

    removed = client.delete(f"/api/beneficiaries/{beneficiary['id']}")
    assert removed.status_code == 204
    assert client.get("/api/beneficiaries").json()["items"] == []


def test_customer_cannot_add_own_account_as_beneficiary(client):
    login_alice(client)
    with SessionLocal() as db:
        own_account = db.query(Account).filter(
            Account.account_number == "622200000000000001"
        ).one()
        own_number = own_account.account_number

    response = client.post("/api/beneficiaries/prepare", json={
        "destination_account_number": own_number,
        "nickname": "Own account",
    })
    assert response.status_code == 422


def test_beneficiary_challenge_cannot_be_redirected_or_reused(client, monkeypatch):
    login_alice(client)
    challenge = prepare_bob(client).json()
    mock_alice_firebase(monkeypatch)

    wrong_target = client.post("/api/verification/complete", json={
        "operation_type": "beneficiary_add",
        "target_id": "not-the-challenge-target",
        "challenge_id": challenge["challenge_id"],
        "challenge_token": challenge["challenge_token"],
        "firebase_id_token": "test-firebase-id-token",
        "destination_account_number": "622200000000000002",
        "nickname": "Bob",
    })
    assert wrong_target.status_code == 400

    first = complete_bob(client, challenge, monkeypatch)
    assert first.status_code == 200

    replay = complete_bob(client, challenge, monkeypatch)
    assert replay.status_code == 409


def test_customer_cannot_modify_another_users_beneficiary(client, monkeypatch):
    login_alice(client)
    challenge = prepare_bob(client).json()
    completed = complete_bob(client, challenge, monkeypatch)
    assert completed.status_code == 200
    beneficiary_id = completed.json()["beneficiary_id"]

    client.post("/api/auth/logout")
    bob = client.post("/api/auth/login", json={
        "email": "bob@example.com",
        "password": "Bob-FINN-Password-2026",
    })
    assert bob.status_code == 200
    assert client.put(f"/api/beneficiaries/{beneficiary_id}", json={
        "nickname": "Unauthorized",
    }).status_code == 404
    assert client.delete(f"/api/beneficiaries/{beneficiary_id}").status_code == 404
