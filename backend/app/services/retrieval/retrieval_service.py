"""Retrieval service: pgvector cosine search, notebook + COMPLETED + source filters. Top-k."""
from __future__ import annotations

import time
import uuid
from dataclasses import dataclass

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.logging import get_logger
from app.models.source import SourceStatus
from app.services.embeddings.embedding_service import get_embedding_service

logger = get_logger(__name__)


@dataclass
class RetrievedChunk:
    chunk_id: uuid.UUID
    source_id: uuid.UUID
    filename: str
    page_number: int | None
    content: str
    distance: float
    original_url: str | None
    file_path: str | None
    source_type: str


@dataclass
class RetrievalResult:
    chunks: list[RetrievedChunk]
    embedding_latency_ms: float
    retrieval_latency_ms: float


SQL_BASE = """
SELECT
    c.id AS chunk_id,
    c.source_id AS source_id,
    s.filename AS filename,
    c.page_number AS page_number,
    c.content AS content,
    s.original_url AS original_url,
    s.file_path AS file_path,
    s.source_type AS source_type,
    (c.embedding <=> CAST(:query_embedding AS vector)) AS distance
FROM document_chunks c
JOIN sources s ON c.source_id = s.id
WHERE s.notebook_id = :notebook_id
  AND s.status = :completed
  AND c.embedding IS NOT NULL
"""

SQL_SELECTED = "  AND c.source_id = ANY(:source_ids)\n"
SQL_TAIL = "ORDER BY c.embedding <=> CAST(:query_embedding AS vector)\nLIMIT :top_k\n"


def retrieve(
    db: Session,
    *,
    notebook_id: uuid.UUID,
    query: str,
    top_k: int | None = None,
    mode: str = "ALL",
    selected_source_ids: list[uuid.UUID] | None = None,
    eligible_source_ids: list[uuid.UUID] | None = None,
) -> RetrievalResult:
    """Retrieve top-k chunks. Returns empty if no eligible sources (never fabricates)."""
    k = top_k or settings.retrieval_top_k

    t0 = time.perf_counter()
    query_embedding = get_embedding_service().embed_query(query)
    embedding_latency_ms = (time.perf_counter() - t0) * 1000.0

    # Determine source filter.
    source_filter: list[str] | None = None
    if mode == "SELECTED":
        ids = [str(i) for i in (selected_source_ids or [])]
        if not ids:
            return RetrievalResult(chunks=[], embedding_latency_ms=embedding_latency_ms, retrieval_latency_ms=0.0)
        source_filter = ids
    if eligible_source_ids is not None:
        allowed = {str(i) for i in eligible_source_ids}
        if source_filter is None:
            source_filter = sorted(allowed)
        else:
            source_filter = [i for i in source_filter if i in allowed]
        if not source_filter:
            return RetrievalResult(chunks=[], embedding_latency_ms=embedding_latency_ms, retrieval_latency_ms=0.0)

    sql = SQL_BASE
    params: dict = {
        "notebook_id": str(notebook_id),
        "completed": SourceStatus.COMPLETED.value,
        "query_embedding": _vector_literal(query_embedding),
        "top_k": k,
    }
    if source_filter is not None:
        sql += SQL_SELECTED
        params["source_ids"] = source_filter
    sql += SQL_TAIL

    t1 = time.perf_counter()
    rows = db.execute(text(sql), params).mappings().all()
    retrieval_latency_ms = (time.perf_counter() - t1) * 1000.0

    chunks = [
        RetrievedChunk(
            chunk_id=uuid.UUID(str(r["chunk_id"])),
            source_id=uuid.UUID(str(r["source_id"])),
            filename=r["filename"],
            page_number=r["page_number"],
            content=r["content"],
            distance=float(r["distance"]) if r["distance"] is not None else 1.0,
            original_url=r["original_url"],
            file_path=r["file_path"],
            source_type=r["source_type"],
        )
        for r in rows
    ]
    return RetrievalResult(
        chunks=chunks,
        embedding_latency_ms=embedding_latency_ms,
        retrieval_latency_ms=retrieval_latency_ms,
    )


def _vector_literal(values: list[float]) -> str:
    return "[" + ",".join(f"{x:.8f}" for x in values) + "]"


def completed_source_ids(db: Session, notebook_id: uuid.UUID) -> list[uuid.UUID]:
    from sqlalchemy import select

    from app.models.source import Source

    stmt = select(Source.id).where(
        Source.notebook_id == notebook_id, Source.status == SourceStatus.COMPLETED.value
    )
    return list(db.execute(stmt).scalars().all())
