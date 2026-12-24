"""Observers that audit and notify on completed bank transfers."""

from sqlalchemy.orm import Session
from app.events import TransferCompleted, subscribe_transfer_completed
from app.services.audit import append_audit
from app.services.notifications import notify


def audit_completed_transfer(db: Session, event: TransferCompleted) -> None:
    append_audit(
        db, actor_id=event.actor_id, event_type="transfer.completed",
        entity_type="transfer", entity_id=event.transfer_id,
        details={
            "reference": event.reference, "amount": str(event.amount),
            "currency": event.currency, "source_account": event.source_account_id,
            "destination_account": event.destination_account_id,
        },
    )


def notify_completed_transfer(db: Session, event: TransferCompleted) -> None:
    notify(db, event.actor_id, "Transfer completed", f"Transfer {event.reference} was completed.")
    notify(db, event.destination_owner_id, "Incoming transfer", "An incoming transfer was credited to your account.")


subscribe_transfer_completed(audit_completed_transfer)
subscribe_transfer_completed(notify_completed_transfer)
