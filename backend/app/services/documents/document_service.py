"""Document service: create sources, manage files, deletion cleanup."""
from __future__ import annotations

import uuid
from pathlib import Path

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError
from app.core.logging import get_logger
from app.models.document_chunk import DocumentChunk
from app.models.source import Source, SourceStatus, SourceType
from app.services.ingestion import storage
from app.services.ingestion.chunker import PageText, normalize_text
from app.services.ingestion.pipeline import run_ingestion
from app.services.ingestion.validation import validate_pdf_upload

logger = get_logger(__name__)


def _require_notebook(db: Session, notebook_id: uuid.UUID):
    from app.models.notebook import Notebook

    nb = db.get(Notebook, notebook_id)
    if nb is None:
        raise NotFoundError(f"Notebook {notebook_id} not found", code="notebook_not_found")
    return nb


def add_pdf_source(db: Session, notebook_id: uuid.UUID, *, filename: str | None, content_type: str | None, data: bytes) -> Source:
    _require_notebook(db, notebook_id)
    display_name = validate_pdf_upload(filename=filename, content_type=content_type, data=data)

    source_id = uuid.uuid4()
    ext = ".pdf"
    dest_dir = storage.notebook_dir(str(notebook_id))
    dest_name = storage.safe_storage_name(display_name, extension=ext)
    dest = (dest_dir / dest_name).resolve()
    storage._ensure_within(storage.settings.upload_path, dest)  # noqa: SLF001
    dest.write_bytes(data)

    source = Source(
        id=source_id,
        notebook_id=notebook_id,
        filename=display_name,
        source_type=SourceType.PDF.value,
        file_path=str(dest),
        file_size=len(data),
        status=SourceStatus.UPLOADED.value,
    )
    db.add(source)
    db.commit()
    db.refresh(source)

    run_ingestion(db, source.id)
    db.refresh(source)
    return source


def add_text_source(db: Session, notebook_id: uuid.UUID, *, title: str, content: str, source_type: SourceType) -> Source:
    _require_notebook(db, notebook_id)
    text = normalize_text(content)
    if not text:
        from app.core.exceptions import ValidationError
        raise ValidationError("Content is empty.", code="empty_content")

    source = Source(
        notebook_id=notebook_id,
        filename=(title or "Pasted text").strip()[:512],
        source_type=source_type.value,
        file_size=len(text.encode("utf-8")),
        status=SourceStatus.PROCESSING.value,
    )
    db.add(source)
    db.commit()
    db.refresh(source)

    run_ingestion(db, source.id, raw_pages=[PageText(text=text, page_number=None)])
    db.refresh(source)
    return source


def list_sources(db: Session, notebook_id: uuid.UUID) -> list[tuple[Source, int]]:
    _require_notebook(db, notebook_id)
    stmt = (
        select(Source, func.count(DocumentChunk.id))
        .outerjoin(DocumentChunk, DocumentChunk.source_id == Source.id)
        .where(Source.notebook_id == notebook_id)
        .group_by(Source.id)
        .order_by(Source.created_at.desc())
    )
    return list(db.execute(stmt).all())


def get_source(db: Session, source_id: uuid.UUID) -> tuple[Source, int]:
    source = db.get(Source, source_id)
    if source is None:
        raise NotFoundError(f"Source {source_id} not found", code="source_not_found")
    count = db.execute(
        select(func.count(DocumentChunk.id)).where(DocumentChunk.source_id == source_id)
    ).scalar_one()
    return source, int(count)


def get_source_for_notebook(db: Session, source_id: uuid.UUID, notebook_id: uuid.UUID) -> Source:
    source = db.get(Source, source_id)
    if source is None or source.notebook_id != notebook_id:
        raise NotFoundError(f"Source {source_id} not found in notebook", code="source_not_found")
    return source


def source_file_path(db: Session, source_id: uuid.UUID) -> tuple[Source, Path]:
    source, _ = get_source(db, source_id)
    if not source.file_path:
        raise NotFoundError("Source has no stored file.", code="no_file")
    path = storage.resolve_within_storage(source.file_path)
    if not path.exists():
        raise NotFoundError("Stored file is missing.", code="file_missing")
    return source, path


def delete_source(db: Session, source_id: uuid.UUID) -> None:
    source, _ = get_source(db, source_id)
    file_path = source.file_path
    # DB CASCADE removes chunks + citations; delete row first.
    db.delete(source)
    db.commit()
    # Remove stored file safely.
    if file_path:
        try:
            p = storage.resolve_within_storage(file_path)
            if p.exists():
                p.unlink()
        except (ValueError, OSError) as exc:
            logger.warning("Could not remove stored file %s: %s", file_path, exc)


def list_chunks(db: Session, source_id: uuid.UUID) -> list[DocumentChunk]:
    get_source(db, source_id)
    stmt = select(DocumentChunk).where(DocumentChunk.source_id == source_id).order_by(DocumentChunk.chunk_index)
    return list(db.execute(stmt).scalars().all())
