"""Password, opaque session-token and Firebase ID-token verification helpers."""

import hashlib
import secrets
from datetime import datetime, timezone
import bcrypt
from fastapi import HTTPException, status
from app.config import get_settings


def hash_password(password: str) -> str:
    encoded = password.encode("utf-8")
    if len(encoded) > 72:
        raise ValueError("Password must be at most 72 bytes when encoded as UTF-8")
    return bcrypt.hashpw(encoded, bcrypt.gensalt(rounds=12)).decode("utf-8")


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("utf-8"))
    except (ValueError, TypeError):
        return False


def issue_session_token() -> str:
    return secrets.token_urlsafe(48)


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def verify_firebase_id_token(id_token: str) -> dict:
    """Verify a Firebase client ID token with Firebase Admin SDK; never trust client claims."""
    settings = get_settings()
    if not settings.firebase_project_id:
        raise HTTPException(status_code=503, detail="Firebase verification is not configured")
    try:
        import firebase_admin
        from firebase_admin import auth, credentials

        try:
            firebase_app = firebase_admin.get_app("finn")
        except ValueError:
            options = {"projectId": settings.firebase_project_id}
            try:
                # Preferred in hosted environments: the full service-account JSON
                # is injected as a secret environment variable. Local development
                # still uses Application Default Credentials when that value is empty.
                service_account_json = getattr(settings, "firebase_service_account_json", "")
                if service_account_json:
                    import json
                    credential = credentials.Certificate(json.loads(service_account_json))
                else:
                    credential = credentials.ApplicationDefault()
                firebase_app = firebase_admin.initialize_app(credential, options, name="finn")
            except Exception as exc:
                raise RuntimeError("Firebase Admin credentials are unavailable") from exc
        claims = auth.verify_id_token(id_token, app=firebase_app, check_revoked=True)
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid Firebase identity token") from exc

    if not claims.get("email") or not claims.get("email_verified"):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Verified Firebase email is required")
    auth_time = claims.get("auth_time")
    if not isinstance(auth_time, int):
        raise HTTPException(status_code=401, detail="Firebase authentication time is missing")
    age_seconds = datetime.now(timezone.utc).timestamp() - auth_time
    if age_seconds < -60 or age_seconds > 300:
        raise HTTPException(status_code=401, detail="Please complete email-link verification again")
    return claims