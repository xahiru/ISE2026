from app.db import get_db
from app.models import (
    create_user,
    get_user_by_username,
    get_account_by_user_id,
    get_transactions_for_account,
    deposit_funds,
)


def _setup_user(app, initial_deposit=100.00):
    with app.app_context():
        create_user("carol", "Carol Ng", "password123", initial_deposit)
        user = get_user_by_username("carol")
        account = get_account_by_user_id(user["id"])
        return {"user_id": user["id"], "account_id": account["id"]}


def test_deposit_happy_path(app):
    data = _setup_user(app)

    with app.app_context():
        ok, message = deposit_funds(data["user_id"], 250.00)
        assert ok is True
        assert "completed successfully" in message.lower()

        account = get_account_by_user_id(data["user_id"])
        assert account["balance"] == 350.00

        transactions = get_transactions_for_account(data["account_id"])
        deposits = [tx for tx in transactions if tx["type"] == "DEPOSIT"]
        # One initial deposit from registration plus the new deposit
        assert len(deposits) == 2
        assert any(tx["amount"] == 250.00 and tx["description"] == "Deposit" for tx in deposits)


def test_deposit_rejects_invalid_amount(app):
    data = _setup_user(app)

    with app.app_context():
        for amount in (0, -50):
            ok, message = deposit_funds(data["user_id"], amount)
            assert ok is False
            assert "greater than zero" in message.lower()

        account = get_account_by_user_id(data["user_id"])
        assert account["balance"] == 100.00

        db = get_db()
        deposit_count = db.execute(
            "SELECT COUNT(*) AS c FROM transactions WHERE type = 'DEPOSIT'"
        ).fetchone()["c"]
        assert deposit_count == 1


def test_deposit_via_route(client, app):
    data = _setup_user(app)
    with client.session_transaction() as sess:
        sess["user_id"] = data["user_id"]

    response = client.post(
        "/deposit",
        data={"amount": "500.00"},
        follow_redirects=True,
    )
    assert response.status_code == 200
    assert b"Deposit of $500.00 completed successfully" in response.data

    with app.app_context():
        account = get_account_by_user_id(data["user_id"])
        assert account["balance"] == 600.00

        db = get_db()
        deposit_count = db.execute(
            "SELECT COUNT(*) AS c FROM transactions WHERE type = 'DEPOSIT'"
        ).fetchone()["c"]
        assert deposit_count == 2


def test_deposit_route_rejects_invalid_amount(client, app):
    data = _setup_user(app)
    with client.session_transaction() as sess:
        sess["user_id"] = data["user_id"]

    response = client.post(
        "/deposit",
        data={"amount": "-20.00"},
        follow_redirects=True,
    )
    assert response.status_code == 200
    assert b"Amount must be greater than zero" in response.data

    with app.app_context():
        account = get_account_by_user_id(data["user_id"])
        assert account["balance"] == 100.00
