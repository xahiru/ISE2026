"""Simulated external deposit settlement.

A deposit starts as pending. The settlement task locks the deposit and account,
posts a single ledger credit, and marks the deposit completed. Failed settlement
never changes the account balance.
"""

import time
from sqlalchemy import select
from app.database import SessionLocal
from app.models import Account, Deposit, LedgerEntry, Notification, utcnow
from app.services.audit import append_audit


def settle_deposit(deposit_id: str, delay_seconds: float = 5.0) -> None:
    if delay_seconds > 0:
        time.sleep(delay_seconds)
    settle_deposit_now(deposit_id)


def settle_deposit_now(deposit_id: str) -> None:
    try:
        with SessionLocal() as db:
            deposit = db.scalar(select(Deposit).where(Deposit.id == deposit_id).with_for_update())
            if not deposit or deposit.status != "pending":
                return
            account = db.scalar(select(Account).where(Account.id == deposit.account_id).with_for_update())
            now = utcnow()

            failure_reason = None
            if deposit.simulate_failure:
                failure_reason = "Simulated external bank settlement failure"
            elif not account or account.status != "active":
                failure_reason = "Destination account is not active"

            if failure_reason:
                deposit.status = "failed"
                deposit.failure_reason = failure_reason
                deposit.settled_at = now
                db.add(Notification(
                    user_id=deposit.user_id,
                    title="Deposit failed",
                    message=f"Deposit {deposit.reference} for {deposit.amount} {deposit.currency} could not be settled: {failure_reason}.",
                ))
                append_audit(db, actor_id=deposit.user_id, event_type="deposit.failed",
                             entity_type="deposit", entity_id=deposit.id,
                             details={"reference": deposit.reference, "amount": str(deposit.amount),
                                      "reason": failure_reason})
                db.commit()
                return

            account.balance += deposit.amount
            deposit.status = "completed"
            deposit.settled_at = now
            db.add(LedgerEntry(
                transfer_id=None,
                account_id=account.id,
                amount=deposit.amount,
                balance_after=account.balance,
                entry_type="deposit",
                memo=deposit.reference,
            ))
            db.add(Notification(
                user_id=deposit.user_id,
                title="Deposit completed",
                message=f"Deposit {deposit.reference} for {deposit.amount} {deposit.currency} from {deposit.external_bank} is now available.",
            ))
            append_audit(db, actor_id=deposit.user_id, event_type="deposit.completed",
                         entity_type="deposit", entity_id=deposit.id,
                         details={"reference": deposit.reference, "amount": str(deposit.amount),
                                  "account_id": account.id, "external_bank": deposit.external_bank})
            db.commit()
    except Exception:
        # Never leave a deposit stuck pending after an unexpected settlement error.
        try:
            with SessionLocal() as db:
                deposit = db.scalar(select(Deposit).where(Deposit.id == deposit_id).with_for_update())
                if deposit and deposit.status == "pending":
                    deposit.status = "failed"
                    deposit.failure_reason = "Settlement processing error"
                    deposit.settled_at = utcnow()
                    db.commit()
        except Exception:
            pass
