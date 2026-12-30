"""Atomic internal bank transfers with row locks, decimal arithmetic and idempotency."""

from datetime import datetime, time, timezone
from decimal import Decimal
from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from app.models import Account, LedgerEntry, Transfer, User, utcnow
from app.events import TransferCompleted, publish_transfer_completed
from app.services.limits import read_limit
from app.services import transfer_observers as _transfer_observers  # Register event subscribers.


def execute_transfer(db: Session, *, transfer: Transfer, actor: User) -> Transfer:
    """Execute once. Both account rows are locked in a stable order before validation."""
    try:
        locked = db.scalars(
            select(Account).where(Account.id.in_([transfer.source_account_id, transfer.destination_account_id]))
            .order_by(Account.id.asc()).with_for_update()
        ).all()
        accounts = {account.id: account for account in locked}
        source = accounts.get(transfer.source_account_id)
        destination = accounts.get(transfer.destination_account_id)
        current = db.scalar(select(Transfer).where(Transfer.id == transfer.id).with_for_update())
        if not current:
            raise HTTPException(status_code=404, detail="Transfer was not found")
        if current.created_by != actor.id:
            raise HTTPException(status_code=403, detail="Transfer does not belong to this customer")
        if current.status == "completed":
            return current
        if current.status != "pending":
            raise HTTPException(status_code=409, detail="Transfer cannot be completed in its current state")
        if not source or not destination:
            raise HTTPException(status_code=404, detail="One of the accounts does not exist")
        if source.owner_id != actor.id:
            raise HTTPException(status_code=403, detail="Source account is not owned by this customer")
        if source.status != "active" or destination.status != "active":
            raise HTTPException(status_code=409, detail="Both accounts must be active")
        if source.currency != destination.currency or source.currency != current.currency:
            raise HTTPException(status_code=409, detail="Transfers between different currencies are not supported")
        if current.amount <= 0 or current.amount > read_limit(db, "per_transaction_limit"):
            raise HTTPException(status_code=422, detail="Transfer amount is outside the permitted range")
        if source.balance < current.amount:
            raise HTTPException(status_code=409, detail="Insufficient available balance")

        now = utcnow()
        day_start = datetime.combine(now.date(), time.min, tzinfo=timezone.utc)
        sent_today = db.scalar(select(func.coalesce(func.sum(Transfer.amount), 0)).where(
            Transfer.source_account_id == source.id,
            Transfer.status == "completed", Transfer.created_at >= day_start,
        )) or Decimal("0.00")
        daily_cap = min(source.daily_limit, read_limit(db, "daily_limit"))
        if sent_today + current.amount > daily_cap:
            raise HTTPException(status_code=409, detail="Daily transfer limit would be exceeded")

        source.balance -= current.amount
        destination.balance += current.amount
        current.status = "completed"
        db.add_all([
            LedgerEntry(transfer_id=current.id, account_id=source.id, amount=-current.amount, balance_after=source.balance),
            LedgerEntry(transfer_id=current.id, account_id=destination.id, amount=current.amount, balance_after=destination.balance),
        ])
        publish_transfer_completed(db, TransferCompleted(
            transfer_id=current.id,
            reference=current.reference,
            actor_id=actor.id,
            destination_owner_id=destination.owner_id,
            source_account_id=source.id,
            destination_account_id=destination.id,
            amount=current.amount,
            currency=current.currency,
        ))
        db.commit()
        db.refresh(current)
        return current
    except HTTPException:
        db.rollback()
        raise
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="Transfer conflicts with an existing request") from exc
    except Exception:
        db.rollback()
        raise