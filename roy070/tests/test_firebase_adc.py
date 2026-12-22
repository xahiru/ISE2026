from datetime import datetime, timezone
from types import SimpleNamespace

from app import security


def test_firebase_admin_initializes_with_application_default_credentials(monkeypatch):
    marker = object()
    created_app = object()
    calls = {"adc": 0, "initialized": None, "verified": None}

    class FakeCredentials:
        @staticmethod
        def ApplicationDefault():
            calls["adc"] += 1
            return marker

        @staticmethod
        def Certificate(_path):
            raise AssertionError("Firebase Admin must not load a service account private key")

    class FakeAuth:
        @staticmethod
        def verify_id_token(token, *, app, check_revoked):
            calls["verified"] = (token, app, check_revoked)
            return {
                "uid": "firebase-user-1",
                "email": "customer@example.com",
                "email_verified": True,
                "auth_time": int(datetime.now(timezone.utc).timestamp()),
            }

    class FakeFirebaseAdmin:
        auth = FakeAuth()
        credentials = FakeCredentials()

        @staticmethod
        def get_app(name):
            assert name == "finn"
            raise ValueError("Firebase app is not initialized")

        @staticmethod
        def initialize_app(credential, options, *, name):
            calls["initialized"] = (credential, options, name)
            return created_app

    monkeypatch.setattr(
        security,
        "get_settings",
        lambda: SimpleNamespace(firebase_project_id="finn-test-project"),
    )
    monkeypatch.setitem(__import__("sys").modules, "firebase_admin", FakeFirebaseAdmin)

    claims = security.verify_firebase_id_token("firebase-id-token")

    assert claims["uid"] == "firebase-user-1"
    assert calls["adc"] == 1
    assert calls["initialized"] == (
        marker,
        {"projectId": "finn-test-project"},
        "finn",
    )
    assert calls["verified"] == ("firebase-id-token", created_app, True)
