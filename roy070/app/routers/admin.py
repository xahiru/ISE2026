"""Administrator workflows for registration decisions, accounts, limits and controls."""

from decimal import Decimal
from secrets import randbelow
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from app.config import get_settings
from app.database import get_db
from app.dependencies import get_admin_user
from app.models import Account, AuditLog, Deposit, LedgerEntry, SystemLimit, User
from app.services.audit import append_audit, verify_audit_chain
from app.services.limits import read_limit, read_limits

router = APIRouter(prefix="/api/admin", tags=["administration"])


class LimitsUpdate(BaseModel):
    per_transaction_limit: Decimal = Field(gt=0, max_digits=18, decimal_places=2)
    daily_limit: Decimal = Field(gt=0, max_digits=18, decimal_places=2)
    email_verification_threshold: Decimal = Field(gt=0, max_digits=18, decimal_places=2)


@router.get("/registrations")
def pending_registrations(admin: User = Depends(get_admin_user), db: Session = Depends(get_db)):
    users = db.scalars(select(User).where(User.role == "customer", User.status == "pending")
                       .order_by(User.created_at.asc())).all()
    return {"items": [
        {"id": u.id, "full_name": u.full_name, "email": u.email, "phone": u.phone,
         "email_verified": u.email_verified, "created_at": u.created_at}
        for u in users
    ]}


@router.post("/registrations/{user_id}/approve")
def approve_registration(user_id: str, admin: User = Depends(get_admin_user), db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.id == user_id, User.role == "customer").with_for_update())
    if not user:
        raise HTTPException(status_code=404, detail="Customer registration was not found")
    if user.status != "pending":
        raise HTTPException(status_code=409, detail="Registration is not pending")
    if not user.email_verified:
        raise HTTPException(status_code=409, detail="Customer must verify their email before approval")
    account_number = f"62{randbelow(10**16):016d}"
    account = Account(owner_id=user.id, account_number=account_number, account_type="savings",
                      currency=get_settings().currency, balance=Decimal("0.00"),
                      daily_limit=read_limit(db, "daily_limit"), status="active")
    db.add(account)
    user.status = "active"
    db.flush()
    append_audit(db, actor_id=admin.id, event_type="registration.approved", entity_type="user",
                 entity_id=user.id, details={"account_id": account.id})
    db.commit()
    return {"user_id": user.id, "status": user.status, "account_id": account.id,
            "masked_account_number": f"••••{account_number[-4:]}"}


@router.post("/registrations/{user_id}/reject")
def reject_registration(user_id: str, admin: User = Depends(get_admin_user), db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.id == user_id, User.role == "customer").with_for_update())
    if not user:
        raise HTTPException(status_code=404, detail="Customer registration was not found")
    if user.status != "pending":
        raise HTTPException(status_code=409, detail="Registration is not pending")
    user.status = "rejected"
    append_audit(db, actor_id=admin.id, event_type="registration.rejected", entity_type="user", entity_id=user.id)
    db.commit()
    return {"user_id": user.id, "status": user.status}


@router.get("/customers")
def list_customers(admin: User = Depends(get_admin_user), db: Session = Depends(get_db)):
    rows = db.execute(select(User, func.count(Account.id)).outerjoin(Account, Account.owner_id == User.id)
                      .where(User.role == "customer").group_by(User.id).order_by(User.created_at.desc())).all()
    return {"items": [
        {"id": user.id, "full_name": user.full_name, "email": user.email,
         "status": user.status, "email_verified": user.email_verified, "account_count": count}
        for user, count in rows
    ]}


@router.post("/accounts/{account_id}/freeze")
def freeze_account(account_id: str, admin: User = Depends(get_admin_user), db: Session = Depends(get_db)):
    account = db.scalar(select(Account).where(Account.id == account_id).with_for_update())
    if not account:
        raise HTTPException(status_code=404, detail="Account was not found")
    if account.status == "closed":
        raise HTTPException(status_code=409, detail="Closed accounts cannot be frozen")
    account.status = "frozen"
    append_audit(db, actor_id=admin.id, event_type="account.frozen", entity_type="account", entity_id=account.id)
    db.commit()
    return {"account_id": account.id, "status": account.status}


