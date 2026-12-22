"""Public completion endpoint for one-use Firebase-verified operation challenges.

The Firebase ID token proves fresh email ownership. The separate FINN challenge
binds that proof to one user, one operation type and one target object.
"""

import secrets
from datetime import timezone
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from app.database import get_db
from app.config import get_settings
from app.models import Account, Beneficiary, OperationChallenge, Transfer, User, utcnow
from app.schemas import OperationCompleteRequest
from app.security import hash_token, verify_firebase_id_token
from app.services.audit import append_audit
from app.services.transfers import execute_transfer

router = APIRouter(prefix="/api/verification", tags=["email verification"])


@router.post("/complete")
def complete_operation(payload: OperationCompleteRequest, db: Session = Depends(get_db)):
    claims = verify_firebase_id_token(payload.firebase_id_token)
    email = str(claims["email"]).strip().lower()
    user = db.scalar(select(User).where(User.email == email).with_for_update())
    if not user or not user.email_verified or user.status != "active":
        raise HTTPException(status_code=403, detail="An active, email-verified FINN customer is required")
    firebase_uid = str(claims["uid"])
    if user.firebase_uid and user.firebase_uid != firebase_uid:
        raise HTTPException(status_code=403, detail="Firebase identity does not match this FINN account")
    if not user.firebase_uid:
        user.firebase_uid = firebase_uid

    challenge = db.scalar(select(OperationChallenge).where(
        OperationChallenge.id == payload.challenge_id,
        OperationChallenge.user_id == user.id,
        OperationChallenge.target_id == payload.target_id,
    ).with_for_update())
    expected_purpose = "transfer" if payload.operation_type == "transfer" else "beneficiary_add"
    if not challenge or challenge.purpose != expected_purpose:
        raise HTTPException(status_code=400, detail="Verification challenge does not match this operation")
    if payload.operation_type == "transfer":
        transfer = db.scalar(select(Transfer).where(
            Transfer.id == payload.target_id, Transfer.created_by == user.id
        ))
        if not transfer:
            raise HTTPException(status_code=404, detail="Pending transfer was not found")
        # Cumulative daily risk can also require email proof, even when a single
        # transfer amount is below the fixed per-transaction threshold.
        challenge_required = True
    else:
        challenge_required = True
    if challenge.consumed_at:
        raise HTTPException(status_code=409, detail="Verification challenge has already been used")
    expires_at = challenge.expires_at
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    if expires_at <= utcnow():
        raise HTTPException(status_code=410, detail="Verification challenge has expired")
    if challenge.attempts >= get_settings().operation_challenge_max_attempts:
        raise HTTPException(status_code=429, detail="Verification challenge has too many attempts")
    if not secrets.compare_digest(challenge.challenge_hash, hash_token(payload.challenge_token)):
        challenge.attempts += 1
        db.commit()
        raise HTTPException(status_code=400, detail="Verification challenge is invalid")

    if payload.operation_type == "transfer":
        if transfer.status == "completed":
            raise HTTPException(status_code=409, detail="Transfer has already been completed")
        challenge.consumed_at = utcnow()
        completed = execute_transfer(db, transfer=transfer, actor=user)
        return {"operation_type": "transfer", "status": completed.status,
                "reference": completed.reference, "amount": completed.amount,
                "currency": completed.currency}

    if not payload.destination_account_number or not payload.nickname:
        raise HTTPException(status_code=422, detail="Beneficiary details are required")
    destination = db.scalar(select(Account).where(
        Account.id == payload.target_id,
        Account.account_number == payload.destination_account_number,
    ))
    if not destination or destination.status != "active":
        raise HTTPException(status_code=404, detail="Active destination account was not found")
    if destination.owner_id == user.id:
        raise HTTPException(status_code=422, detail="You cannot add your own account as a beneficiary")
    existing = db.scalar(select(Beneficiary).where(
        Beneficiary.owner_id == user.id,
        Beneficiary.destination_account_id == destination.id,
    ))
    if existing:
        raise HTTPException(status_code=409, detail="This beneficiary already exists")
    beneficiary = Beneficiary(owner_id=user.id, destination_account_id=destination.id,
                              nickname=payload.nickname.strip())
    challenge.consumed_at = utcnow()
    db.add(beneficiary)
    db.flush()
    append_audit(db, actor_id=user.id, event_type="beneficiary.added",
                 entity_type="beneficiary", entity_id=beneficiary.id,
                 details={"destination_account_id": destination.id})
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="This beneficiary already exists") from exc
    return {"operation_type": "beneficiary_add", "status": "completed",
            "beneficiary_id": beneficiary.id, "nickname": beneficiary.nickname}
