"""Simulated external bank deposits: pending -> settled ledger credit."""

from uuid import uuid4

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.models import Account, Deposit, User
from app.repositories.accounts import AccountRepository
from app.schemas import DepositCreateRequest
from app.services.audit import append_audit
from app.services.deposits import settle_deposit
from app.services.limits import read_limit

router = APIRouter(prefix="/api/deposits", tags=["deposits"])


def _deposit_dict(deposit: Deposit, account: Account | None = None) -> dict:
    masked = None
    if account:
        masked = f"••••{account.account_number[-4:]}"
    return {
        "id": deposit.id,
        "reference": deposit.reference,
        "account_id": deposit.account_id,
        "masked_account": masked,
        "amount": deposit.amount,
        "currency": deposit.currency,
        "external_bank": deposit.external_bank,
        "status": deposit.status,
        "failure_reason": deposit.failure_reason,
        "created_at": deposit.created_at,
        "settled_at": deposit.settled_at,
    }


@router.post("", status_code=status.HTTP_201_CREATED)
def create_deposit(
    payload: DepositCreateRequest,
    background_tasks: BackgroundTasks,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    existing = db.scalar(select(Deposit).where(Deposit.idempotency_key == payload.idempotency_key))
    if existing:
        if existing.user_id != user.id:
            raise HTTPException(status_code=409, detail="Idempotency key is already assigned to another request")
        if existing.account_id != payload.account_id or existing.amount != payload.amount:
            raise HTTPException(status_code=409, detail="Idempotency key was already used for a different deposit")
        account = db.get(Account, existing.account_id)
        return _deposit_dict(existing, account)

    account = AccountRepository(db).get_owned(payload.account_id, user.id)
    if not account:
        raise HTTPException(status_code=404, detail="Account was not found")
    if account.status != "active":
        raise HTTPException(status_code=409, detail="Destination account is not active")
    if payload.amount > read_limit(db, "per_transaction_limit"):
        raise HTTPException(status_code=422, detail="Deposit exceeds the per-transaction limit")

    deposit = Deposit(
        reference=f"DEP{uuid4().hex[:12].upper()}",
        user_id=user.id,
        account_id=account.id,
        amount=payload.amount,
        currency=account.currency,
        external_bank=payload.external_bank.strip(),
        idempotency_key=payload.idempotency_key,
        simulate_failure=payload.simulate_failure,
        status="pending",
    )
    db.add(deposit)
    db.flush()
    append_audit(db, actor_id=user.id, event_type="deposit.initiated", entity_type="deposit",
                 entity_id=deposit.id,
                 details={"reference": deposit.reference, "amount": str(deposit.amount),
                          "account_id": account.id, "external_bank": deposit.external_bank})
    db.commit()
    db.refresh(deposit)
    background_tasks.add_task(settle_deposit, deposit.id)
    return _deposit_dict(deposit, account)


@router.get("")
def list_deposits(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.execute(
        select(Deposit, Account).join(Account, Account.id == Deposit.account_id)
        .where(Deposit.user_id == user.id)
        .order_by(Deposit.created_at.desc()).limit(50)
    ).all()
    return {"items": [_deposit_dict(deposit, account) for deposit, account in rows]}


@router.get("/{deposit_id}")
def deposit_detail(deposit_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    row = db.execute(
        select(Deposit, Account).join(Account, Account.id == Deposit.account_id)
        .where(Deposit.id == deposit_id, Deposit.user_id == user.id)
    ).first()
    if not row:
        raise HTTPException(status_code=404, detail="Deposit was not found")
    deposit, account = row
    return _deposit_dict(deposit, account)
