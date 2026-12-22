"""Database-backed policy values with environment defaults for first boot."""

from decimal import Decimal
from sqlalchemy.orm import Session
from app.config import get_settings
from app.models import SystemLimit


def read_limit(db: Session, key: str) -> Decimal:
    settings = get_settings()
    defaults = {
        "per_transaction_limit": settings.transfer_per_transaction_limit,
        "daily_limit": settings.transfer_daily_limit,
        "email_verification_threshold": settings.transfer_email_verification_threshold,
    }
    row = db.get(SystemLimit, key)
    return row.value if row else defaults[key]


def read_limits(db: Session) -> dict[str, Decimal]:
    return {key: read_limit(db, key) for key in (
        "per_transaction_limit", "daily_limit", "email_verification_threshold"
    )}