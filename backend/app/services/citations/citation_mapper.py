"""Citation mapping: only from retrieved chunks actually used; no fabrication."""
from __future__ import annotations

from app.schemas.chat import CitationOut
from app.services.retrieval.retrieval_service import RetrievedChunk


def original_source_location(c: RetrievedChunk, app_base: str = "") -> str:
    if c.source_type == "URL" and c.original_url:
        return c.original_url
    # local served file + page anchor
    base = f"{app_base}/api/sources/{c.source_id}/file"
    if c.page_number is not None:
        return f"{base}#page={c.page_number}"
    return base


def map_citations(chunks: list[RetrievedChunk]) -> list[CitationOut]:
    citations: list[CitationOut] = []
    for c in chunks:
        citations.append(
            CitationOut(
                source_id=c.source_id,
                source_filename=c.filename,
                chunk_id=c.chunk_id,
                page_number=c.page_number,  # null if unknown; never invented
                cited_text=c.content.strip()[:1000],
                original_source_location=original_source_location(c),
                relevance=round(1.0 - c.distance, 4) if c.distance is not None else None,
            )
        )
    return citations
