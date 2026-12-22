"""Append-only, hash-chained audit events stored in PostgreSQL."""

import hashlib
import json
from datetime import datetime, timezone
from sqlalchemy import select, text
from sqlalchemy.orm import Session
from app.models import AuditLog

GENESIS_HASH = "0" * 64


def _digest(payload: dict) -> str:
    encoded = json.dumps(payload, sort_keys=True, separators=(",", ":"), default=str).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def append_audit(db: Session, *, actor_id: str | None, event_type: str, entity_type: str,
                 entity_id: str | None = None, details: dict | None = None) -> AuditLog:
    # Serialize writers so simultaneous transactions cannot fork the chain.
    db.execute(text("SELECT pg_advisory_xact_lock(hashtext('finn_audit_chain'))"))
    previous = db.scalar(select(AuditLog).order_by(AuditLog.id.desc()).with_for_update())
    previous_hash = previous.entry_hash if previous else GENESIS_HASH
    created_at = datetime.now(timezone.utc)
    payload = {
        "actor_id": actor_id, "event_type": event_type, "entity_type": entity_type,
        "entity_id": entity_id, "details": details or {},
        "previous_hash": previous_hash, "created_at": created_at.isoformat(),
    }
    entry = AuditLog(
        actor_id=actor_id, event_type=event_type, entity_type=entity_type,
        entity_id=entity_id, details=details or {}, previous_hash=previous_hash,
        entry_hash=_digest(payload), created_at=created_at,
    )
    db.add(entry)
    db.flush()
    return entry


def verify_audit_chain(db: Session) -> dict:
    rows = db.scalars(select(AuditLog).order_by(AuditLog.id.asc())).all()
    previous_hash = GENESIS_HASH
    for row in rows:
        created = row.created_at
        if created.tzinfo is None:
            created = created.replace(tzinfo=timezone.utc)
        payload = {
            "actor_id": row.actor_id, "event_type": row.event_type,
            "entity_type": row.entity_type, "entity_id": row.entity_id,
            "details": row.details, "previous_hash": previous_hash,
            "created_at": created.isoformat(),
        }
        expected = _digest(payload)
        if row.previous_hash != previous_hash or row.entry_hash != expected:
            return {"valid": False, "checked": rows.index(row), "broken_entry_id": row.id}
        previous_hash = row.entry_hash
    return {"valid": True, "checked": len(rows), "broken_entry_id": None}