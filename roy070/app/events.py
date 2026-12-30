"""Small observer registry for domain events."""

from dataclasses import dataclass
from decimal import Decimal
from typing import Callable
from sqlalchemy.orm import Session


@dataclass(frozen=True)
class TransferCompleted:
    transfer_id: str
    reference: str
    actor_id: str
    destination_owner_id: str
    source_account_id: str
    destination_account_id: str
    amount: Decimal
    currency: str


TransferCompletedHandler = Callable[[Session, TransferCompleted], None]
_TRANSFER_COMPLETED_HANDLERS: list[TransferCompletedHandler] = []


def subscribe_transfer_completed(handler: TransferCompletedHandler) -> None:
    if handler not in _TRANSFER_COMPLETED_HANDLERS:
        _TRANSFER_COMPLETED_HANDLERS.append(handler)


def publish_transfer_completed(db: Session, event: TransferCompleted) -> None:
    """Notify every registered observer inside the caller's transaction."""
    for handler in tuple(_TRANSFER_COMPLETED_HANDLERS):
        handler(db, event)
