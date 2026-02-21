from typing import List

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from auth.jwt_handler import get_current_user
from database import get_db
from models import ChatMessage, User
from schemas import ChatHistoryResponse, ChatRequest, ChatResponse
from services.gemini_service import generate_branding_chat

router = APIRouter(tags=["chat"])


@router.post("/chat", response_model=ChatResponse)
def chat_with_assistant(
    payload: ChatRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ChatResponse:
    recent: List[ChatMessage] = (
        db.query(ChatMessage)
        .filter(ChatMessage.user_id == current_user.id)
        .order_by(ChatMessage.created_at.desc())
        .limit(5)
        .all()
    )
    history = [(item.message, item.reply) for item in reversed(recent)]

    reply = generate_branding_chat(payload.message.strip(), history=history)

    saved = ChatMessage(
        user_id=current_user.id,
        message=payload.message.strip(),
        reply=reply,
    )
    db.add(saved)
    db.commit()
    db.refresh(saved)

    return ChatResponse(reply=reply, message_id=saved.id)


@router.get("/chat/history", response_model=ChatHistoryResponse)
def chat_history(
    limit: int = Query(default=20, ge=1, le=200),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ChatHistoryResponse:
    rows = (
        db.query(ChatMessage)
        .filter(ChatMessage.user_id == current_user.id)
        .order_by(ChatMessage.created_at.desc())
        .limit(limit)
        .all()
    )
    return ChatHistoryResponse(items=rows)
