"""Customer registration, email verification and session authentication."""

import secrets
from datetime import datetime, timedelta, timezone
from urllib.parse import urlencode

from fastapi import APIRouter, Cookie, Depends, Header, HTTPException, Request, Response, status
from sqlalchemy import select, func, text
from sqlalchemy.orm import Session
from app.config import get_settings
from app.database import get_db
from app.dependencies import get_current_session, get_current_user, get_current_user_allow_pending
from app.models import ApiSession, LoginAttempt, PasswordRecoveryChallenge, User
from app.routers.firebase_proxy import _call_firebase
from app.schemas import (
    ChangePasswordRequest, FirebaseVerifyRequest, LoginOut, LoginRequest,
    PasswordRecoveryCompleteRequest, PasswordRecoveryRequest, ProfileUpdateRequest,
    RegisterRequest, UserOut,
)
from app.security import hash_password, hash_token, issue_session_token, verify_firebase_id_token, verify_password
from app.services.audit import append_audit

router = APIRouter(prefix="/api/auth", tags=["authentication"])


def _session_cookie_options() -> dict:
    production = get_settings().app_env.lower() == "production"
    return {
        "path": "/",
        "httponly": True,
        "secure": production,
        # Hosted frontend (web.app) and API (onrender.com) are cross-site.
        "samesite": "none" if production else "lax",
    }


@router.post("/register", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, db: Session = Depends(get_db)):
    email = str(payload.email).strip().lower()
    if db.scalar(select(User).where(User.email == email)):
        raise HTTPException(status_code=409, detail="An account with this email already exists")
    user = User(email=email, full_name=payload.full_name.strip(), phone=payload.phone,
                password_hash=hash_password(payload.password), role="customer", status="pending", email_verified=False)
    db.add(user)
    db.flush()
    append_audit(db, actor_id=user.id, event_type="customer.registered", entity_type="user",
                 entity_id=user.id, details={"email": email})
    db.commit()
    db.refresh(user)
    return user


@router.post("/verify-email", response_model=UserOut)
def verify_email(payload: FirebaseVerifyRequest, db: Session = Depends(get_db)):
    claims = verify_firebase_id_token(payload.firebase_id_token)
    email = str(claims["email"]).strip().lower()
    user = db.scalar(select(User).where(User.email == email).with_for_update())
    if not user:
        raise HTTPException(status_code=404, detail="No FINN registration matches this email address")
    firebase_uid = str(claims["uid"])
    if user.firebase_uid and user.firebase_uid != firebase_uid:
        raise HTTPException(status_code=409, detail="This FINN account is linked to another Firebase identity")
    user.firebase_uid = firebase_uid
    user.email_verified = True
    append_audit(db, actor_id=user.id, event_type="customer.email_verified", entity_type="user",
                 entity_id=user.id, details={"firebase_uid": firebase_uid})
    db.commit()
    db.refresh(user)
    return user


@router.post("/password-recovery/request")
def request_password_recovery(payload: PasswordRecoveryRequest, db: Session = Depends(get_db)):
    settings = get_settings()
    email = str(payload.email).strip().lower()
    now = datetime.now(timezone.utc)
    user = db.scalar(select(User).where(User.email == email))
    if not user or user.status == "rejected":
        # Generic response avoids revealing whether an email has an account.
        return {"sent": True}

    recent = db.scalar(select(func.count()).select_from(PasswordRecoveryChallenge).where(
        PasswordRecoveryChallenge.user_id == user.id,
        PasswordRecoveryChallenge.created_at >= now - timedelta(minutes=15),
    )) or 0
    if recent >= 5:
        raise HTTPException(status_code=429, detail="Too many recovery requests. Wait a few minutes and try again.")

    for old in db.scalars(select(PasswordRecoveryChallenge).where(
        PasswordRecoveryChallenge.user_id == user.id,
        PasswordRecoveryChallenge.consumed_at.is_(None),
    )).all():
        old.consumed_at = now

    challenge_token = issue_session_token()
    challenge = PasswordRecoveryChallenge(
        user_id=user.id,
        token_hash=hash_token(challenge_token),
        expires_at=now + timedelta(minutes=settings.password_reset_ttl_minutes),
    )
    db.add(challenge)
    db.flush()
    query = urlencode({
        "email": email,
        "challenge_id": challenge.id,
        "challenge_token": challenge_token,
    })
    continue_url = f"{settings.frontend_url.rstrip('/')}/reset-password?{query}"
    try:
        _call_firebase("sendOobCode", {
            "requestType": "EMAIL_SIGNIN",
            "email": email,
            "continueUrl": continue_url,
        })
    except HTTPException as exc:
        db.rollback()
        raise HTTPException(status_code=503, detail="Could not send the password recovery email. Try again later.") from exc

    append_audit(db, actor_id=user.id, event_type="auth.password_recovery_requested",
                 entity_type="user", entity_id=user.id)
    db.commit()
    return {"sent": True}


