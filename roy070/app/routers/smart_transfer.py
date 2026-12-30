"""Smart Transfer agent: model proposes, customer confirms, bank enforces."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.models import User
from app.schemas import SmartTransferDraftRequest
from app.services.smart_transfer_agent import (
    AgentTransferError,
    AgentUnsupportedOperation,
    cancel_draft,
    confirm_draft,
    create_draft,
)

router = APIRouter(prefix="/api/assistant/transfer", tags=["smart transfer agent"])


@router.post("/draft")
def draft_transfer(
    payload: SmartTransferDraftRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        return create_draft(db, user, payload.message)
    except AgentUnsupportedOperation as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc
    except AgentTransferError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


@router.post("/drafts/{draft_id}/confirm")
def confirm_transfer_draft(
    draft_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        return confirm_draft(db, user, draft_id)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except AgentTransferError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc


@router.post("/drafts/{draft_id}/cancel")
def cancel_transfer_draft(
    draft_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        return cancel_draft(db, user, draft_id)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except AgentTransferError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
