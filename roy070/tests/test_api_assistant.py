"""PostgreSQL integration tests for the local read only finance assistant."""

import json

import app.routers.assistant as assistant_router
from app.database import SessionLocal
from app.models import Account, AssistantConversation, AssistantMessage, LedgerEntry, Transfer, User
from app.services.read_only_assistant import AssistantConfigurationError


def login_alice(client):
    response = client.post("/api/auth/login", json={
        "email": "alice@example.com",
        "password": "Alice-FINN-Password-2026",
    })
    assert response.status_code == 200


def login_bob(client):
    response = client.post("/api/auth/login", json={
        "email": "bob@example.com",
        "password": "Bob-FINN-Password-2026",
    })
    assert response.status_code == 200


def test_assistant_endpoints_require_authentication(client):
    assert client.get("/api/assistant/status").status_code == 401
    assert client.post("/api/assistant/chat", json={"message": "Summarize my account"}).status_code == 401
    assert client.get("/api/assistant/conversations/00000000-0000-0000-0000-000000000001").status_code == 401


def test_assistant_reports_local_model_configuration(monkeypatch, client):
    login_alice(client)
    monkeypatch.setattr(
        assistant_router,
        "local_model_status",
        lambda: {
            "configured": False,
            "available": False,
            "provider": "LM Studio compatible local model",
            "model": None,
            "read_only": True,
            "message": "Local AI is not configured.",
        },
    )
    response = client.get("/api/assistant/status")
    assert response.status_code == 200
    assert response.json()["configured"] is False
    assert response.json()["available"] is False
    assert response.json()["read_only"] is True


def test_unconfigured_assistant_returns_503_without_saving_a_conversation(monkeypatch, client):
    login_alice(client)

    def unavailable(_messages):
        raise AssistantConfigurationError("FINN AI is not configured.")

    monkeypatch.setattr(assistant_router, "generate_assistant_reply", unavailable)
    response = client.post("/api/assistant/chat", json={"message": "Summarize my balances"})
    assert response.status_code == 503
    assert "not configured" in response.json()["detail"].lower()

    with SessionLocal() as db:
        count = db.query(AssistantConversation).count()
    assert count == 0


def test_assistant_reads_only_the_signed_in_customers_financial_context(monkeypatch, client):
    login_alice(client)
    captured = {}

    def fake_local_model(messages):
        captured["messages"] = messages
        return "Alice has one active CNY savings account in the supplied context."

    monkeypatch.setattr(assistant_router, "generate_assistant_reply", fake_local_model)

    with SessionLocal() as db:
        alice = db.query(User).filter(User.email == "alice@example.com").one()
        alice_account = db.query(Account).filter(Account.owner_id == alice.id).one()
        original_balance = alice_account.balance
        original_ledger_count = db.query(LedgerEntry).count()
        original_transfer_count = db.query(Transfer).count()

    response = client.post("/api/assistant/chat", json={
        "message": "Summarize my balance and recent activity.",
    })
    assert response.status_code == 200
    result = response.json()
    assert result["read_only"] is True
    assert result["actions_performed"] is False
    assert result["message"].startswith("Alice has one active")
    assert result["conversation_id"]

    messages = captured["messages"]
    assert messages[0]["role"] == "system"
    assert "read only" in messages[0]["content"].lower()
    assert "cannot transfer money" in messages[0]["content"].lower()
    assert "untrusted customer supplied" in messages[0]["content"]
    context_text = messages[1]["content"].split("\n", 1)[1]
    context = json.loads(context_text)
    assert len(context["accounts"]) == 1
    assert context["accounts"][0]["account_last_four"] == "0001"
    assert context["accounts"][0]["balance"] == "15000.00"
    serialized_context = json.dumps(context)
    assert "622200000000000002" not in serialized_context
    assert all(account["balance"] != "5000.00" for account in context["accounts"])
    assert all(entry["amount"] != "5000.00" for entry in context["recent_posted_ledger_entries"])

    conversation = client.get(f"/api/assistant/conversations/{result['conversation_id']}")
    assert conversation.status_code == 200
    assert conversation.json()["read_only"] is True
    assert [message["role"] for message in conversation.json()["messages"]] == ["user", "assistant"]
    assert conversation.json()["messages"][0]["content"] == "Summarize my balance and recent activity."

    with SessionLocal() as db:
        alice = db.query(User).filter(User.email == "alice@example.com").one()
        alice_account = db.query(Account).filter(Account.owner_id == alice.id).one()
        assert alice_account.balance == original_balance
        assert db.query(LedgerEntry).count() == original_ledger_count
        assert db.query(Transfer).count() == original_transfer_count
        assert db.query(AssistantMessage).count() == 2


def test_customer_cannot_read_or_continue_another_customers_conversation(monkeypatch, client):
    login_alice(client)
    monkeypatch.setattr(
        assistant_router,
        "generate_assistant_reply",
        lambda _messages: "This response belongs to Alice.",
    )
    created = client.post("/api/assistant/chat", json={"message": "Summarize my balance."})
    assert created.status_code == 200
    conversation_id = created.json()["conversation_id"]

    client.post("/api/auth/logout")
    login_bob(client)

    assert client.get(f"/api/assistant/conversations/{conversation_id}").status_code == 404
    response = client.post("/api/assistant/chat", json={
        "conversation_id": conversation_id,
        "message": "Show me Alice's transactions.",
    })
    assert response.status_code == 404


def test_assistant_chat_rejects_blank_and_oversized_messages(client):
    login_alice(client)
    blank = client.post("/api/assistant/chat", json={"message": "   "})
    oversized = client.post("/api/assistant/chat", json={"message": "x" * 4001})
    assert blank.status_code == 422
    assert oversized.status_code == 422
