"""Build structured grounding context from retrieved chunks."""
from __future__ import annotations

from app.services.retrieval.retrieval_service import RetrievedChunk

MAX_CHUNK_CHARS = 1200


def build_context(chunks: list[RetrievedChunk]) -> str:
    """Numbered sources [S1..]; retain metadata; cap chunk length."""
    if not chunks:
        return "(no sources retrieved)"
    blocks = []
    for i, c in enumerate(chunks, start=1):
        page = f"page {c.page_number}" if c.page_number is not None else "page unknown"
        text = c.content.strip()
        if len(text) > MAX_CHUNK_CHARS:
            text = text[:MAX_CHUNK_CHARS].rstrip() + "…"
        blocks.append(
            f"[S{i}] source={c.filename} source_id={c.source_id} chunk_id={c.chunk_id} {page}\n{text}"
        )
    return "\n\n".join(blocks)


def source_labels(chunks: list[RetrievedChunk]) -> list[str]:
    return [f"[S{i}] {c.filename}" for i, c in enumerate(chunks, start=1)]