@router.post("/password-recovery/complete")
def complete_password_recovery(payload: PasswordRecoveryCompleteRequest, db: Session = Depends(get_db)):
    claims = verify_firebase_id_token(payload.firebase_id_token)
    email = str(claims["email"]).strip().lower()
    now = datetime.now(timezone.utc)
    user = db.scalar(select(User).where(User.email == email).with_for_update())
    if not user:
        raise HTTPException(status_code=400, detail="This password recovery link is invalid or has expired.")

    challenge = db.scalar(select(PasswordRecoveryChallenge).where(
        PasswordRecoveryChallenge.id == payload.challenge_id,
        PasswordRecoveryChallenge.user_id == user.id,
    ).with_for_update())
    expires_at = challenge.expires_at if challenge else None
    if expires_at and expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    if not challenge or challenge.consumed_at or not expires_at or expires_at <= now:
        raise HTTPException(status_code=400, detail="This password recovery link is invalid or has expired.")
    if challenge.attempts >= 5:
        raise HTTPException(status_code=429, detail="Too many invalid attempts. Request a new recovery link.")
    if not secrets.compare_digest(challenge.token_hash, hash_token(payload.challenge_token)):
        challenge.attempts += 1
        db.commit()
        raise HTTPException(status_code=400, detail="This password recovery link is invalid or has expired.")

    user.password_hash = hash_password(payload.new_password)
    user.failed_login_attempts = 0
    user.locked_until = None
    for session in db.scalars(select(ApiSession).where(
        ApiSession.user_id == user.id,
        ApiSession.revoked_at.is_(None),
    )).all():
        session.revoked_at = now
    for open_challenge in db.scalars(select(PasswordRecoveryChallenge).where(
        PasswordRecoveryChallenge.user_id == user.id,
        PasswordRecoveryChallenge.consumed_at.is_(None),
    )).all():
        open_challenge.consumed_at = now
    append_audit(db, actor_id=user.id, event_type="auth.password_recovered",
                 entity_type="user", entity_id=user.id)
    db.commit()
    return {"status": "password_updated"}


