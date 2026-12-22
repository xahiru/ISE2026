"""Transfer and ledger query repository."""

from sqlalchemy import select
from sqlalchemy.orm import Session
from app.models import Transfer


class TransferRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_by_idempotency_key(self, key: str) -> Transfer | None:
        return self.db.scalar(select(Transfer).where(Transfer.idempotency_key == key))

    def get_for_owner(self, transfer_id: str, owner_id: str, *, lock: bool = False) -> Transfer | None:
        stmt = select(Transfer).where(Transfer.id == transfer_id, Transfer.created_by == owner_id)
        if lock:
            stmt = stmt.with_for_update()
        return self.db.scalar(stmt)
