"""Database-backed notifications. Email/SMS delivery is intentionally not faked."""

from sqlalchemy.orm import Session
from app.models import Notification


def notify(db: Session, user_id: str, title: str, message: str) -> Notification:
    event = Notification(user_id=user_id, title=title, message=message)
    db.add(event)
    db.flush()
    return event