"""Notebook routes + library (search/sort/pagination/favorites/folders) + stats."""
from __future__ import annotations

import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Query
from sqlalchemy import Select, func, or_, select
from sqlalchemy.orm import Session
from sqlalchemy.sql import ColumnElement

from app.core.exceptions import NotFoundError, ValidationError
from app.db.session import get_db
from app.models.folder import Folder
from app.models.note import Note
from app.models.notebook import Notebook
from app.models.source import Source
from app.schemas.notebook import NotebookCreate, NotebookOut, NotebookUpdate

router = APIRouter(prefix="/api/notebooks", tags=["notebooks"])

SORT_FIELDS = {"name", "created_at", "updated_at", "source_count"}


def _counts(db: Session, notebook_id: uuid.UUID) -> tuple[int, int]:
    src = db.execute(select(func.count(Source.id)).where(Source.notebook_id == notebook_id)).scalar_one()
    notes = db.execute(select(func.count(Note.id)).where(Note.notebook_id == notebook_id)).scalar_one()
    return int(src), int(notes)


def _to_out(db: Session, nb: Notebook) -> NotebookOut:
    src, notes = _counts(db, nb.id)
    return NotebookOut(
        id=nb.id, name=nb.name, description=nb.description,
        created_at=nb.created_at, updated_at=nb.updated_at, last_accessed_at=nb.last_accessed_at,
        source_count=src, note_count=notes, is_favorite=nb.is_favorite, folder_id=nb.folder_id,
        folder_name=(nb.folder.name if nb.folder else None),
    )


@router.post("", response_model=NotebookOut, status_code=201)
def create_notebook(payload: NotebookCreate, db: Session = Depends(get_db)) -> NotebookOut:
    nb = Notebook(name=payload.name.strip(), description=(payload.description or None))
    db.add(nb); db.commit(); db.refresh(nb)
    return _to_out(db, nb)


@router.get("", response_model=list[NotebookOut])
def list_notebooks(db: Session = Depends(get_db)) -> list[NotebookOut]:
    nbs = db.execute(select(Notebook).order_by(Notebook.updated_at.desc())).scalars().all()
    src_map = _counts_map(db, Source, Source.notebook_id)
    note_map = _counts_map(db, Note, Note.notebook_id)
    return [_to_out_fast(nb, src_map, note_map) for nb in nbs]


@router.get("/stats")
def library_stats(db: Session = Depends(get_db)) -> dict:
    total_notebooks = db.execute(select(func.count(Notebook.id))).scalar_one()
    total_documents = db.execute(select(func.count(Source.id))).scalar_one()
    total_favorites = db.execute(select(func.count(Notebook.id)).where(Notebook.is_favorite.is_(True))).scalar_one()
    total_folders = db.execute(select(func.count(Folder.id))).scalar_one()
    return {
        "total_notebooks": int(total_notebooks),
        "total_documents": int(total_documents),
        "total_favorites": int(total_favorites),
        "total_folders": int(total_folders),
    }


