"""Account lookup repository with explicit owner scoping."""

from sqlalchemy import select
from sqlalchemy.orm import Session
from app.models import Account, User


class AccountRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_owned(self, account_id: str, owner_id: str, *, lock: bool = False) -> Account | None:
        stmt = select(Account).where(Account.id == account_id, Account.owner_id == owner_id)
        if lock:
            stmt = stmt.with_for_update()
        return self.db.scalar(stmt)

    def list_for_owner(self, owner_id: str) -> list[Account]:
        return self.db.scalars(
            select(Account).where(Account.owner_id == owner_id).order_by(Account.created_at.desc())
        ).all()

    def get_by_account_number(self, account_number: str, *, lock: bool = False) -> Account | None:
        stmt = select(Account).where(Account.account_number == account_number)
        if lock:
            stmt = stmt.with_for_update()
        return self.db.scalar(stmt)
