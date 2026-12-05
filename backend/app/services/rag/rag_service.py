"""RAG orchestration + SSE streaming + persistence. Grounded, citation-mapped, no fabrication."""
from __future__ import annotations

import json
import time
import uuid
from collections.abc import Iterator

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import LLMNotConfigured, NotFoundError
from app.core.logging import get_logger
from app.models.conversation import Citation, Conversation, Message, MessageRole
from app.models.notebook import Notebook
from app.schemas.chat import CitationOut, RetrievalMode
from app.services.citations.citation_mapper import map_citations
from app.services.llm.llm_service import LLMProviderError, get_llm_service
from app.services.rag.prompts import CONTEXT_TEMPLATE, SYSTEM_PROMPT
from app.services.retrieval.context_builder import build_context
from app.services.retrieval.retrieval_service import completed_source_ids, retrieve

_request_counter = 0

logger = get_logger(__name__)

INSUFFICIENT = "The provided sources do not contain enough information to answer this."


def _sse(event: str, data: dict) -> str:
    return f"event: {event}\ndata: {json.dumps(data, default=str)}\n\n"


def _get_or_create_conversation(db: Session, notebook_id: uuid.UUID, conversation_id: uuid.UUID | None, question: str) -> Conversation:
    nb = db.get(Notebook, notebook_id)
    if nb is None:
        raise NotFoundError(f"Notebook {notebook_id} not found", code="notebook_not_found")
    if conversation_id is not None:
        conv = db.get(Conversation, conversation_id)
        if conv is None or conv.notebook_id != notebook_id:
            raise NotFoundError("Conversation not found in notebook", code="conversation_not_found")
        return conv
    # ONE continuous conversation per notebook: reuse canonical (earliest) conversation; preserve legacy records.
    existing = db.execute(
        select(Conversation).where(Conversation.notebook_id == notebook_id).order_by(Conversation.created_at.asc()).limit(1)
    ).scalar_one_or_none()
    if existing is not None:
        return existing
    conv = Conversation(notebook_id=notebook_id, title=question.strip()[:80] or "New conversation")
    db.add(conv)
    db.commit()
    db.refresh(conv)
    return conv


def _history(db: Session, conversation_id: uuid.UUID, limit: int) -> list[dict]:
    stmt = (
        select(Message)
        .where(Message.conversation_id == conversation_id)
        .order_by(Message.created_at.desc())
        .limit(limit)
    )
    msgs = list(db.execute(stmt).scalars().all())[::-1]
    return [{"role": m.role, "content": m.content} for m in msgs if m.role in ("user", "assistant")]


