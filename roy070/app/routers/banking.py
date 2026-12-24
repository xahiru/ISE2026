"""Customer banking API: accounts, transaction history, beneficiaries and transfers."""

import csv
import io
import secrets
from datetime import datetime, time, timezone, timedelta
from decimal import Decimal
from uuid import uuid4
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from sqlalchemy import func, or_, select, text
from sqlalchemy.orm import Session
from app.config import get_settings
from app.database import get_db
from app.dependencies import get_current_user
from app.models import Account, ApiSession, Beneficiary, Deposit, LedgerEntry, Notification, OperationChallenge, Transfer, User, utcnow
from app.schemas import (
    BeneficiaryConfirmRequest, BeneficiaryPrepareRequest, BeneficiaryUpdateRequest,
    TransferConfirmRequest, TransferPrepareRequest,
)
from app.security import hash_token, verify_firebase_id_token
from app.services.audit import append_audit
from app.services.risk import RiskTierPolicy
from app.services.transfers import execute_transfer
from app.services.limits import read_limit
from app.repositories.accounts import AccountRepository
from app.repositories.transfers import TransferRepository

router = APIRouter(prefix="/api", tags=["banking"])


def _owned_account(db: Session, user: User, account_id: str) -> Account:
    account = AccountRepository(db).get_owned(account_id, user.id)
    if not account:
        raise HTTPException(status_code=404, detail="Account was not found")
    return account


def _new_challenge(db: Session, user: User, purpose: str, target_id: str) -> tuple[str, str]:
    raw_token = secrets.token_urlsafe(32)
    challenge = OperationChallenge(
        user_id=user.id, purpose=purpose, target_id=target_id,
        challenge_hash=hash_token(raw_token),
        expires_at=utcnow() + timedelta(seconds=get_settings().operation_challenge_ttl_seconds),
    )
    db.add(challenge)
    db.flush()
    return challenge.id, raw_token


def _verify_challenge(db: Session, user: User, *, challenge_id: str, raw_token: str,
                      purpose: str, target_id: str, firebase_id_token: str) -> OperationChallenge:
    claims = verify_firebase_id_token(firebase_id_token)
    if str(claims.get("email", "")).strip().lower() != user.email.lower():
        raise HTTPException(status_code=403, detail="Email verification does not match the signed-in FINN account")
    if user.firebase_uid and str(claims.get("uid")) != user.firebase_uid:
        raise HTTPException(status_code=403, detail="Firebase identity does not match this FINN account")
    challenge = db.scalar(select(OperationChallenge).where(
        OperationChallenge.id == challenge_id,
        OperationChallenge.user_id == user.id,
    ).with_for_update())
    if not challenge or challenge.purpose != purpose or challenge.target_id != target_id:
        raise HTTPException(status_code=400, detail="Verification challenge is invalid")
    if challenge.consumed_at:
        raise HTTPException(status_code=409, detail="Verification challenge has already been used")
    expires = challenge.expires_at
    if expires.tzinfo is None:
        expires = expires.replace(tzinfo=timezone.utc)
    if expires <= utcnow():
        raise HTTPException(status_code=410, detail="Verification challenge has expired")
    if challenge.attempts >= get_settings().operation_challenge_max_attempts:
        raise HTTPException(status_code=429, detail="Verification challenge has too many attempts")
    if not secrets.compare_digest(challenge.challenge_hash, hash_token(raw_token)):
        challenge.attempts += 1
        db.commit()
        raise HTTPException(status_code=400, detail="Verification challenge is invalid")
    challenge.consumed_at = utcnow()
    return challenge


