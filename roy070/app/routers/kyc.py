"""Persona KYC onboarding API."""

import json
from datetime import timedelta
from uuid import uuid4
from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db
from app.dependencies import get_current_user_allow_pending
from app.models import KycSubmission, User, utcnow
from app.schemas import KycStartOut, KycStatusOut
from app.services import persona_kyc

router = APIRouter(prefix="/api/kyc", tags=["kyc"])


def _latest(db: Session, user: User) -> KycSubmission | None:
    return db.scalar(select(KycSubmission).where(
        KycSubmission.user_id == user.id
    ).order_by(KycSubmission.created_at.desc()).with_for_update())


@router.get("/status", response_model=KycStatusOut)
def kyc_status(user: User = Depends(get_current_user_allow_pending), db: Session = Depends(get_db)):
    settings = get_settings()
    configured = bool(settings.persona_api_key.strip() and settings.persona_template_id.strip())
    submission = _latest(db, user)
    if not submission:
        return KycStatusOut(configured=configured, status="not_started", activated=user.status == "active",
                            verified=False, message="Identity verification has not been started.")
    verification_url = None
    if configured:
        try:
            if submission.status == "pending":
                inquiry = None
                if submission.inquiry_id:
                    inquiry = persona_kyc.retrieve_inquiry(settings, submission.inquiry_id)
                elif submission.reference_id:
                    inquiry = persona_kyc.retrieve_inquiry_by_reference(settings, submission.reference_id)
                if inquiry:
                    persona_kyc.apply_inquiry_status(db, submission, inquiry, settings)
            verification_url = persona_kyc.build_verification_url(settings, user, submission)
        except HTTPException:
            pass
    return KycStatusOut(
        configured=configured, status=submission.status, activated=user.status == "active",
        verified=submission.status == "approved",
        message={
            "pending": "Identity verification is in progress.",
            "approved": "Identity verification was approved.",
            "declined": "Identity verification was declined. You can start a new attempt.",
            "failed": "Identity verification failed. You can start a new attempt.",
            "expired": "The verification link expired. Start a new attempt.",
            "manual_review": "Persona completed the check without a decision. Contact support.",
        }.get(submission.status, "Identity verification status is unavailable."),
        inquiry_id=submission.inquiry_id,
        verification_url=verification_url,
    )


@router.post("/start", response_model=KycStartOut)
def kyc_start(user: User = Depends(get_current_user_allow_pending), db: Session = Depends(get_db)):
    settings = get_settings()
    if user.role != "customer":
        raise HTTPException(status_code=403, detail="Only customers complete identity verification")
    existing = _latest(db, user)
    if existing and existing.status == "approved":
        raise HTTPException(status_code=409, detail="Identity verification is already complete")
    recent = db.scalar(select(func.count()).select_from(KycSubmission).where(
        KycSubmission.user_id == user.id, KycSubmission.created_at >= utcnow() - timedelta(minutes=1)
    )) or 0
    if recent >= 5:
        raise HTTPException(status_code=429, detail="Too many verification attempts. Wait one minute.")
    submission = existing
    if not submission:
        submission = KycSubmission(id=str(uuid4()), user_id=user.id,
                                   reference_id=user.id, status="pending")
        db.add(submission)
        db.commit()
        db.refresh(submission)
    if submission.inquiry_id and submission.status == "pending":
        settings = get_settings()
        try:
            inquiry = persona_kyc.retrieve_inquiry(settings, submission.inquiry_id)
            result = persona_kyc.apply_inquiry_status(db, submission, inquiry, settings)
            if result.get("activated"):
                raise HTTPException(status_code=409, detail="Identity verification is already complete")
        except HTTPException:
            raise
    return persona_kyc.create_inquiry(db, user, settings, submission)


@router.post("/webhook")
async def kyc_webhook(request: Request, db: Session = Depends(get_db)):
    settings = get_settings()
    secret = settings.persona_webhook_secret.strip()
    if not secret:
        raise HTTPException(status_code=503, detail="KYC webhook is not configured")
    raw = await request.body()
    signature = request.headers.get("persona-signature", "")
    if not persona_kyc.verify_webhook_signature(signature, raw, secret):
        raise HTTPException(status_code=401, detail="Invalid Persona webhook signature")
    try:
        payload = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise HTTPException(status_code=400, detail="Invalid webhook payload") from exc
    data = payload.get("data") if isinstance(payload, dict) else None
    attributes = data.get("attributes") if isinstance(data, dict) else None
    event_name = str(attributes.get("name") or "") if isinstance(attributes, dict) else ""
    if not event_name.startswith("inquiry."):
        return {"received": True, "ignored": True}
    event_payload = attributes.get("payload") if isinstance(attributes, dict) else None
    event_data = event_payload.get("data") if isinstance(event_payload, dict) else None
    event_attrs = event_data.get("attributes") if isinstance(event_data, dict) else None
    inquiry_id = str(event_data.get("id") or "") if isinstance(event_data, dict) else ""
    reference_id = str(event_attrs.get("reference-id") or "") if isinstance(event_attrs, dict) else ""
    if not inquiry_id.startswith("inq_") and not reference_id:
        return {"received": True, "ignored": True}
    submission = None
    if inquiry_id.startswith("inq_"):
        submission = db.scalar(select(KycSubmission).where(
            KycSubmission.inquiry_id == inquiry_id
        ).with_for_update())
    if not submission and reference_id:
        submission = db.scalar(select(KycSubmission).where(
            KycSubmission.reference_id == reference_id
        ).order_by(KycSubmission.created_at.desc()).with_for_update())
    if not submission:
        return {"received": True, "ignored": True}
    if inquiry_id.startswith("inq_") and submission.inquiry_id != inquiry_id:
        submission.inquiry_id = inquiry_id
    try:
        inquiry = (
            persona_kyc.retrieve_inquiry(settings, inquiry_id)
            if inquiry_id.startswith("inq_")
            else persona_kyc.retrieve_inquiry_by_reference(settings, reference_id)
        )
    except HTTPException:
        # Unknown/redacted/unretrievable events are not actionable.
        return {"received": True, "ignored": True}
    if not inquiry:
        return {"received": True, "ignored": True}
    if submission.reference_id and inquiry["reference_id"] and inquiry["reference_id"] != submission.reference_id:
        raise HTTPException(status_code=400, detail="Persona reference ID does not match this submission")
    result = persona_kyc.apply_inquiry_status(db, submission, inquiry, settings)
    return {"received": True, **result}
