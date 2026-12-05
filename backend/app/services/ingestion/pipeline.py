"""Ingestion pipeline: validate -> store -> PROCESSING -> Docling -> chunk -> embed -> persist -> COMPLETED.

On failure: FAILED + useful error, partial chunks removed, no false success. Bounded retries for transient.
"""
from __future__ import annotations

import uuid

from sqlalchemy import delete
from sqlalchemy.orm import Session

from app.core.logging import get_logger
from app.models.document_chunk import DocumentChunk
from app.models.source import Source, SourceStatus, SourceType
from app.services.embeddings.embedding_service import EmbeddingError, get_embedding_service
from app.services.ingestion.chunker import PageText, chunk_pages
from app.services.ingestion.docling_adapter import DoclingError, extract_with_docling

logger = get_logger(__name__)

MAX_RETRIES = 2


def run_ingestion(db: Session, source_id: uuid.UUID, *, raw_pages: list[PageText] | None = None) -> Source:
    """Run ingestion for a source already persisted. `raw_pages` provided for TEXT/NOTE/URL (no Docling)."""
    source = db.get(Source, source_id)
    if source is None:
        raise ValueError(f"Source {source_id} not found")

    source.status = SourceStatus.PROCESSING.value
    source.processing_error = None
    db.commit()

    last_err: Exception | None = None
    for attempt in range(MAX_RETRIES + 1):
        try:
            _ingest_once(db, source, raw_pages=raw_pages)
            source.status = SourceStatus.COMPLETED.value
            source.processing_error = None
            db.commit()
            logger.info("Source %s COMPLETED (%d pages)", source.id, source.page_count or 0)
            return source
        except (DoclingError, EmbeddingError, ValueError) as exc:
            # Non-transient-ish; don't retry these classes endlessly.
            last_err = exc
            break
        except Exception as exc:  # noqa: BLE001  transient -> bounded retry
            last_err = exc
            logger.warning("Ingestion attempt %d failed for %s: %s", attempt + 1, source.id, exc)
            if attempt < MAX_RETRIES:
                continue
            break

    # Failure path: rollback partial chunks, mark FAILED.
    db.rollback()
    _cleanup_chunks(db, source.id)
    source = db.get(Source, source_id)
    if source is not None:
        source.status = SourceStatus.FAILED.value
        source.processing_error = _short_error(last_err)
        db.commit()
    logger.error("Source %s FAILED: %s", source_id, last_err)
    return source  # type: ignore[return-value]


def _ingest_once(db: Session, source: Source, *, raw_pages: list[PageText] | None) -> None:
    if raw_pages is not None:
        pages = [p for p in raw_pages if (p.text or "").strip()]
        if not pages:
            raise ValueError("No content to index.")
        page_count = None
    else:
        if source.source_type == SourceType.PDF.value:
            if not source.file_path:
                raise ValueError("PDF source has no stored file.")
            extracted = extract_with_docling(source.file_path)
            pages = extracted.pages
            page_count = extracted.page_count
        else:
            raise ValueError(f"Unsupported source type for ingestion: {source.source_type}")

    chunks = chunk_pages(pages)
    if not chunks:
        raise ValueError("No chunks produced from extracted content.")

    embedder = get_embedding_service()
    texts = [c.content for c in chunks]
    vectors = embedder.embed_documents(texts)  # raises EmbeddingError; dims verified

    if len(vectors) != len(chunks):
        raise EmbeddingError("Embedding count mismatch with chunk count.")

    # Replace any existing chunks (idempotent re-ingestion), transactional.
    db.execute(delete(DocumentChunk).where(DocumentChunk.source_id == source.id))

    rows = [
        DocumentChunk(
            source_id=source.id,
            chunk_index=c.chunk_index,
            page_number=c.page_number,
            content=c.content,
            embedding=vectors[i],
        )
        for i, c in enumerate(chunks)
    ]
    db.add_all(rows)
    if source.source_type == SourceType.PDF.value:
        source.page_count = page_count
    db.flush()


def _cleanup_chunks(db: Session, source_id: uuid.UUID) -> None:
    db.execute(delete(DocumentChunk).where(DocumentChunk.source_id == source_id))
    db.commit()


def _short_error(exc: Exception | None) -> str:
    if exc is None:
        return "Unknown ingestion error."
    msg = str(exc).strip() or exc.__class__.__name__
    return msg[:1000]
