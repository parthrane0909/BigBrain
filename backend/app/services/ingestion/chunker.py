"""Text chunking: ~800 tokens / ~120 overlap, preserve page references.

Token counting uses the embedding model's tokenizer when available, with a
safe whitespace fallback. Chunks never invent page numbers; page is carried
from the source page when known, else None.
"""
from __future__ import annotations

from dataclasses import dataclass

from app.core.config import settings

DEFAULT_CHUNK_SIZE = settings.chunk_size_tokens
DEFAULT_CHUNK_OVERLAP = settings.chunk_overlap_tokens


@dataclass
class Chunk:
    content: str
    page_number: int | None
    chunk_index: int


@dataclass
class PageText:
    text: str
    page_number: int | None


def _token_counter():
    """Return a callable str->int counting tokens; fallback to whitespace words."""
    try:
        from app.services.embeddings.embedding_service import get_embedding_service

        model = get_embedding_service()._load()  # noqa: SLF001
        tok = getattr(model, "tokenizer", None)
        if tok is not None:
            def count(text: str) -> int:
                return len(tok.encode(text, add_special_tokens=False))
            return count
    except Exception:  # noqa: BLE001
        pass

    def count(text: str) -> int:
        return max(1, len(text.split()))
    return count


def normalize_text(text: str) -> str:
    """Normalize extracted content WITHOUT modifying the original file."""
    # Collapse excessive blank lines / trailing spaces; keep paragraph breaks.
    lines = [ln.rstrip() for ln in text.replace("\r\n", "\n").replace("\r", "\n").split("\n")]
    out: list[str] = []
    blank = 0
    for ln in lines:
        if ln.strip() == "":
            blank += 1
            if blank <= 1:
                out.append("")
        else:
            blank = 0
            out.append(ln.strip())
    return "\n".join(out).strip()


def _split_oversized(text: str, max_tokens: int, count) -> list[str]:
    """Split a too-long segment into pieces <= max_tokens (word-aware)."""
    words = text.split(" ")
    pieces: list[str] = []
    cur: list[str] = []
    cur_tokens = 0
    for w in words:
        wt = count(w + " ")
        if cur and cur_tokens + wt > max_tokens:
            pieces.append(" ".join(cur))
            cur = [w]
            cur_tokens = wt
        else:
            cur.append(w)
            cur_tokens += wt
    if cur:
        pieces.append(" ".join(cur))
    return pieces


def chunk_pages(
    pages: list[PageText],
    chunk_size: int = DEFAULT_CHUNK_SIZE,
    chunk_overlap: int = DEFAULT_CHUNK_OVERLAP,
) -> list[Chunk]:
    """Chunk per-page text, carrying page number; pack across a page's paragraphs.

    A simple robust strategy: within each page, split into sentence-ish segments,
    greedily pack into `chunk_size`-token chunks with `chunk_overlap` token tail
    carried into the next chunk. Page association preserved. Empty pages skipped.
    """
    if chunk_overlap >= chunk_size:
        chunk_overlap = max(0, chunk_size // 4)

    count = _token_counter()
    chunks: list[Chunk] = []
    idx = 0

    for page in pages:
        text = normalize_text(page.text or "")
        if not text:
            continue

        # segments: paragraphs, then sentences for long paragraphs
        segments: list[str] = []
        for para in text.split("\n"):
            para = para.strip()
            if not para:
                continue
            if count(para) > chunk_size:
                # split long paragraph into oversized-safe pieces
                segments.extend(_split_oversized(para, chunk_size, count))
            else:
                segments.append(para)

        cur: list[str] = []
        cur_tokens = 0
        overlap_tail: list[str] = []

        def flush():
            nonlocal cur, cur_tokens, overlap_tail, idx
            if not cur:
                return
            body = " ".join(cur).strip()
            if body:
                chunks.append(Chunk(content=body, page_number=page.page_number, chunk_index=idx))
                idx += 1
            # build overlap tail from end of current chunk
            if chunk_overlap > 0:
                tail_words = body.split(" ")
                tail: list[str] = []
                t = 0
                for w in reversed(tail_words):
                    t += count(w + " ")
                    tail.insert(0, w)
                    if t >= chunk_overlap:
                        break
                overlap_tail = tail
            else:
                overlap_tail = []
            cur = list(overlap_tail)
            cur_tokens = count(" ".join(cur)) if cur else 0

        for seg in segments:
            seg_tokens = count(seg)
            if cur_tokens + seg_tokens > chunk_size and cur:
                flush()
            cur.append(seg)
            cur_tokens += seg_tokens

        # flush remaining, avoid emitting a chunk that's only the overlap tail
        if cur:
            body = " ".join(cur).strip()
            tail_body = " ".join(overlap_tail).strip()
            if body and body != tail_body:
                chunks.append(Chunk(content=body, page_number=page.page_number, chunk_index=idx))
                idx += 1

    return chunks
