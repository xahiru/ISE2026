from app.db import get_db
from app.models import (
    create_user,
    get_user_by_username,
    get_account_by_user_id,
    add_beneficiary,
    get_beneficiaries,
    transfer_funds,
    transfer_to_account,
)


def _setup_two_users(app):
    with app.app_context():
        create_user("alice", "Alice Tan", "password123", 1000.00)
        create_user("bob", "Bob Lim", "password123", 200.00)

        alice = get_user_by_username("alice")
        bob = get_user_by_username("bob")
        alice_account = get_account_by_user_id(alice["id"])
        bob_account = get_account_by_user_id(bob["id"])

        # Alice saves Bob as beneficiary
        add_beneficiary(alice["id"], "Bob Lim", bob_account["account_number"])
        beneficiary = get_beneficiaries(alice["id"])[0]

        return {
            "alice_id": alice["id"],
            "bob_id": bob["id"],
            "alice_account_id": alice_account["id"],
            "alice_account_number": alice_account["account_number"],
            "bob_account_id": bob_account["id"],
            "bob_account_number": bob_account["account_number"],
            "beneficiary_id": beneficiary["id"],
        }


def test_transfer_happy_path(app):
    data = _setup_two_users(app)

    with app.app_context():
        ok, message = transfer_funds(data["alice_id"], data["beneficiary_id"], 150.00)
        assert ok is True
        assert "success" in message.lower()

        alice_account = get_account_by_user_id(data["alice_id"])
        bob_account = get_account_by_user_id(data["bob_id"])
        assert alice_account["balance"] == 850.00
        assert bob_account["balance"] == 350.00

        db = get_db()
        txs = db.execute("SELECT * FROM transactions ORDER BY id").fetchall()
        # 2 initial deposits + 2 transfer records (out/in) = 4
        assert len(txs) == 4
        transfer_types = sorted([t["type"] for t in txs if t["type"].startswith("TRANSFER")])
        assert transfer_types == ["TRANSFER_IN", "TRANSFER_OUT"]


def test_transfer_insufficient_funds(app):
    data = _setup_two_users(app)

    with app.app_context():
        ok, message = transfer_funds(data["alice_id"], data["beneficiary_id"], 5000.00)
        assert ok is False
        assert "insufficient funds" in message.lower()

        alice_account = get_account_by_user_id(data["alice_id"])
        bob_account = get_account_by_user_id(data["bob_id"])
        assert alice_account["balance"] == 1000.00
        assert bob_account["balance"] == 200.00

        db = get_db()
        transfer_count = db.execute(
            "SELECT COUNT(*) AS c FROM transactions WHERE type IN ('TRANSFER_IN','TRANSFER_OUT')"
        ).fetchone()["c"]
        assert transfer_count == 0


def test_transfer_invalid_amount(app):
    data = _setup_two_users(app)

    with app.app_context():
        # The model expects numeric amount; validation of <=0 is enforced at route level,
        # but we also verify the system rejects/guards bad values in practice.
        # Negative amount should not create a valid transfer.
        try:
            ok, message = transfer_funds(data["alice_id"], data["beneficiary_id"], -50.00)
            # If function returns, it must indicate failure.
            assert ok is False
        except Exception:
            # An exception is also acceptable as long as no balances changed.
            pass

        alice_account = get_account_by_user_id(data["alice_id"])
        bob_account = get_account_by_user_id(data["bob_id"])
        assert alice_account["balance"] == 1000.00
        assert bob_account["balance"] == 200.00

        db = get_db()
        transfer_count = db.execute(
            "SELECT COUNT(*) AS c FROM transactions WHERE type IN ('TRANSFER_IN','TRANSFER_OUT')"
        ).fetchone()["c"]
        assert transfer_count == 0


def test_transfer_nonexistent_beneficiary(app):
    data = _setup_two_users(app)

    with app.app_context():
        ok, message = transfer_funds(data["alice_id"], 99999, 50.00)
        assert ok is False
        assert "beneficiary not found" in message.lower()

        alice_account = get_account_by_user_id(data["alice_id"])
        bob_account = get_account_by_user_id(data["bob_id"])
        assert alice_account["balance"] == 1000.00
        assert bob_account["balance"] == 200.00


def test_direct_transfer_happy_path(app):
    data = _setup_two_users(app)

    with app.app_context():
        ok, message = transfer_to_account(
            data["alice_id"], data["bob_account_number"], 150.00
        )
        assert ok is True
        assert "success" in message.lower()

        alice_account = get_account_by_user_id(data["alice_id"])
        bob_account = get_account_by_user_id(data["bob_id"])
        assert alice_account["balance"] == 850.00
        assert bob_account["balance"] == 350.00

        db = get_db()
        out_tx = db.execute(
            "SELECT * FROM transactions WHERE type = 'TRANSFER_OUT'"
        ).fetchone()
        assert out_tx is not None
        assert "Bob Lim" in out_tx["description"]
        assert data["bob_account_number"] in out_tx["description"]


def test_direct_transfer_rejects_own_account(app):
    data = _setup_two_users(app)

    with app.app_context():
        ok, message = transfer_to_account(
            data["alice_id"], data["alice_account_number"], 50.00
        )
        assert ok is False
        assert "own account" in message.lower()


def test_direct_transfer_rejects_unknown_account(app):
    data = _setup_two_users(app)

    with app.app_context():
        ok, message = transfer_to_account(data["alice_id"], "00000000", 50.00)
        assert ok is False
        assert "does not exist" in message.lower()


def test_direct_transfer_insufficient_funds(app):
    data = _setup_two_users(app)

    with app.app_context():
        ok, message = transfer_to_account(
            data["alice_id"], data["bob_account_number"], 5000.00
        )
        assert ok is False
        assert "insufficient funds" in message.lower()

        alice_account = get_account_by_user_id(data["alice_id"])
        bob_account = get_account_by_user_id(data["bob_id"])
        assert alice_account["balance"] == 1000.00
        assert bob_account["balance"] == 200.00


def test_direct_transfer_via_route(client, app):
    data = _setup_two_users(app)
    with client.session_transaction() as sess:
        sess["user_id"] = data["alice_id"]

    response = client.post(
        "/transfer",
        data={
            "mode": "account",
            "account_number": data["bob_account_number"],
            "amount": "75.00",
        },
        follow_redirects=True,
    )
    assert response.status_code == 200
    assert b"Transfer completed successfully" in response.data

    with app.app_context():
        alice_account = get_account_by_user_id(data["alice_id"])
        bob_account = get_account_by_user_id(data["bob_id"])
        assert alice_account["balance"] == 925.00
        assert bob_account["balance"] == 275.00
