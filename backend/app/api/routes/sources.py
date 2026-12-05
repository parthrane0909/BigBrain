"""Source routes."""
from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, File, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.core.exceptions import ValidationError
from app.db.session import get_db
from app.models.source import SourceType
from app.schemas.source import ChunkOut, SourceOut, SourceTextCreate, SourceUrlCreate
from app.services.documents import document_service
from app.services.ingestion.chunker import PageText
from app.services.ingestion.pipeline import run_ingestion
from app.services.research.url_ingestion import fetch_url_text

router = APIRouter(tags=["sources"])


def _out(source, chunk_count: int) -> SourceOut:
    return SourceOut(
        id=source.id, notebook_id=source.notebook_id, filename=source.filename,
        source_type=SourceType(source.source_type), original_url=source.original_url,
        file_size=source.file_size, page_count=source.page_count,
        status=source.status, processing_error=source.processing_error,
        created_at=source.created_at, updated_at=source.updated_at, chunk_count=chunk_count,
    )


@router.post("/api/notebooks/{notebook_id}/sources/upload", response_model=list[SourceOut], status_code=201)
async def upload_pdfs(
    notebook_id: uuid.UUID,
    files: list[UploadFile] = File(...),
    db: Session = Depends(get_db),
) -> list[SourceOut]:
    if not files:
        raise ValidationError("No files provided.", code="no_files")
    results: list[SourceOut] = []
    for f in files:
        data = await f.read()
        source = document_service.add_pdf_source(
            db, notebook_id, filename=f.filename, content_type=f.content_type, data=data
        )
        _, count = document_service.get_source(db, source.id)
        results.append(_out(source, count))
    return results


@router.post("/api/notebooks/{notebook_id}/sources/text", response_model=SourceOut, status_code=201)
def add_text_source(notebook_id: uuid.UUID, payload: SourceTextCreate, db: Session = Depends(get_db)) -> SourceOut:
    st = payload.source_type if payload.source_type in (SourceType.TEXT, SourceType.NOTE) else SourceType.TEXT
    source = document_service.add_text_source(db, notebook_id, title=payload.title, content=payload.content, source_type=st)
    _, count = document_service.get_source(db, source.id)
    return _out(source, count)


@router.post("/api/notebooks/{notebook_id}/sources/url", response_model=SourceOut, status_code=201)
def add_url_source(notebook_id: uuid.UUID, payload: SourceUrlCreate, db: Session = Depends(get_db)) -> SourceOut:
    # verify notebook
    from app.core.exceptions import NotFoundError
    from app.models.notebook import Notebook
    if db.get(Notebook, notebook_id) is None:
        raise NotFoundError("Notebook not found", code="notebook_not_found")

    text_content, title = fetch_url_text(payload.url)
    source_title = (payload.title or title or payload.url).strip()[:512]
    from app.models.source import Source, SourceStatus
    source = Source(
        notebook_id=notebook_id, filename=source_title, source_type=SourceType.URL.value,
        original_url=payload.url, file_size=len(text_content.encode("utf-8")),
        status=SourceStatus.PROCESSING.value,
    )
    db.add(source)
    db.commit()
    db.refresh(source)
    run_ingestion(db, source.id, raw_pages=[PageText(text=text_content, page_number=None)])
    db.refresh(source)
    _, count = document_service.get_source(db, source.id)
    return _out(source, count)


@router.get("/api/notebooks/{notebook_id}/sources", response_model=list[SourceOut])
def list_sources(notebook_id: uuid.UUID, db: Session = Depends(get_db)) -> list[SourceOut]:
    rows = document_service.list_sources(db, notebook_id)
    return [_out(s, int(c)) for s, c in rows]


@router.get("/api/sources/{source_id}", response_model=SourceOut)
def get_source(source_id: uuid.UUID, db: Session = Depends(get_db)) -> SourceOut:
    source, count = document_service.get_source(db, source_id)
    return _out(source, count)


@router.get("/api/sources/{source_id}/chunks", response_model=list[ChunkOut])
def get_chunks(source_id: uuid.UUID, db: Session = Depends(get_db)) -> list[ChunkOut]:
    return [ChunkOut.model_validate(c) for c in document_service.list_chunks(db, source_id)]


@router.get("/api/notebooks/{notebook_id}/sources/{source_id}/file")
def get_source_file_scoped(notebook_id: uuid.UUID, source_id: uuid.UUID, db: Session = Depends(get_db)) -> FileResponse:
    """Secure original-PDF serving; source must belong to notebook; no arbitrary paths; range-capable."""
    source = document_service.get_source_for_notebook(db, source_id, notebook_id)
    if not source.file_path:
        from app.core.exceptions import NotFoundError
        raise NotFoundError("Source has no stored file.", code="no_file")
    from app.services.ingestion import storage
    path = storage.resolve_within_storage(source.file_path)
    if not path.exists():
        from app.core.exceptions import NotFoundError
        raise NotFoundError("Stored file is missing or was deleted.", code="file_missing")
    media = "application/pdf" if source.source_type == SourceType.PDF.value else "application/octet-stream"
    return FileResponse(path, media_type=media, filename=source.filename)


@router.get("/api/sources/{source_id}/file")
def get_source_file(source_id: uuid.UUID, db: Session = Depends(get_db)) -> FileResponse:
    source, path = document_service.source_file_path(db, source_id)
    media = "application/pdf" if source.source_type == SourceType.PDF.value else "application/octet-stream"
    return FileResponse(path, media_type=media, filename=source.filename)


@router.delete("/api/sources/{source_id}", status_code=204)
def delete_source(source_id: uuid.UUID, db: Session = Depends(get_db)) -> None:
    document_service.delete_source(db, source_id)
