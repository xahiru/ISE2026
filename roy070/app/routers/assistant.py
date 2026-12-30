"""Read only personal finance assistant endpoints."""

from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.models import AssistantConversation, AssistantMessage, User
from app.schemas import AssistantChatRequest
from app.services.audit import append_audit
from app.services.read_only_assistant import (
    AssistantConfigurationError,
    AssistantProviderError,
    build_assistant_messages,
    customer_finance_context,
    generate_assistant_reply,
    local_model_status,
)

router = APIRouter(prefix="/api/assistant", tags=["read only assistant"])


@router.get("/status")
def status_check(user: User = Depends(get_current_user)):
    """Report whether the configured local model is reachable and loaded."""
    return local_model_status()


@router.get("/conversations/{conversation_id}")
def get_conversation(
    conversation_id: str,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    conversation = db.scalar(
        select(AssistantConversation).where(
            AssistantConversation.id == conversation_id,
            AssistantConversation.user_id == user.id,
        )
    )
    if conversation is None:
        raise HTTPException(status_code=404, detail="Conversation not found")

    messages = db.scalars(
        select(AssistantMessage)
        .where(
            AssistantMessage.conversation_id == conversation.id,
            AssistantMessage.user_id == user.id,
        )
        .order_by(AssistantMessage.sequence.desc())
        .limit(50)
    ).all()
    messages.reverse()
    return {
        "conversation_id": conversation.id,
        "title": conversation.title,
        "messages": [{
            "id": message.id,
            "role": message.role,
            "content": message.content,
            "created_at": message.created_at,
        } for message in messages],
        "read_only": True,
    }


@router.post("/chat")
def chat(
    payload: AssistantChatRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    recent_requests = db.scalar(
        select(func.count())
        .select_from(AssistantMessage)
        .where(
            AssistantMessage.user_id == user.id,
            AssistantMessage.role == "user",
            AssistantMessage.created_at >= datetime.now(timezone.utc) - timedelta(minutes=1),
        )
    ) or 0
    if recent_requests >= 15:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="FINN AI is receiving requests too quickly. Wait one minute and try again.",
        )

    if payload.conversation_id:
        conversation = db.scalar(
            select(AssistantConversation)
            .where(
                AssistantConversation.id == payload.conversation_id,
                AssistantConversation.user_id == user.id,
            )
            .with_for_update()
        )
        if conversation is None:
            raise HTTPException(status_code=404, detail="Conversation not found")
    else:
        conversation = AssistantConversation(
            user_id=user.id,
            title=payload.message[:120],
            next_sequence=1,
        )
        db.add(conversation)
        db.flush()

    previous = db.scalars(
        select(AssistantMessage)
        .where(
            AssistantMessage.conversation_id == conversation.id,
            AssistantMessage.user_id == user.id,
        )
        .order_by(AssistantMessage.sequence.desc())
        .limit(12)
    ).all()
    history = [
        {"role": message.role, "content": message.content}
        for message in reversed(previous)
    ]
    context = customer_finance_context(db, user)
    messages = build_assistant_messages(context, history, payload.message)

    try:
        answer = generate_assistant_reply(messages)
    except AssistantConfigurationError as exc:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc
    except AssistantProviderError as exc:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc

    now = datetime.now(timezone.utc)
    first_sequence = conversation.next_sequence
    db.add_all([
        AssistantMessage(
            conversation_id=conversation.id,
            user_id=user.id,
            sequence=first_sequence,
            role="user",
            content=payload.message,
        ),
        AssistantMessage(
            conversation_id=conversation.id,
            user_id=user.id,
            sequence=first_sequence + 1,
            role="assistant",
            content=answer,
        ),
    ])
    conversation.next_sequence = first_sequence + 2
    conversation.updated_at = now
    append_audit(
        db,
        actor_id=user.id,
        event_type="assistant.read_only_chat",
        entity_type="assistant_conversation",
        entity_id=conversation.id,
        details={"model": "configured_local_model", "message_count": 2},
    )
    db.commit()
    return {
        "conversation_id": conversation.id,
        "message": answer,
        "created_at": now,
        "read_only": True,
        "actions_performed": False,
    }
