"""Persona sandbox/hosted KYC integration.

FINN stores only opaque inquiry IDs and decisions. Persona owns all identity
documents, selfies and extracted PII. A webhook or explicit status poll can
activate a customer after Persona reports an approved inquiry.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import re
import secrets
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from secrets import randbelow
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request, urlopen

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import Settings
from app.models import Account, KycSubmission, User, utcnow
from app.services.audit import append_audit
from app.services.limits import read_limit

TERMINAL_STATUSES = {"approved", "declined", "failed", "expired"}
ACTIVE_STATUSES = {"approved"}


class PersonaProviderError(RuntimeError):
    pass


def _headers(settings: Settings) -> dict[str, str]:
    key = settings.persona_api_key.strip()
    if not key:
        raise HTTPException(status_code=503, detail="KYC is not configured: PERSONA_API_KEY is missing")
    return {
        "Authorization": f"Bearer {key}",
        "Content-Type": "application/json",
        "Accept": "application/json",
        "Persona-Version": settings.persona_api_version.strip() or "2025-10-27",
    }


def _request(settings: Settings, path: str, payload: dict | None = None, method: str | None = None) -> dict:
    url = f"https://api.withpersona.com/api/v1{path}"
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    req = Request(url, data=data, headers=_headers(settings), method=method or ("POST" if data else "GET"))
    try:
        with urlopen(req, timeout=12) as response:
            body = response.read(1024 * 1024)
    except HTTPError as exc:
        detail = exc.read(500).decode("utf-8", "replace")
        if "inquiries.create.api is not enabled" in detail:
            raise HTTPException(status_code=403, detail=detail) from exc
        raise HTTPException(status_code=502, detail=f"Persona returned HTTP {exc.code}: {detail}") from exc
    except (TimeoutError, URLError, OSError) as exc:
        raise HTTPException(status_code=503, detail="Persona is not reachable. Try again shortly.") from exc
    try:
        result = json.loads(body.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise HTTPException(status_code=502, detail="Persona returned invalid JSON.") from exc
    if not isinstance(result, dict):
        raise HTTPException(status_code=502, detail="Persona returned an unexpected response.")
    return result


_ENVIRONMENT_IDS: dict[str, str] = {}


def resolve_environment_id(settings: Settings) -> str:
    """Get Persona's environment ID from an authenticated API response.

    Hosted template links must include this value. Reading it from the API
    response avoids hardcoding an environment ID in code or config.
    """
    key = settings.persona_api_key.strip()
    cached = _ENVIRONMENT_IDS.get(key)
    if cached:
        return cached
    req = Request("https://api.withpersona.com/api/v1/inquiries", headers=_headers(settings), method="GET")
    try:
        with urlopen(req, timeout=12) as response:
            environment_id = str(response.headers.get("persona-environment-id") or "").strip()
    except (HTTPError, TimeoutError, URLError, OSError) as exc:
        raise HTTPException(status_code=503, detail="Could not read Persona environment ID.") from exc
    if not environment_id.startswith("env_"):
        raise HTTPException(status_code=502, detail="Persona did not return a valid environment ID.")
    _ENVIRONMENT_IDS[key] = environment_id
    return environment_id


def _split_name(full_name: str) -> tuple[str, str]:
    parts = (full_name or "").strip().split()
    if len(parts) >= 2:
        return parts[0][:60], " ".join(parts[1:])[:60]
    return (parts[0] if parts else "FINN")[:60], "Customer"


def _redirect_uri(settings: Settings) -> str:
    """Return the FINN URL Persona should send the user back to."""
    return str(getattr(settings, "frontend_url", "") or "").strip().rstrip("/")


def build_verification_url(settings: Settings, user: User, submission: KycSubmission) -> str:
    """Rebuild the Persona link for an existing submission.

    A pre-created inquiry uses a stable inquiry-id link. The hosted-template
    fallback is rebuilt from the reference ID and user fields, so the link
    survives a page refresh without storing a URL in the database.
    """
    params: list[str] = []
    redirect_uri = _redirect_uri(settings)
    if submission.inquiry_id:
        params.append(f"inquiry-id={quote(submission.inquiry_id)}")
        if redirect_uri:
            params.append(f"redirect-uri={quote(redirect_uri)}")
        return "https://inquiry.withpersona.com/verify?" + "&".join(params)
    template_id = settings.persona_template_id.strip()
    if not template_id.startswith("itmpl_"):
        raise HTTPException(status_code=503, detail="KYC is not configured: PERSONA_TEMPLATE_ID is missing or invalid")
    reference_id = submission.reference_id or user.id
    first, last = _split_name(user.full_name)
    environment_id = resolve_environment_id(settings)
    params = [
        f"inquiry-template-id={quote(template_id)}",
        f"environment-id={quote(environment_id)}",
        f"reference-id={quote(reference_id)}",
        f"{quote('fields[name-first]')}={quote(first)}",
        f"{quote('fields[name-last]')}={quote(last)}",
        f"{quote('fields[email-address]')}={quote(user.email)}",
    ]
    if redirect_uri:
        params.append(f"redirect-uri={quote(redirect_uri)}")
    return "https://inquiry.withpersona.com/verify?" + "&".join(params)


def create_inquiry(db: Session, user: User, settings: Settings, submission: KycSubmission) -> dict:
    template_id = settings.persona_template_id.strip()
    if not template_id.startswith("itmpl_"):
        raise HTTPException(status_code=503, detail="KYC is not configured: PERSONA_TEMPLATE_ID is missing or invalid")
    first, last = _split_name(user.full_name)
    attributes = {
        "inquiry-template-id": template_id,
        "reference-id": user.id,
        "fields": {
            "name-first": first,
            "name-last": last,
            "email-address": user.email,
        },
    }
    redirect_uri = _redirect_uri(settings)
    if redirect_uri:
        attributes["redirect-uri"] = redirect_uri
    payload = {"data": {"attributes": attributes}}
    submission.reference_id = user.id
    submission.status = "pending"
    submission.decision = None
    submission.completed_at = None

    # Preferred: pre-create an inquiry via API. Some sandbox keys do not have
    # inquiries.create.api enabled; fall back to a generic hosted-flow link.
    try:
        result = _request(settings, "/inquiries", payload)
        data = result.get("data") if isinstance(result.get("data"), dict) else {}
        inquiry_id = str(data.get("id") or "")
        if inquiry_id.startswith("inq_"):
            submission.inquiry_id = inquiry_id
            db.commit()
            hosted_url = build_verification_url(settings, user, submission)
            return {
                "inquiry_id": inquiry_id,
                "verification_url": hosted_url,
                "status": "pending",
                "message": "Open the verification link and complete the Persona identity check.",
            }
    except HTTPException as exc:
        if exc.status_code != 403:
            raise
        submission.inquiry_id = None
        db.commit()
        hosted_url = build_verification_url(settings, user, submission)
        return {
            "inquiry_id": "",
            "verification_url": hosted_url,
            "status": "pending",
            "message": "Open the verification link and complete the Persona identity check. FINN will match the result using your reference ID.",
        }
    raise HTTPException(status_code=502, detail="Persona did not return a valid inquiry ID")


def retrieve_inquiry(settings: Settings, inquiry_id: str) -> dict:
    result = _request(settings, f"/inquiries/{quote(inquiry_id)}")
    data = result.get("data") if isinstance(result.get("data"), dict) else {}
    attributes = data.get("attributes") if isinstance(data.get("attributes"), dict) else {}
    status = str(attributes.get("status") or "pending").lower()
    reference_id = str(attributes.get("reference-id") or "")
    return {"id": str(data.get("id") or inquiry_id), "status": status, "reference_id": reference_id}


def retrieve_inquiry_by_reference(settings: Settings, reference_id: str) -> dict | None:
    result = _request(settings, f"/inquiries?reference-id={quote(reference_id)}")
    rows = result.get("data")
    if not isinstance(rows, list) or not rows:
        return None
    candidates = []
    for row in rows:
        if not isinstance(row, dict):
            continue
        attributes = row.get("attributes") if isinstance(row.get("attributes"), dict) else {}
        candidates.append((str(attributes.get("created-at") or ""), row, attributes))
    _, row, attributes = max(candidates, key=lambda item: item[0])
    return {
        "id": str(row.get("id") or ""),
        "status": str(attributes.get("status") or "pending").lower(),
        "reference_id": str(attributes.get("reference-id") or reference_id),
    }


def verify_webhook_signature(signature_header: str, raw_body: bytes, secret: str) -> bool:
    if not secret or not signature_header:
        return False
    pairs = signature_header.split(" ")
    if not pairs:
        return False
    first = pairs[0]
    timestamp_match = re.search(r"(?:^|,)\s*t=([0-9]+)", first)
    if not timestamp_match:
        return False
    timestamp = timestamp_match.group(1)
    try:
        if abs(datetime.now(timezone.utc).timestamp() - int(timestamp)) > 300:
            return False
    except ValueError:
        return False
    signed_payload = f"{timestamp}.{raw_body.decode('utf-8')}"
    expected = hmac.new(secret.encode("utf-8"), signed_payload.encode("utf-8"), hashlib.sha256).hexdigest()
    signatures = []
    for pair in pairs:
        for match in re.finditer(r"(?:^|,)\s*v1=([a-fA-F0-9]+)", pair):
            signatures.append(match.group(1))
    return any(secrets.compare_digest(expected, value.lower()) for value in signatures)


def _create_account(db: Session, user: User) -> Account:
    existing = db.scalar(select(Account).where(Account.owner_id == user.id, Account.status != "closed"))
    if existing:
        return existing
    for _ in range(10):
        number = f"62{randbelow(10**16):016d}"
        if not db.scalar(select(Account.id).where(Account.account_number == number)):
            break
    else:
        raise PersonaProviderError("Could not allocate a unique FINN account number")
    account = Account(
        owner_id=user.id, account_number=number, account_type="savings",
        currency="CNY", balance=Decimal("0.00"), status="active",
        daily_limit=read_limit(db, "daily_limit"),
    )
    db.add(account)
    db.flush()
    return account


def apply_inquiry_status(db: Session, submission: KycSubmission, inquiry: dict, settings: Settings) -> dict:
    status = inquiry["status"]
    if status not in TERMINAL_STATUSES and status != "completed":
        return {"status": submission.status, "activated": False}

    if status == "completed":
        # Some templates have no workflow. Completion alone is not approval.
        submission.status = "manual_review"
        submission.decision = "completed_without_decision"
        submission.completed_at = utcnow()
        db.commit()
        return {"status": submission.status, "activated": False}

    submission.status = status
    submission.decision = status
    submission.completed_at = utcnow()
    activated = False
    user = db.get(User, submission.user_id)
    if status in ACTIVE_STATUSES and user and user.status == "pending" and user.email_verified:
        account = _create_account(db, user)
        user.status = "active"
        append_audit(
            db, actor_id=user.id, event_type="kyc.persona_approved",
            entity_type="user", entity_id=user.id,
            details={"inquiry_id": submission.inquiry_id, "account_id": account.id,
                     "provider": "persona_sandbox" if settings.persona_api_key.strip().startswith("persona_sandbox") else "persona"},
        )
        activated = True
    elif status in {"declined", "failed", "expired"} and user:
        append_audit(
            db, actor_id=user.id, event_type="kyc.persona_rejected",
            entity_type="user", entity_id=user.id,
            details={"inquiry_id": submission.inquiry_id, "decision": status},
        )
    db.commit()
    return {"status": status, "activated": activated}
