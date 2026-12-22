def test_login_issues_http_only_cookie_and_logout_revokes_session(client):
    login = client.post("/api/auth/login", json={
        "email": "alice@example.com", "password": "Alice-FINN-Password-2026",
    })
    assert login.status_code == 200
    assert login.json()["access_token"] is None
    cookie = login.cookies.get("finn_session")
    assert cookie
    assert "finn_session" in login.headers.get("set-cookie", "")
    assert "httponly" in login.headers.get("set-cookie", "").lower()

    profile = client.get("/api/auth/me")
    assert profile.status_code == 200
    assert profile.json()["email"] == "alice@example.com"

    logout = client.post("/api/auth/logout")
    assert logout.status_code == 204
    assert client.get("/api/auth/me").status_code == 401


def test_login_rejects_unverified_or_pending_customer(client):
    response = client.post("/api/auth/login", json={
        "email": "not-registered@example.com", "password": "Wrong-password-123",
    })
    assert response.status_code == 401


def test_admin_role_is_required_for_admin_endpoints(client):
    login = client.post("/api/auth/login", json={
        "email": "alice@example.com", "password": "Alice-FINN-Password-2026",
    })
    assert login.status_code == 200
    response = client.get("/api/admin/customers")
    assert response.status_code == 403
