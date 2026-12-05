"""Docling adapter: extract text + page metadata from documents (PDF mandatory)."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from app.core.logging import get_logger
from app.services.ingestion.chunker import PageText, normalize_text

logger = get_logger(__name__)


class DoclingError(Exception):
    pass


@dataclass
class ExtractedDocument:
    pages: list[PageText]
    page_count: int | None
    full_text: str


def extract_with_docling(file_path: str | Path) -> ExtractedDocument:
    """Run Docling and return per-page text. Never modifies the original file."""
    path = Path(file_path)
    if not path.exists():
        raise DoclingError(f"File not found: {path}")

    try:
        from docling.document_converter import DocumentConverter

        converter = DocumentConverter()
        result = converter.convert(str(path))
        doc = result.document
    except Exception as exc:  # noqa: BLE001
        raise DoclingError(f"Docling failed to process '{path.name}': {exc}") from exc

    pages = _extract_pages(doc)
    if not pages:
        # Fall back to whole-document markdown without page info.
        try:
            md = doc.export_to_markdown()
        except Exception:  # noqa: BLE001
            md = ""
        md = normalize_text(md)
        if md:
            pages = [PageText(text=md, page_number=None)]
        else:
            raise DoclingError(
                f"No extractable text found in '{path.name}'. "
                "Scanned/image-only PDFs require OCR which is not enabled in this build."
            )

    page_count = _page_count(doc, pages)
    full_text = "\n\n".join(p.text for p in pages)
    return ExtractedDocument(pages=pages, page_count=page_count, full_text=full_text)


def _extract_pages(doc) -> list[PageText]:
    """Best-effort per-page extraction from a Docling document."""
    pages: list[PageText] = []

    # Docling exposes page-wise text via provenance on items. We aggregate text per page.
    per_page: dict[int, list[str]] = {}
    try:
        for item, _level in doc.iterate_items():
            text = getattr(item, "text", None) or ""
            prov = getattr(item, "prov", None) or []
            page_no = None
            if prov:
                page_no = getattr(prov[0], "page_no", None)
            if text.strip():
                per_page.setdefault(page_no if page_no is not None else -1, []).append(text.strip())
    except Exception:  # noqa: BLE001
        per_page = {}

    if per_page:
        known = sorted(p for p in per_page if p != -1)
        for p in known:
            pages.append(PageText(text=normalize_text("\n".join(per_page[p])), page_number=p))
        if -1 in per_page:
            pages.append(PageText(text=normalize_text("\n".join(per_page[-1])), page_number=None))
        return pages

    # Try doc.pages mapping
    try:
        for page_no, page in sorted(doc.pages.items()):
            # Docling doesn't reliably expose raw page text here; skip empty.
            _ = page
    except Exception:  # noqa: BLE001
        pass

    return pages


def _page_count(doc, pages: list[PageText]) -> int | None:
    try:
        if getattr(doc, "pages", None):
            return len(doc.pages)
    except Exception:  # noqa: BLE001
        pass
    nums = [p.page_number for p in pages if p.page_number is not None]
    return max(nums) if nums else (len(pages) or None)
