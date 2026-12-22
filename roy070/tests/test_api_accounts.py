"""Customer account and transaction history integration tests."""

from decimal import Decimal
from app.database import SessionLocal
from app.models import Account


def _login_alice(client):
    result = client.post("/api/auth/login", json={
        "email": "alice@example.com",
        "password": "Alice-FINN-Password-2026",
    })
    assert result.status_code == 200
    return client.get("/api/accounts").json()["items"]


def test_customer_account_list_masks_account_numbers(client):
    accounts = _login_alice(client)
    assert len(accounts) == 1
    assert accounts[0]["account_number"] == "••••0001"
    assert "622200000000000001" not in str(accounts)


def test_customer_cannot_read_another_users_account(client):
    _login_alice(client)
    with SessionLocal() as db:
        foreign_account = db.query(Account).filter(
            Account.account_number == "622200000000000002"
        ).one()
        foreign_id = foreign_account.id
    response = client.get(f"/api/accounts/{foreign_id}")
    assert response.status_code == 404


def test_customer_cannot_export_another_users_statement(client):
    _login_alice(client)
    with SessionLocal() as db:
        foreign_account = db.query(Account).filter(
            Account.account_number == "622200000000000002"
        ).one()
        foreign_id = foreign_account.id
    response = client.get(f"/api/accounts/{foreign_id}/statement.csv")
    assert response.status_code == 404


def test_account_history_returns_empty_page_for_new_customer(client):
    accounts = _login_alice(client)
    response = client.get(f"/api/accounts/{accounts[0]['id']}/transactions")
    assert response.status_code == 200
    assert response.json()["items"] == []
    assert response.json()["total"] == 0
    assert response.json()["pages"] == 0


def test_account_statement_download_has_csv_content(client):
    accounts = _login_alice(client)
    response = client.get(f"/api/accounts/{accounts[0]['id']}/statement.csv")
    assert response.status_code == 200
    assert "text/csv" in response.headers["content-type"]
    assert "date_utc,reference,description" in response.text


def test_account_transaction_history_reflects_completed_transfer(client):
    accounts = _login_alice(client)
    prepared = client.post("/api/transfers/prepare", json={
        "source_account_id": accounts[0]["id"],
        "destination_account_number": "622200000000000002",
        "amount": "125.00",
        "description": "History test",
        "idempotency_key": "test-history-transfer-0001",
    }).json()
    completed = client.post(f"/api/transfers/{prepared['transfer_id']}/confirm", json={})
    assert completed.status_code == 200

    history = client.get(f"/api/accounts/{accounts[0]['id']}/transactions?page=1&page_size=5")
    assert history.status_code == 200
    assert history.json()["total"] == 1
    assert history.json()["items"][0]["description"] == "History test"
    assert Decimal(str(history.json()["items"][0]["amount"])) == Decimal("-125.00")


def test_account_history_amount_filters_are_applied(client):
    accounts = _login_alice(client)
    for index, amount in enumerate(("50.00", "150.00"), start=1):
        prepared = client.post("/api/transfers/prepare", json={
            "source_account_id": accounts[0]["id"],
            "destination_account_number": "622200000000000002",
            "amount": amount,
            "description": f"Filter test {index}",
            "idempotency_key": f"test-history-filter-{index:04d}",
        }).json()
        assert client.post(f"/api/transfers/{prepared['transfer_id']}/confirm", json={}).status_code == 200

    result = client.get(f"/api/accounts/{accounts[0]['id']}/transactions?minimum_amount=100&maximum_amount=200")
    assert result.status_code == 200
    assert result.json()["total"] == 1
    assert Decimal(result.json()["items"][0]["amount"]) == Decimal("-150.00")


def test_account_pagination_limits_page_size(client):
    accounts = _login_alice(client)
    response = client.get(f"/api/accounts/{accounts[0]['id']}/transactions?page=1&page_size=101")
    assert response.status_code == 422


def test_account_endpoints_require_authentication(client):
    assert client.get("/api/accounts").status_code == 401
    assert client.get("/api/beneficiaries").status_code == 401
    assert client.get("/api/notifications").status_code == 401


def test_untrusted_origin_cannot_perform_state_changing_request(client):
    response = client.post(
        "/api/auth/register",
        headers={"Origin": "https://attacker.example"},
        json={
            "full_name": "Bad Origin",
            "email": "bad-origin@example.com",
            "password": "Bad-Origin-Password-2026",
        },
    )
    assert response.status_code == 403