@router.post("/accounts/{account_id}/unfreeze")
def unfreeze_account(account_id: str, admin: User = Depends(get_admin_user), db: Session = Depends(get_db)):
    account = db.scalar(select(Account).where(Account.id == account_id).with_for_update())
    if not account:
        raise HTTPException(status_code=404, detail="Account was not found")
    if account.status == "closed":
        raise HTTPException(status_code=409, detail="Closed accounts cannot be reactivated")
    account.status = "active"
    append_audit(db, actor_id=admin.id, event_type="account.unfrozen", entity_type="account", entity_id=account.id)
    db.commit()
    return {"account_id": account.id, "status": account.status}


@router.put("/limits")
def update_limits(payload: LimitsUpdate, admin: User = Depends(get_admin_user), db: Session = Depends(get_db)):
    values = {
        "per_transaction_limit": payload.per_transaction_limit,
        "daily_limit": payload.daily_limit,
        "email_verification_threshold": payload.email_verification_threshold,
    }
    if payload.email_verification_threshold > payload.per_transaction_limit:
        raise HTTPException(status_code=422, detail="Verification threshold cannot exceed transaction limit")
    for key, value in values.items():
        item = db.get(SystemLimit, key)
        if item:
            item.value = value
        else:
            db.add(SystemLimit(key=key, value=value))
    append_audit(db, actor_id=admin.id, event_type="limits.updated", entity_type="system",
                 details={k: str(v) for k, v in values.items()})
    db.commit()
    return {"limits": {k: str(v) for k, v in values.items()}}


@router.get("/audit")
def audit_events(limit: int = 100, admin: User = Depends(get_admin_user), db: Session = Depends(get_db)):
    limit = max(1, min(limit, 500))
    rows = db.scalars(select(AuditLog).order_by(AuditLog.id.desc()).limit(limit)).all()
    return {"items": [
        {"id": x.id, "actor_id": x.actor_id, "event_type": x.event_type,
         "entity_type": x.entity_type, "entity_id": x.entity_id, "details": x.details,
         "previous_hash": x.previous_hash, "entry_hash": x.entry_hash, "created_at": x.created_at}
        for x in rows
    ]}


@router.get("/audit/verify")
def audit_verify(admin: User = Depends(get_admin_user), db: Session = Depends(get_db)):
    return verify_audit_chain(db)


@router.get("/reconciliation")
def reconciliation(admin: User = Depends(get_admin_user), db: Session = Depends(get_db)):
    accounts = db.scalars(select(Account).order_by(Account.account_number.asc())).all()
    items = []
    for account in accounts:
        ledger_total = db.scalar(select(func.coalesce(func.sum(LedgerEntry.amount), 0))
                                 .where(LedgerEntry.account_id == account.id)) or Decimal("0.00")
        pending_deposits = db.scalar(
            select(func.coalesce(func.sum(Deposit.amount), 0)).where(
                Deposit.account_id == account.id, Deposit.status == "pending"
            )
        ) or Decimal("0.00")
        items.append({"account_id": account.id, "masked_account": f"••••{account.account_number[-4:]}",
                      "balance": account.balance, "ledger_total": ledger_total,
                      "pending_deposits": pending_deposits,
                      "balanced": account.balance == ledger_total})
    return {"balanced": all(x["balanced"] for x in items), "accounts_checked": len(items), "items": items}


@router.get("/limits")
def get_limits(admin: User = Depends(get_admin_user), db: Session = Depends(get_db)):
    return {key: str(value) for key, value in read_limits(db).items()}


@router.get("/accounts")
def list_all_accounts(admin: User = Depends(get_admin_user), db: Session = Depends(get_db)):
    accounts = db.scalars(select(Account).order_by(Account.created_at.desc())).all()
    return {"items": [
        {"id": account.id, "owner_id": account.owner_id,
         "account_number": f"••••{account.account_number[-4:]}",
         "account_type": account.account_type, "currency": account.currency,
         "balance": account.balance, "status": account.status,
         "daily_limit": account.daily_limit}
        for account in accounts
    ]}
