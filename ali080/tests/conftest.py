import os
import sys

import pytest

# make the modules in ../src importable
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from app import create_app  # noqa: E402
from db import init_db  # noqa: E402


@pytest.fixture
def app(tmp_path):
    app = create_app({"TESTING": True, "SECRET_KEY": "test", "CSRF_ENABLED": False,
                      "DATABASE": str(tmp_path / "test.sqlite")})
    with app.app_context():
        init_db()
    return app


@pytest.fixture
def client(app):
    return app.test_client()


GOOD_FORM = {
    "full_name": "Test Patient", "username": "tester", "password": "Secret123",
    "confirm": "Secret123", "phone": "13900000000",
    "date_of_birth": "1999-05-05", "gender": "Female",
}


def register(client, **overrides):
    data = dict(GOOD_FORM, **overrides)
    return client.post("/register", data=data, follow_redirects=False)


def login(client, username="tester", password="Secret123"):
    return client.post("/login", data={"username": username, "password": password},
                       follow_redirects=False)
