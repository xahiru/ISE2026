from datetime import timedelta
from decimal import Decimal
import time
from app.database import SessionLocal
from app.models import OperationChallenge, utcnow


def _login_customer(client):
    response = client.post("/api/auth/login", json={
        "email": "alice@example.com", "password": "Alice-FINN-Password-2026",
    })
    assert response.status_code == 200
    return client.get("/api/accounts").json()["items"][0]["id"]


def test_internal_transfer_is_atomic_and_idempotent(client):
    source_account_id = _login_customer(client)
    prepare_payload = {
        "source_account_id": source_account_id,
        "destination_account_number": "622200000000000002",
        "amount": "100.00",
        "description": "Test internal transfer",
        "idempotency_key": "test-transfer-idempotency-0001",
    }
    prepared = client.post("/api/transfers/prepare", json=prepare_payload)
    assert prepared.status_code == 200
    body = prepared.json()
    assert body["verification_required"] is False

    completed = client.post(f"/api/transfers/{body['transfer_id']}/confirm", json={})
    assert completed.status_code == 200
    assert completed.json()["status"] == "completed"

    replay = client.post("/api/transfers/prepare", json=prepare_payload)
    assert replay.status_code == 200
    assert replay.json()["status"] == "completed"

    accounts = client.get("/api/accounts").json()["items"]
    balances = {item["account_number"]: Decimal(str(item["balance"])) for item in accounts}
    assert balances["••••0001"] == Decimal("14900.00")


def test_high_value_transfer_requires_one_time_firebase_challenge(client, monkeypatch):
    source_account_id = _login_customer(client)
    prepared = client.post("/api/transfers/prepare", json={
        "source_account_id": source_account_id,
        "destination_account_number": "622200000000000002",
        "amount": "1200.00",
        "description": "Verified transfer",
        "idempotency_key": "test-transfer-email-challenge-0001",
    })
    assert prepared.status_code == 200
    challenge = prepared.json()
    assert challenge["verification_required"] is True

    bypass = client.post(f"/api/transfers/{challenge['transfer_id']}/confirm", json={})
    assert bypass.status_code == 403

    from app.routers import verification
    monkeypatch.setattr(verification, "verify_firebase_id_token", lambda token: {
        "email": "alice@example.com", "uid": "alice-firebase-uid",
        "email_verified": True, "auth_time": int(time.time()),
    })
    result = client.post("/api/verification/complete", json={
        "operation_type": "transfer", "target_id": challenge["transfer_id"],
        "challenge_id": challenge["challenge_id"], "challenge_token": challenge["challenge_token"],
        "firebase_id_token": "test-firebase-id-token",
    })
    assert result.status_code == 200
    assert result.json()["status"] == "completed"

    replay = client.post("/api/verification/complete", json={
        "operation_type": "transfer", "target_id": challenge["transfer_id"],
        "challenge_id": challenge["challenge_id"], "challenge_token": challenge["challenge_token"],
        "firebase_id_token": "test-firebase-id-token",
    })
    assert replay.status_code == 409


def test_projected_daily_total_requires_email_verification(client):
    source_account_id = _login_customer(client)
    small = client.post("/api/transfers/prepare", json={
        "source_account_id": source_account_id,
        "destination_account_number": "622200000000000002",
        "amount": "700.00", "description": "First part of daily total",
        "idempotency_key": "test-daily-risk-transfer-0001",
    }).json()
    assert small["verification_required"] is False
    assert client.post(f"/api/transfers/{small['transfer_id']}/confirm", json={}).status_code == 200

    projected = client.post("/api/transfers/prepare", json={
        "source_account_id": source_account_id,
        "destination_account_number": "622200000000000002",
        "amount": "400.00", "description": "Crossing daily risk threshold",
        "idempotency_key": "test-daily-risk-transfer-0002",
    }).json()
    assert projected["verification_required"] is True
    direct = client.post(f"/api/transfers/{projected['transfer_id']}/confirm", json={})
    assert direct.status_code == 403



def test_expired_daily_risk_challenge_cannot_be_bypassed(client):
    source_account_id = _login_customer(client)
    first = client.post("/api/transfers/prepare", json={
        "source_account_id": source_account_id,
        "destination_account_number": "622200000000000002",
        "amount": "700.00",
        "description": "Below individual threshold",
        "idempotency_key": "test-expired-daily-risk-0001",
    }).json()
    assert first["verification_required"] is False
    assert client.post(f"/api/transfers/{first['transfer_id']}/confirm", json={}).status_code == 200

    second = client.post("/api/transfers/prepare", json={
        "source_account_id": source_account_id,
        "destination_account_number": "622200000000000002",
        "amount": "400.00",
        "description": "Cross daily threshold",
        "idempotency_key": "test-expired-daily-risk-0002",
    }).json()
    assert second["verification_required"] is True

    with SessionLocal() as db:
        challenge = db.get(OperationChallenge, second["challenge_id"])
        challenge.expires_at = utcnow() - timedelta(seconds=1)
        db.commit()

    # The challenge is now expired, but the transfer remains marked as requiring proof.
    bypass = client.post(f"/api/transfers/{second['transfer_id']}/confirm", json={})
    assert bypass.status_code == 403


def test_transfer_challenge_reissue_invalidates_old_email_link(client, monkeypatch):
    source_account_id = _login_customer(client)
    payload = {
        "source_account_id": source_account_id,
        "destination_account_number": "622200000000000002",
        "amount": "1200.00",
        "description": "Reissue verification link",
        "idempotency_key": "test-reissue-challenge-0001",
    }
    first = client.post("/api/transfers/prepare", json=payload).json()
    second = client.post("/api/transfers/prepare", json=payload).json()
    assert second["verification_required"] is True
    assert second["challenge_id"] != first["challenge_id"]

    from app.routers import verification
    monkeypatch.setattr(verification, "verify_firebase_id_token", lambda token: {
        "email": "alice@example.com", "uid": "alice-firebase-uid",
        "email_verified": True, "auth_time": int(time.time()),
    })
    old_link = client.post("/api/verification/complete", json={
        "operation_type": "transfer", "target_id": first["transfer_id"],
        "challenge_id": first["challenge_id"], "challenge_token": first["challenge_token"],
        "firebase_id_token": "test-firebase-id-token",
    })
    assert old_link.status_code == 409

    new_link = client.post("/api/verification/complete", json={
        "operation_type": "transfer", "target_id": second["transfer_id"],
        "challenge_id": second["challenge_id"], "challenge_token": second["challenge_token"],
        "firebase_id_token": "test-firebase-id-token",
    })
    assert new_link.status_code == 200
