"""Transfer notification lifecycle integration tests."""

def login(client, email, password):
    result = client.post("/api/auth/login", json={
        "email": email,
        "password": password,
    })
    assert result.status_code == 200


def test_completed_transfer_notifies_sender_and_recipient(client):
    login(client, "alice@example.com", "Alice-FINN-Password-2026")
    source = client.get("/api/accounts").json()["items"][0]
    prepared = client.post("/api/transfers/prepare", json={
        "source_account_id": source["id"],
        "destination_account_number": "622200000000000002",
        "amount": "75.00",
        "description": "Notification test transfer",
        "idempotency_key": "test-notification-transfer-0001",
    })
    assert prepared.status_code == 200
    transfer = prepared.json()
    completed = client.post(f"/api/transfers/{transfer['transfer_id']}/confirm", json={})
    assert completed.status_code == 200

    sender_notifications = client.get("/api/notifications")
    assert sender_notifications.status_code == 200
    sender_items = sender_notifications.json()["items"]
    assert any(item["title"] == "Transfer completed" for item in sender_items)

    client.post("/api/auth/logout")
    login(client, "bob@example.com", "Bob-FINN-Password-2026")
    recipient_notifications = client.get("/api/notifications")
    assert recipient_notifications.status_code == 200
    recipient_items = recipient_notifications.json()["items"]
    incoming = next(item for item in recipient_items if item["title"] == "Incoming transfer")

    marked = client.post(f"/api/notifications/{incoming['id']}/read")
    assert marked.status_code == 200
    assert marked.json()["read"] is True

    refreshed = client.get("/api/notifications")
    result = next(item for item in refreshed.json()["items"] if item["id"] == incoming["id"])
    assert result["read_at"] is not None