def stream_chat(
    db: Session,
    *,
    notebook_id: uuid.UUID,
    question: str,
    conversation_id: uuid.UUID | None,
    mode: RetrievalMode,
    selected_source_ids: list[uuid.UUID],
    top_k: int | None,
    max_history: int,
) -> Iterator[str]:
    t_start = time.perf_counter()
    ttft_ms: float | None = None
    global _request_counter
    _request_counter += 1
    request_id = f"chat-{_request_counter}-{uuid.uuid4().hex[:8]}"
    timings: dict[str, float] = {"chat_request_received_ms": 0.0}
    logger.info("chat_request_received request_id=%s notebook=%s mode=%s", request_id, notebook_id, mode.value)

    try:
        conv = _get_or_create_conversation(db, notebook_id, conversation_id, question)
    except NotFoundError as exc:
        yield _sse("error", {"code": exc.code, "message": exc.message})
        return

    # Persist user message.
    user_msg = Message(conversation_id=conv.id, role=MessageRole.USER.value, content=question)
    db.add(user_msg)
    db.commit()

    # Build bounded history BEFORE adding current question (exclude just-added).
    history = _history(db, conv.id, max_history + 1)
    history = [h for h in history if not (h["role"] == "user" and h["content"] == question)][-max_history:]

    eligible = completed_source_ids(db, notebook_id)

    # Validate selected sources belong to notebook + are completed.
    selected = selected_source_ids
    if mode == RetrievalMode.SELECTED:
        eligible_set = {str(i) for i in eligible}
        selected = [i for i in selected_source_ids if str(i) in eligible_set]

    try:
        result = retrieve(
            db,
            notebook_id=notebook_id,
            query=question,
            top_k=top_k,
            mode=mode.value,
            selected_source_ids=selected,
            eligible_source_ids=eligible,
        )
    except Exception as exc:  # noqa: BLE001
        logger.error("Retrieval failed: %s", exc)
        yield _sse("error", {"code": "retrieval_failed", "message": "Source retrieval failed."})
        return

    chunks = result.chunks
    timings["embedding_duration_ms"] = round(result.embedding_latency_ms, 2)
    timings["retrieval_duration_ms"] = round(result.retrieval_latency_ms, 2)
    citations: list[CitationOut] = map_citations(chunks)

    yield _sse("start", {
        "conversation_id": str(conv.id),
        "message_id": None,
        "citation_count": len(citations),
    })

    # Emit citations up front so UI can render even before/without text.
    for c in citations:
        yield _sse("citation", c.model_dump(mode="json"))

    # LLM
    llm = get_llm_service()
    try:
        llm.ensure_configured()
    except LLMNotConfigured as exc:
        yield _sse("error", {"code": exc.code, "message": exc.message})
        return

    _tc = time.perf_counter()
    context = build_context(chunks)
    timings["context_build_duration_ms"] = round((time.perf_counter() - _tc) * 1000.0, 2)

    # Insufficient evidence: no retrieved chunks -> do not call LLM; say so plainly.
    if not chunks:
        assistant_text = INSUFFICIENT
        db.add(Message(conversation_id=conv.id, role=MessageRole.ASSISTANT.value, content=assistant_text))
        db.commit()
        yield _sse("token", {"delta": assistant_text})
        total_ms = (time.perf_counter() - t_start) * 1000.0
        yield _sse("complete", {
            "message_id": None, "conversation_id": str(conv.id), "citations": [],
            "metrics": {"query_embedding_ms": round(result.embedding_latency_ms, 2),
                        "vector_retrieval_ms": round(result.retrieval_latency_ms, 2),
                        "time_to_first_token_ms": round((time.perf_counter() - t_start) * 1000.0, 2),
                        "complete_response_ms": round(total_ms, 2), "retrieved_chunks": 0},
        })
        return

    user_content = CONTEXT_TEMPLATE.format(context=context, question=question)
    messages = [{"role": "system", "content": SYSTEM_PROMPT}, *history, {"role": "user", "content": user_content}]

    assistant_text_parts: list[str] = []
    _tg = time.perf_counter()
    timings["groq_time_to_first_token_ms"] = None  # type: ignore[assignment]
    try:
        for delta in llm.stream_chat(messages):
            if ttft_ms is None:
                ttft_ms = (time.perf_counter() - t_start) * 1000.0
                timings["groq_time_to_first_token_ms"] = round((time.perf_counter() - _tg) * 1000.0, 2)  # type: ignore[assignment]
            assistant_text_parts.append(delta)
            yield _sse("token", {"delta": delta})
    except (LLMNotConfigured, LLMProviderError) as exc:
        code = getattr(exc, "code", "llm_error")
        yield _sse("error", {"code": code, "message": str(exc)})
        return

    timings["generation_duration_ms"] = round((time.perf_counter() - _tg) * 1000.0, 2)
    assistant_text = "".join(assistant_text_parts).strip()

    # Persist assistant message + citations.
    assistant_msg = Message(conversation_id=conv.id, role=MessageRole.ASSISTANT.value, content=assistant_text)
    db.add(assistant_msg)
    db.commit()
    db.refresh(assistant_msg)

    for c in citations:
        db.add(Citation(
            message_id=assistant_msg.id,
            source_id=c.source_id,
            chunk_id=c.chunk_id,
            page_number=c.page_number,
            cited_text=c.cited_text,
        ))
    db.commit()

    total_ms = (time.perf_counter() - t_start) * 1000.0
    timings["total_duration_ms"] = round(total_ms, 2)
    logger.info("chat_complete request_id=%s %s", request_id, json.dumps(timings))
    yield _sse("complete", {
        "message_id": str(assistant_msg.id),
        "conversation_id": str(conv.id),
        "citations": [c.model_dump(mode="json") for c in citations],
        "metrics": {
            "query_embedding_ms": round(result.embedding_latency_ms, 2),
            "vector_retrieval_ms": round(result.retrieval_latency_ms, 2),
            "time_to_first_token_ms": round(ttft_ms, 2) if ttft_ms is not None else None,
            "complete_response_ms": round(total_ms, 2),
            "retrieved_chunks": len(chunks),
            "request_id": request_id,
            "stages": timings,
        },
    })
