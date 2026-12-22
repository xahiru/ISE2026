"""Authentication and authorization dependencies for API routes."""

from datetime import datetime, timezone
from fastapi import Cookie, Depends, Header, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import ApiSession, User
from app.security import hash_token
from app.config import get_settings


def get_current_session(
    authorization: str | None = Header(default=None),
    session_cookie: str | None = Cookie(default=None, alias="finn_session"),
    db: Session = Depends(get_db),
) -> ApiSession:
    bearer_token = authorization.removeprefix("Bearer ").strip() if authorization and authorization.startswith("Bearer ") else None
    token = bearer_token or session_cookie
    if not token:
        raise HTTPException(status_code=401, detail="Authentication is required")
    session = db.scalar(select(ApiSession).where(ApiSession.token_hash == hash_token(token)))
    now = datetime.now(timezone.utc)
    if not session or session.revoked_at or session.expires_at <= now:
        raise HTTPException(status_code=401, detail="Session is invalid or expired")
    last_seen = session.last_seen_at
    if last_seen.tzinfo is None:
        last_seen = last_seen.replace(tzinfo=timezone.utc)
    if (now - last_seen).total_seconds() > get_settings().session_idle_timeout_minutes * 60:
        session.revoked_at = now
        db.commit()
        raise HTTPException(status_code=401, detail="Session expired due to inactivity")
    session.last_seen_at = now
    db.commit()
    return session


def get_current_user(
    current_session: ApiSession = Depends(get_current_session), db: Session = Depends(get_db)
) -> User:
    user = db.get(User, current_session.user_id)
    if not user or user.status != "active" or not user.email_verified:
        raise HTTPException(status_code=403, detail="This account is not active")
    return user


def get_current_user_allow_pending(
    current_session: ApiSession = Depends(get_current_session), db: Session = Depends(get_db)
) -> User:
    """Current user for onboarding routes only. Banking routes must still use active-only."""
    user = db.get(User, current_session.user_id)
    if not user or not user.email_verified or user.status not in {"pending", "active"}:
        raise HTTPException(status_code=403, detail="This account cannot complete onboarding")
    return user


def get_admin_user(current_user: User = Depends(get_current_user)) -> User:
    if current_user.role != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Administrator access is required")
    return current_user