@router.get("/accounts")
def list_accounts(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    accounts = AccountRepository(db).list_for_owner(user.id)
    ids = [account.id for account in accounts]
    pending_by_account = {}
    if ids:
        pending_by_account = {
            account_id: total
            for account_id, total in db.execute(
                select(Deposit.account_id, func.coalesce(func.sum(Deposit.amount), 0))
                .where(Deposit.account_id.in_(ids), Deposit.status == "pending")
                .group_by(Deposit.account_id)
            ).all()
        }
    return {"items": [
        {"id": a.id, "account_number": f"••••{a.account_number[-4:]}", "account_type": a.account_type,
         "currency": a.currency, "balance": a.balance, "available_balance": a.balance,
         "pending_deposits": pending_by_account.get(a.id, Decimal("0.00")),
         "status": a.status, "daily_limit": a.daily_limit}
        for a in accounts
    ]}


@router.get("/accounts/{account_id}")
def account_detail(account_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    account = _owned_account(db, user, account_id)
    pending_total = db.scalar(select(func.coalesce(func.sum(Deposit.amount), 0)).where(
        Deposit.account_id == account.id, Deposit.status == "pending"
    )) or Decimal("0.00")
    return {"id": account.id, "account_number": f"••••{account.account_number[-4:]}",
            "account_type": account.account_type, "currency": account.currency,
            "balance": account.balance, "available_balance": account.balance,
            "pending_deposits": pending_total,
            "status": account.status, "daily_limit": account.daily_limit}


@router.get("/accounts/{account_id}/payment-qr")
def account_payment_qr(account_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Return the owner-only payment QR payload for one of their accounts.

    The full account number is still never sent in list/detail responses; the
    owner explicitly opts in to share it by displaying this QR code.
    """
    account = _owned_account(db, user, account_id)
    if account.status != "active":
        raise HTTPException(status_code=409, detail="Only active accounts can receive transfers")
    return {
        "account_id": account.id,
        "account_number": account.account_number,
        "account_type": account.account_type,
        "currency": account.currency,
        "payload": f"finn://pay?account={account.account_number}",
    }


@router.get("/accounts/{account_id}/transactions")
def transaction_history(
    account_id: str,
    start_date: datetime | None = None,
    end_date: datetime | None = None,
    minimum_amount: Decimal | None = Query(default=None, ge=0),
    maximum_amount: Decimal | None = Query(default=None, ge=0),
    search: str | None = Query(default=None, max_length=100),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    account = _owned_account(db, user, account_id)
    stmt = (
        select(LedgerEntry, Transfer, Deposit)
        .outerjoin(Transfer, Transfer.id == LedgerEntry.transfer_id)
        .outerjoin(Deposit, Deposit.reference == LedgerEntry.memo)
        .where(
            LedgerEntry.account_id == account_id,
            or_(Transfer.status == "completed", LedgerEntry.entry_type == "deposit"),
        )
    )
    effective_time = func.coalesce(Transfer.created_at, LedgerEntry.created_at)
    if start_date:
        stmt = stmt.where(effective_time >= start_date)
    if end_date:
        stmt = stmt.where(effective_time <= end_date)
    if minimum_amount is not None:
        stmt = stmt.where(func.abs(LedgerEntry.amount) >= minimum_amount)
    if maximum_amount is not None:
        stmt = stmt.where(func.abs(LedgerEntry.amount) <= maximum_amount)
    if search:
        pattern = f"%{search.strip()}%"
        stmt = stmt.where(or_(
            Transfer.description.ilike(pattern),
            Transfer.reference.ilike(pattern),
            Deposit.external_bank.ilike(pattern),
            Deposit.reference.ilike(pattern),
        ))
    count = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    rows = db.execute(stmt.order_by(effective_time.desc()).offset((page - 1) * page_size).limit(page_size)).all()
    items = []
    for entry, transfer, deposit in rows:
        reference = transfer.reference if transfer else (deposit.reference if deposit else entry.memo)
        if transfer:
            description = transfer.description
            created_at = transfer.created_at
            currency = transfer.currency
        else:
            description = f"External deposit from {deposit.external_bank}" if deposit else "Deposit"
            created_at = entry.created_at
            currency = deposit.currency if deposit else account.currency
        items.append({
            "id": entry.id, "reference": reference, "amount": entry.amount,
            "direction": "credit" if entry.amount > 0 else "debit",
            "description": description, "created_at": created_at,
            "currency": currency,
        })
    return {"items": items, "page": page, "page_size": page_size, "total": count,
            "pages": (count + page_size - 1) // page_size}


@router.get("/accounts/{account_id}/statement.csv")
def account_statement(account_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    account = _owned_account(db, user, account_id)
    rows = db.execute(
        select(LedgerEntry, Transfer, Deposit)
        .outerjoin(Transfer, Transfer.id == LedgerEntry.transfer_id)
        .outerjoin(Deposit, Deposit.reference == LedgerEntry.memo)
        .where(
            LedgerEntry.account_id == account_id,
            or_(Transfer.status == "completed", LedgerEntry.entry_type == "deposit"),
        )
        .order_by(func.coalesce(Transfer.created_at, LedgerEntry.created_at).asc())
    ).all()
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["date_utc", "reference", "description", "direction", "amount", "currency", "balance_after"])
    for entry, transfer, deposit in rows:
        if transfer:
            created_at = transfer.created_at
            reference = transfer.reference
            description = transfer.description
            currency = transfer.currency
        else:
            created_at = entry.created_at
            reference = deposit.reference if deposit else entry.memo
            description = f"External deposit from {deposit.external_bank}" if deposit else "Deposit"
            currency = deposit.currency if deposit else account.currency
        writer.writerow([created_at.isoformat(), reference, description,
                         "CREDIT" if entry.amount > 0 else "DEBIT", str(abs(entry.amount)),
                         currency, str(entry.balance_after)])
    output.seek(0)
    filename = f"finn-statement-{account.account_number[-4:]}.csv"
    return StreamingResponse(iter([output.getvalue()]), media_type="text/csv",
                             headers={"Content-Disposition": f'attachment; filename="{filename}"'})


@router.get("/beneficiaries")
def list_beneficiaries(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.execute(
        select(Beneficiary, Account).join(Account, Account.id == Beneficiary.destination_account_id)
        .where(Beneficiary.owner_id == user.id).order_by(Beneficiary.created_at.desc())
    ).all()
    return {"items": [
        {"id": b.id, "nickname": b.nickname, "account_number": f"••••{a.account_number[-4:]}",
         "created_at": b.created_at}
        for b, a in rows
    ]}


@router.post("/beneficiaries/prepare")
def prepare_beneficiary(
    payload: BeneficiaryPrepareRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    destination = AccountRepository(db).get_by_account_number(payload.destination_account_number)
    if not destination or destination.status != "active":
        raise HTTPException(status_code=404, detail="Active destination account was not found")
    if destination.owner_id == user.id:
        raise HTTPException(status_code=422, detail="You cannot add your own account as a beneficiary")
    if db.scalar(select(Beneficiary).where(
        Beneficiary.owner_id == user.id, Beneficiary.destination_account_id == destination.id
    )):
        raise HTTPException(status_code=409, detail="This beneficiary already exists")
    challenge_id, challenge_token = _new_challenge(db, user, "beneficiary_add", destination.id)
    db.commit()
    return {"challenge_id": challenge_id, "challenge_token": challenge_token,
            "target_id": destination.id, "purpose": "beneficiary_add", "expires_in": get_settings().operation_challenge_ttl_seconds,
            "message": "Complete Firebase email-link verification to add this beneficiary."}


@router.post("/beneficiaries/confirm", status_code=201)
def confirm_beneficiary(
    payload: BeneficiaryConfirmRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    destination = db.scalar(select(Account).where(Account.account_number == payload.destination_account_number))
    if not destination:
        raise HTTPException(status_code=404, detail="Destination account was not found")
    _verify_challenge(db, user, challenge_id=payload.challenge_id, raw_token=payload.challenge_token,
                      purpose="beneficiary_add", target_id=destination.id,
                      firebase_id_token=payload.firebase_id_token)
    beneficiary = Beneficiary(owner_id=user.id, destination_account_id=destination.id,
                              nickname=payload.nickname.strip())
    db.add(beneficiary)
    append_audit(db, actor_id=user.id, event_type="beneficiary.added", entity_type="beneficiary",
                 entity_id=beneficiary.id, details={"destination_account_id": destination.id})
    db.commit()
    db.refresh(beneficiary)
    return {"id": beneficiary.id, "nickname": beneficiary.nickname, "status": "verified"}


@router.delete("/beneficiaries/{beneficiary_id}", status_code=204)
def delete_beneficiary(
    beneficiary_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    beneficiary = db.scalar(select(Beneficiary).where(
        Beneficiary.id == beneficiary_id, Beneficiary.owner_id == user.id
    ).with_for_update())
    if not beneficiary:
        raise HTTPException(status_code=404, detail="Beneficiary was not found")
    db.delete(beneficiary)
    append_audit(db, actor_id=user.id, event_type="beneficiary.deleted", entity_type="beneficiary",
                 entity_id=beneficiary_id)
    db.commit()
    return None




@router.put("/beneficiaries/{beneficiary_id}")
def update_beneficiary(beneficiary_id: str, payload: BeneficiaryUpdateRequest,
                       user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    beneficiary = db.scalar(select(Beneficiary).where(
        Beneficiary.id == beneficiary_id, Beneficiary.owner_id == user.id
    ).with_for_update())
    if not beneficiary:
        raise HTTPException(status_code=404, detail="Beneficiary was not found")
    beneficiary.nickname = payload.nickname.strip()
    append_audit(db, actor_id=user.id, event_type="beneficiary.updated", entity_type="beneficiary",
                 entity_id=beneficiary.id)
    db.commit()
    return {"id": beneficiary.id, "nickname": beneficiary.nickname}


@router.post("/transfers/prepare")
def prepare_transfer(
    payload: TransferPrepareRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    existing = TransferRepository(db).get_by_idempotency_key(payload.idempotency_key)
    if existing:
        if existing.created_by != user.id:
            raise HTTPException(status_code=409, detail="Idempotency key is already assigned to another request")
        if (
            existing.source_account_id != payload.source_account_id
            or existing.amount != payload.amount
            or existing.description != payload.description.strip()
            or existing.destination_account_id != (
                db.scalar(select(Account.id).where(Account.account_number == payload.destination_account_number))
            )
        ):
            raise HTTPException(status_code=409, detail="Idempotency key was already used for a different transfer")
        if existing.status == "completed":
            return {"transfer_id": existing.id, "reference": existing.reference,
                    "status": existing.status, "verification_required": False}
        db.execute(
            text("SELECT pg_advisory_xact_lock(hashtext(:key))"),
            {"key": f"finn_transfer_challenge:{user.id}:{existing.id}"},
        )
        existing = db.scalar(select(Transfer).where(
            Transfer.id == existing.id
        ).with_for_update())
        if not existing:
            raise HTTPException(status_code=404, detail="Transfer was not found")
        if existing.status == "completed":
            return {"transfer_id": existing.id, "reference": existing.reference,
                    "status": existing.status, "verification_required": False}
        now = utcnow()
        history = db.scalars(select(OperationChallenge).where(
            OperationChallenge.user_id == user.id,
            OperationChallenge.purpose == "transfer",
            OperationChallenge.target_id == existing.id,
        ).order_by(OperationChallenge.created_at.desc()).with_for_update()).all()
        recent_count = 0
        for old_challenge in history:
            created_at = old_challenge.created_at
            if created_at.tzinfo is None:
                created_at = created_at.replace(tzinfo=timezone.utc)
            if created_at >= now - timedelta(hours=1):
                recent_count += 1
            if old_challenge.consumed_at is None:
                # Invalidate earlier links before issuing a replacement challenge.
                old_challenge.consumed_at = now
        if recent_count >= 5:
            db.rollback()
            raise HTTPException(status_code=429, detail="Too many verification link requests for this transfer. Try again later.")
        challenge_id, challenge_token = _new_challenge(db, user, "transfer", existing.id)
        append_audit(db, actor_id=user.id, event_type="transfer.challenge_reissued",
                     entity_type="transfer", entity_id=existing.id,
                     details={"prior_challenges": recent_count})
        db.commit()
        return {"transfer_id": existing.id, "reference": existing.reference, "status": existing.status,
                "verification_required": True, "challenge_id": challenge_id, "challenge_token": challenge_token,
                "expires_in": get_settings().operation_challenge_ttl_seconds}

    source = _owned_account(db, user, payload.source_account_id)
    destination = db.scalar(select(Account).where(Account.account_number == payload.destination_account_number))
    if not destination or destination.status != "active":
        raise HTTPException(status_code=404, detail="Active destination account was not found")
    if source.id == destination.id:
        raise HTTPException(status_code=422, detail="Source and destination accounts must be different")
    if source.status != "active":
        raise HTTPException(status_code=409, detail="Source account is not active")
    if source.currency != destination.currency:
        raise HTTPException(status_code=409, detail="Currency conversion is not supported for internal transfers")
    if payload.amount > read_limit(db, "per_transaction_limit"):
        raise HTTPException(status_code=422, detail="Transfer exceeds the per-transaction limit")
    if source.balance < payload.amount:
        raise HTTPException(status_code=409, detail="Insufficient available balance")

    now = utcnow()
    day_start = datetime.combine(now.date(), time.min, tzinfo=timezone.utc)
    sent_today = db.scalar(select(func.coalesce(func.sum(Transfer.amount), 0)).where(
        Transfer.source_account_id == source.id, Transfer.status == "completed",
        Transfer.created_at >= day_start
    )) or Decimal("0.00")
    risk_required = RiskTierPolicy().requires_email_verification(
        payload.amount, sent_today + payload.amount,
        read_limit(db, "email_verification_threshold")
    )
    transfer = Transfer(
        reference=f"FNN{uuid4().hex[:12].upper()}", created_by=user.id,
        source_account_id=source.id, destination_account_id=destination.id,
        amount=payload.amount, currency=source.currency, description=payload.description.strip(),
        idempotency_key=payload.idempotency_key, status="pending",
        requires_verification=risk_required,
    )
    db.add(transfer)
    db.flush()
    challenge_id = challenge_token = None
    if risk_required:
        challenge_id, challenge_token = _new_challenge(db, user, "transfer", transfer.id)
    append_audit(db, actor_id=user.id, event_type="transfer.prepared", entity_type="transfer",
                 entity_id=transfer.id, details={"reference": transfer.reference, "amount": str(transfer.amount),
                 "verification_required": risk_required})
    db.commit()
    return {"transfer_id": transfer.id, "reference": transfer.reference, "status": transfer.status,
            "verification_required": risk_required, "challenge_id": challenge_id,
            "challenge_token": challenge_token, "expires_in": get_settings().operation_challenge_ttl_seconds if risk_required else None}


@router.post("/transfers/{transfer_id}/confirm")
def confirm_transfer(
    transfer_id: str,
    payload: TransferConfirmRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    transfer = db.scalar(select(Transfer).where(Transfer.id == transfer_id, Transfer.created_by == user.id))
    if not transfer:
        raise HTTPException(status_code=404, detail="Transfer was not found")
    if transfer.status == "completed":
        return {"reference": transfer.reference, "status": "completed", "amount": transfer.amount,
                "currency": transfer.currency}
    pending_challenge = db.scalar(select(OperationChallenge).where(
        OperationChallenge.user_id == user.id,
        OperationChallenge.purpose == "transfer",
        OperationChallenge.target_id == transfer.id,
        OperationChallenge.consumed_at.is_(None),
        OperationChallenge.expires_at > utcnow(),
    ))
    verification_required = transfer.requires_verification or pending_challenge is not None
    if verification_required:
        if not payload.challenge_id or not payload.challenge_token or not payload.firebase_id_token:
            raise HTTPException(status_code=403, detail="Fresh email-link verification is required")
        _verify_challenge(db, user, challenge_id=payload.challenge_id, raw_token=payload.challenge_token,
                          purpose="transfer", target_id=transfer.id,
                          firebase_id_token=payload.firebase_id_token)
    completed = execute_transfer(db, transfer=transfer, actor=user)
    return {"reference": completed.reference, "status": completed.status,
            "amount": completed.amount, "currency": completed.currency}


@router.get("/transfers/{transfer_id}")
def transfer_detail(
    transfer_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    transfer = db.scalar(select(Transfer).where(
        Transfer.id == transfer_id, Transfer.created_by == user.id
    ))
    if not transfer:
        raise HTTPException(status_code=404, detail="Transfer was not found")
    return {"id": transfer.id, "reference": transfer.reference, "amount": transfer.amount,
            "currency": transfer.currency, "description": transfer.description,
            "status": transfer.status, "created_at": transfer.created_at}


@router.get("/notifications")
def list_notifications(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    items = db.scalars(select(Notification).where(Notification.user_id == user.id)
                       .order_by(Notification.created_at.desc()).limit(50)).all()
    return {"items": [{"id": n.id, "title": n.title, "message": n.message,
                       "read_at": n.read_at, "created_at": n.created_at} for n in items]}


@router.post("/notifications/{notification_id}/read")
def mark_notification_read(notification_id: str, user: User = Depends(get_current_user),
                            db: Session = Depends(get_db)):
    item = db.scalar(select(Notification).where(Notification.id == notification_id,
                                                 Notification.user_id == user.id))
    if not item:
        raise HTTPException(status_code=404, detail="Notification was not found")
    item.read_at = utcnow()
    db.commit()
    return {"id": item.id, "read": True}
