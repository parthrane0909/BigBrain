"""Chat routes: SSE streaming + conversation persistence + retrieval modes."""
from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.exceptions import NotFoundError
from app.db.session import get_db
from app.models.conversation import Conversation, Message, MessageRole
from app.schemas.chat import ChatRequest, CitationOut, ConversationOut, MessageOut
from app.services.rag.rag_service import stream_chat

router = APIRouter(tags=["chat"])


@router.post("/api/notebooks/{notebook_id}/chat")
def chat(notebook_id: uuid.UUID, payload: ChatRequest, db: Session = Depends(get_db)) -> StreamingResponse:
    generator = stream_chat(
        db,
        notebook_id=notebook_id,
        question=payload.question,
        conversation_id=payload.conversation_id,
        mode=payload.mode,
        selected_source_ids=payload.selected_source_ids,
        top_k=payload.top_k,
        max_history=settings.max_history_messages,
    )
    return StreamingResponse(
        generator,
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no", "Connection": "keep-alive"},
    )


@router.get("/api/notebooks/{notebook_id}/conversations", response_model=list[ConversationOut])
def list_conversations(notebook_id: uuid.UUID, q: str | None = None, db: Session = Depends(get_db)) -> list[ConversationOut]:
    """Notebook-scoped; optional `q` searches title + user message text. No cross-notebook leakage."""
    stmt = select(Conversation).where(Conversation.notebook_id == notebook_id)
    if q and q.strip():
        like = f"%{q.strip()}%"
        # search title OR any message content (esp. user questions)
        matching_ids = select(Message.conversation_id).where(Message.content.ilike(like)).distinct()
        stmt = stmt.where((Conversation.title.ilike(like)) | (Conversation.id.in_(matching_ids)))
    stmt = stmt.order_by(Conversation.updated_at.desc())
    return [ConversationOut.model_validate(c) for c in db.execute(stmt).scalars().all()]


@router.get("/api/notebooks/{notebook_id}/conversation", response_model=ConversationOut | None)
def primary_conversation(notebook_id: uuid.UUID, db: Session = Depends(get_db)) -> ConversationOut | None:
    """The canonical continuous conversation for a notebook (earliest), or null."""
    from sqlalchemy import select as _select
    conv = db.execute(_select(Conversation).where(Conversation.notebook_id == notebook_id).order_by(Conversation.created_at.asc()).limit(1)).scalar_one_or_none()
    return ConversationOut.model_validate(conv) if conv else None


@router.get("/api/conversations/{conversation_id}", response_model=ConversationOut)
def get_conversation(conversation_id: uuid.UUID, db: Session = Depends(get_db)) -> ConversationOut:
    conv = _get_conv(db, conversation_id)
    return ConversationOut.model_validate(conv)


@router.get("/api/conversations/{conversation_id}/messages", response_model=list[MessageOut])
def get_messages(conversation_id: uuid.UUID, db: Session = Depends(get_db)) -> list[MessageOut]:
    conv = _get_conv(db, conversation_id)
    stmt = select(Message).where(Message.conversation_id == conv.id).order_by(Message.created_at, Message.id)
    out: list[MessageOut] = []
    for m in db.execute(stmt).scalars().all():
        cites = [
            CitationOut(
                source_id=c.source_id,
                source_filename="",
                chunk_id=c.chunk_id,
                page_number=c.page_number,
                cited_text=c.cited_text,
            )
            for c in m.citations
        ]
        out.append(MessageOut(id=m.id, conversation_id=m.conversation_id, role=MessageRole(m.role), content=m.content, created_at=m.created_at, citations=cites))
    return out


@router.delete("/api/notebooks/{notebook_id}/conversations/{conversation_id}", status_code=204)
def clear_conversation(notebook_id: uuid.UUID, conversation_id: uuid.UUID, db: Session = Depends(get_db)) -> None:
    conv = _get_conv(db, conversation_id)
    if conv.notebook_id != notebook_id:
        raise NotFoundError("Conversation not found in notebook", code="conversation_not_found")
    db.delete(conv)
    db.commit()


def _get_conv(db: Session, conversation_id: uuid.UUID) -> Conversation:
    conv = db.get(Conversation, conversation_id)
    if conv is None:
        raise NotFoundError("Conversation not found", code="conversation_not_found")
    return conv