@router.post("/login", response_model=LoginOut)
def login(payload: LoginRequest, request: Request, response: Response, db: Session = Depends(get_db)):
    email = str(payload.email).strip().lower()
    remote_ip = request.client.host if request.client else "unknown"
    identity_hash = hash_token(f"{remote_ip}:{email}")
    db.execute(text("SELECT pg_advisory_xact_lock(hashtext(:identity))"), {"identity": identity_hash})
    cutoff = datetime.now(timezone.utc) - timedelta(minutes=1)
    recent_attempts = db.scalar(select(func.count()).select_from(LoginAttempt).where(
        LoginAttempt.identity_hash == identity_hash, LoginAttempt.created_at >= cutoff
    )) or 0
    if recent_attempts >= 10:
        db.rollback()
        raise HTTPException(status_code=429, detail="Too many login attempts. Wait one minute and try again.")
    db.add(LoginAttempt(identity_hash=identity_hash))
    login_now = datetime.now(timezone.utc)
    db.execute(
        text("DELETE FROM login_attempts WHERE created_at < :cutoff"),
        {"cutoff": login_now - timedelta(days=7)},
    )
    db.commit()
    user = db.scalar(select(User).where(User.email == email).with_for_update())
    now = datetime.now(timezone.utc)
    if not user:
        raise HTTPException(status_code=401, detail="Invalid email or password")
    locked_until = user.locked_until
    if locked_until and locked_until.tzinfo is None:
        locked_until = locked_until.replace(tzinfo=timezone.utc)
    if locked_until and locked_until > now:
        raise HTTPException(status_code=423, detail="Account is temporarily locked. Try again later.")
    if not verify_password(payload.password, user.password_hash):
        if user:
            user.failed_login_attempts += 1
            if user.failed_login_attempts >= get_settings().login_max_failed_attempts:
                user.locked_until = now + timedelta(minutes=get_settings().login_lockout_minutes)
                user.failed_login_attempts = 0
            append_audit(db, actor_id=user.id, event_type="auth.login_failed", entity_type="user", entity_id=user.id)
            db.commit()
        raise HTTPException(status_code=401, detail="Invalid email or password")
    if not user.email_verified:
        raise HTTPException(status_code=403, detail="Verify your email before signing in")
    # Pending, verified customers may sign in only to complete Persona KYC.
    # Banking routes still require an active account via get_current_user.
    if user.status not in {"pending", "active"}:
        raise HTTPException(status_code=403, detail="This account is not active")

    user.failed_login_attempts = 0
    user.locked_until = None
    raw_token = issue_session_token()
    lifetime = timedelta(hours=get_settings().session_absolute_timeout_hours)
    session = ApiSession(user_id=user.id, token_hash=hash_token(raw_token),
                         expires_at=now + lifetime, last_seen_at=now)
    db.add(session)
    append_audit(db, actor_id=user.id, event_type="auth.login_succeeded", entity_type="session", entity_id=session.id)
    db.commit()
    db.refresh(user)
    response.set_cookie(
        key="finn_session",
        value=raw_token,
        max_age=int(lifetime.total_seconds()),
        **_session_cookie_options(),
    )
    return LoginOut(access_token=None, expires_in=int(lifetime.total_seconds()), user=user)


@router.post("/logout", status_code=204)
def logout(
    response: Response,
    authorization: str | None = Header(default=None),
    session_cookie: str | None = Cookie(default=None, alias="finn_session"),
    db: Session = Depends(get_db),
):
    bearer_token = authorization.removeprefix("Bearer ").strip() if authorization and authorization.startswith("Bearer ") else None
    token = bearer_token or session_cookie
    if token:
        current_session = db.scalar(select(ApiSession).where(ApiSession.token_hash == hash_token(token)))
        if current_session and not current_session.revoked_at:
            current_session.revoked_at = datetime.now(timezone.utc)
            append_audit(
                db, actor_id=current_session.user_id, event_type="auth.logout",
                entity_type="session", entity_id=current_session.id,
            )
            db.commit()
    response.delete_cookie(key="finn_session", **_session_cookie_options())
    return None


@router.get("/me", response_model=UserOut)
def me(user: User = Depends(get_current_user_allow_pending)):
    return user

@router.post("/change-password", status_code=204)
def change_password(payload: ChangePasswordRequest, response: Response,
                    user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if not verify_password(payload.current_password, user.password_hash):
        raise HTTPException(status_code=400, detail="Current password is incorrect")
    if payload.current_password == payload.new_password:
        raise HTTPException(status_code=422, detail="New password must differ from current password")
    user.password_hash = hash_password(payload.new_password)
    now = datetime.now(timezone.utc)
    sessions = db.scalars(select(ApiSession).where(ApiSession.user_id == user.id,
                                                   ApiSession.revoked_at.is_(None))).all()
    for session in sessions:
        session.revoked_at = now
    append_audit(db, actor_id=user.id, event_type="auth.password_changed", entity_type="user", entity_id=user.id)
    db.commit()
    response.delete_cookie(key="finn_session", **_session_cookie_options())
    return None


@router.put("/me", response_model=UserOut)
def update_profile(
    payload: ProfileUpdateRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    user.full_name = payload.full_name.strip()
    user.phone = payload.phone.strip() if payload.phone else None
    append_audit(
        db, actor_id=user.id, event_type="profile.updated",
        entity_type="user", entity_id=user.id,
        details={"full_name_changed": True, "phone_updated": bool(payload.phone)},
    )
    db.commit()
    db.refresh(user)
    return user