@router.get("/query")
def query_notebooks(
    db: Session = Depends(get_db),
    search: str | None = None,
    folder_id: uuid.UUID | None = None,
    unfiled: bool = False,
    favorites_only: bool = False,
    sort_by: str = "updated_at",
    sort_order: str = "desc",
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=100),
) -> dict:
    if sort_by not in SORT_FIELDS:
        raise ValidationError(f"sort_by must be one of {sorted(SORT_FIELDS)}", code="invalid_sort")
    if sort_order.lower() not in ("asc", "desc"):
        raise ValidationError("sort_order must be 'asc' or 'desc'", code="invalid_sort")

    src_count = (
        select(func.count(Source.id)).where(Source.notebook_id == Notebook.id).correlate(Notebook).scalar_subquery()
    )

    base: Select = select(Notebook, src_count.label("source_count"))
    if search:
        like = f"%{search.strip()}%"
        base = base.where(or_(Notebook.name.ilike(like), Notebook.description.ilike(like)))
    if favorites_only:
        base = base.where(Notebook.is_favorite.is_(True))
    if unfiled:
        base = base.where(Notebook.folder_id.is_(None))
    elif folder_id is not None:
        base = base.where(Notebook.folder_id == folder_id)

    # total (filtered)
    total = db.execute(select(func.count()).select_from(base.order_by(None).subquery())).scalar_one()

    order_col: ColumnElement
    if sort_by == "source_count":
        order_col = src_count
    elif sort_by == "name":
        order_col = func.lower(Notebook.name)
    else:
        order_col = getattr(Notebook, sort_by)

    direction = order_col.desc() if sort_order.lower() == "desc" else order_col.asc()
    # deterministic tiebreak
    ordered: Select = base.order_by(direction, Notebook.id.asc())  # type: ignore[arg-type]

    offset = (page - 1) * page_size
    rows = db.execute(ordered.limit(page_size).offset(offset)).all()

    ids = [nb.id for nb, _cnt in rows]
    note_map = _counts_map(db, Note, Note.notebook_id, ids)
    items = []
    for nb, cnt in rows:
        items.append(_to_out_fast(nb, {nb.id: int(cnt)}, note_map).model_dump(mode="json"))
    total_pages = max(1, (int(total) + page_size - 1) // page_size)
    return {"items": items, "total": int(total), "page": page, "page_size": page_size, "total_pages": total_pages}


@router.get("/{notebook_id}", response_model=NotebookOut)
def get_notebook(notebook_id: uuid.UUID, db: Session = Depends(get_db)) -> NotebookOut:
    nb = _get(db, notebook_id)
    nb.last_accessed_at = datetime.now(timezone.utc); db.commit(); db.refresh(nb)
    return _to_out(db, nb)


@router.patch("/{notebook_id}", response_model=NotebookOut)
def update_notebook(notebook_id: uuid.UUID, payload: NotebookUpdate, db: Session = Depends(get_db)) -> NotebookOut:
    nb = _get(db, notebook_id)
    if payload.name is not None: nb.name = payload.name.strip()
    if payload.description is not None: nb.description = payload.description or None
    if payload.is_favorite is not None: nb.is_favorite = payload.is_favorite
    if "folder_id" in payload.model_fields_set:
        if payload.folder_id is not None:
            if db.get(Folder, payload.folder_id) is None:
                raise NotFoundError("Folder not found", code="folder_not_found")
        nb.folder_id = payload.folder_id
    db.commit(); db.refresh(nb)
    return _to_out(db, nb)


@router.post("/{notebook_id}/favorite", response_model=NotebookOut)
def toggle_favorite(notebook_id: uuid.UUID, db: Session = Depends(get_db)) -> NotebookOut:
    nb = _get(db, notebook_id)
    nb.is_favorite = not nb.is_favorite
    db.commit(); db.refresh(nb)
    return _to_out(db, nb)


@router.delete("/{notebook_id}", status_code=204)
def delete_notebook(notebook_id: uuid.UUID, db: Session = Depends(get_db)) -> None:
    nb = _get(db, notebook_id)
    paths = [s.file_path for s in db.execute(select(Source).where(Source.notebook_id == notebook_id)).scalars().all() if s.file_path]
    db.delete(nb); db.commit()
    from app.services.ingestion import storage
    for p in paths:
        try:
            target = storage.resolve_within_storage(p)
            if target.exists(): target.unlink()
        except (ValueError, OSError):
            pass


def _counts_map(db: Session, model, fk, ids: list[uuid.UUID] | None = None) -> dict[uuid.UUID, int]:
    stmt = select(fk, func.count(model.id)).group_by(fk)
    if ids is not None:
        if not ids: return {}
        stmt = stmt.where(fk.in_(ids))
    return {row[0]: int(row[1]) for row in db.execute(stmt).all()}


def _to_out_fast(nb: Notebook, src_map: dict, note_map: dict) -> NotebookOut:
    return NotebookOut(
        id=nb.id, name=nb.name, description=nb.description,
        created_at=nb.created_at, updated_at=nb.updated_at, last_accessed_at=nb.last_accessed_at,
        source_count=src_map.get(nb.id, 0), note_count=note_map.get(nb.id, 0),
        is_favorite=nb.is_favorite, folder_id=nb.folder_id,
        folder_name=(nb.folder.name if nb.folder else None),
    )


def _get(db: Session, notebook_id: uuid.UUID) -> Notebook:
    nb = db.get(Notebook, notebook_id)
    if nb is None: raise NotFoundError(f"Notebook {notebook_id} not found", code="notebook_not_found")
    return nb
