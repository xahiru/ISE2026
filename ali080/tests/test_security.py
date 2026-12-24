"""Test cases for the security features added for deployment:
CSRF protection, session settings and production configuration."""
import glob
import os
import re

import pytest

from app import create_app
from db import init_db

TEMPLATES = os.path.join(os.path.dirname(__file__), "..", "src", "templates")
FORM_FIELDS = {"full_name": "Test Patient", "username": "tester", "password": "Secret123",
               "confirm": "Secret123", "phone": "13900000000",
               "date_of_birth": "1999-05-05", "gender": "Female"}


@pytest.fixture
def csrf_app(tmp_path):
    """An app with CSRF protection switched ON (the other tests switch it off)."""
    app = create_app({"TESTING": True, "SECRET_KEY": "test", "DATABASE": str(tmp_path / "csrf.sqlite")})
    with app.app_context():
        init_db()
    return app


def token_from(client, url):
    page = client.get(url).data.decode()
    return re.search(r'name="csrf_token" value="([0-9a-f]+)"', page).group(1)


def register_and_login(client):
    client.post("/register", data=dict(FORM_FIELDS, csrf_token=token_from(client, "/register")))
    return client.post("/login", data={"username": "tester", "password": "Secret123",
                                       "csrf_token": token_from(client, "/login")})


def test_post_without_token_is_rejected(csrf_app):
    response = csrf_app.test_client().post("/login", data={"username": "a", "password": "b"})
    assert response.status_code == 400
    assert b"Request not accepted" in response.data


def test_post_with_wrong_token_is_rejected(csrf_app):
    client = csrf_app.test_client()
    client.get("/login")                                   # creates the real token
    response = client.post("/login", data={"username": "a", "password": "b", "csrf_token": "forged"})
    assert response.status_code == 400


def test_post_with_valid_token_works(csrf_app):
    client = csrf_app.test_client()
    response = register_and_login(client)
    assert response.status_code == 302 and response.headers["Location"].endswith("/dashboard")


def test_logged_in_changes_need_the_token(csrf_app):
    client = csrf_app.test_client()
    register_and_login(client)
    data = {"full_name": "Hacked Name", "phone": "13911111111", "address": "x"}
    assert client.post("/profile", data=data).status_code == 400                      # forged request
    assert b"Hacked Name" not in client.get("/profile").data
    data["csrf_token"] = token_from(client, "/profile")
    assert client.post("/profile", data=data, follow_redirects=True).status_code == 200
    assert b"Hacked Name" in client.get("/profile").data                              # genuine request


def test_every_post_form_contains_the_token():
    checked = 0
    for path in glob.glob(os.path.join(TEMPLATES, "*.html")):
        html = open(path, encoding="utf-8").read()
        for form in re.finditer(r'<form\b[^>]*\bmethod="post"[^>]*>(.*?)</form>', html, re.S):
            assert "csrf_token()" in form.group(1), f"{os.path.basename(path)} has a form without CSRF token"
            checked += 1
    assert checked >= 18


def test_session_cookie_flags_and_timeout(csrf_app):
    client = csrf_app.test_client()
    response = register_and_login(client)
    cookie = response.headers.get("Set-Cookie", "")
    assert "HttpOnly" in cookie and "SameSite=Lax" in cookie
    assert "Expires=" in cookie                                       # permanent session = 30-minute timeout
    assert csrf_app.config["PERMANENT_SESSION_LIFETIME"].total_seconds() == 30 * 60


def test_production_requires_a_secret_key(monkeypatch, tmp_path):
    monkeypatch.setenv("HMS_ENV", "production")
    monkeypatch.delenv("SECRET_KEY", raising=False)
    with pytest.raises(RuntimeError):
        create_app({"DATABASE": str(tmp_path / "p.sqlite")})
    monkeypatch.setenv("SECRET_KEY", "a-long-random-value")
    assert create_app({"DATABASE": str(tmp_path / "p.sqlite")}) is not None


def test_secure_cookie_flag_from_environment(monkeypatch, tmp_path):
    monkeypatch.setenv("HMS_COOKIE_SECURE", "1")
    app = create_app({"DATABASE": str(tmp_path / "s.sqlite")})
    assert app.config["SESSION_COOKIE_SECURE"] is True


def test_database_path_can_be_set_from_environment(monkeypatch, tmp_path):
    target = str(tmp_path / "custom" / "data.sqlite")
    monkeypatch.setenv("DATABASE_PATH", target)
    app = create_app()
    assert app.config["DATABASE"] == target and os.path.isdir(os.path.dirname(target))


def test_unknown_page_shows_friendly_404(client):
    response = client.get("/no-such-page")
    assert response.status_code == 404 and b"Page not found" in response.data
