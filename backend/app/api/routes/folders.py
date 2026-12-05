"""Folder routes. Deleting a folder moves notebooks to Unfiled; never deletes notebooks."""
from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends
from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError, ValidationError
from app.db.session import get_db
from app.models.folder import Folder
from app.models.notebook import Notebook
from app.schemas.folder import FolderCreate, FolderOut, FolderUpdate

router = APIRouter(prefix="/api/folders", tags=["folders"])


def _out(db: Session, f: Folder) -> FolderOut:
    cnt = db.execute(select(func.count(Notebook.id)).where(Notebook.folder_id == f.id)).scalar_one()
    return FolderOut(id=f.id, name=f.name, created_at=f.created_at, updated_at=f.updated_at, notebook_count=int(cnt))


@router.post("", response_model=FolderOut, status_code=201)
def create_folder(payload: FolderCreate, db: Session = Depends(get_db)) -> FolderOut:
    _reject_unfiled(payload.name)
    _reject_duplicate(db, payload.name.strip())
    f = Folder(name=payload.name.strip()); db.add(f); db.commit(); db.refresh(f)
    return _out(db, f)


@router.get("", response_model=list[FolderOut])
def list_folders(db: Session = Depends(get_db)) -> list[FolderOut]:
    folders = db.execute(select(Folder).order_by(Folder.name)).scalars().all()
    return [_out(db, f) for f in folders]


@router.get("/{folder_id}", response_model=FolderOut)
def get_folder(folder_id: uuid.UUID, db: Session = Depends(get_db)) -> FolderOut:
    return _out(db, _get(db, folder_id))


@router.patch("/{folder_id}", response_model=FolderOut)
def rename_folder(folder_id: uuid.UUID, payload: FolderUpdate, db: Session = Depends(get_db)) -> FolderOut:
    _reject_unfiled(payload.name)
    _reject_duplicate(db, payload.name.strip(), exclude_id=folder_id)
    f = _get(db, folder_id); f.name = payload.name.strip(); db.commit(); db.refresh(f)
    return _out(db, f)


@router.delete("/{folder_id}", status_code=204)
def delete_folder(folder_id: uuid.UUID, db: Session = Depends(get_db)) -> None:
    f = _get(db, folder_id)
    # move notebooks to Unfiled; do NOT delete notebooks
    db.execute(update(Notebook).where(Notebook.folder_id == f.id).values(folder_id=None))
    db.delete(f); db.commit()


def _reject_duplicate(db: Session, name: str, exclude_id: uuid.UUID | None = None) -> None:
    from sqlalchemy import func as _func
    stmt = select(Folder.id).where(_func.lower(Folder.name) == name.lower())
    if exclude_id is not None:
        stmt = stmt.where(Folder.id != exclude_id)
    if db.execute(stmt).first() is not None:
        raise ValidationError(f"A folder named '{name}' already exists.", code="duplicate_folder")


def _reject_unfiled(name: str) -> None:
    if name.strip().lower() == "unfiled":
        raise ValidationError("'Unfiled' is not a folder; notebooks without a folder simply have no folder.", code="invalid_folder_name")


def _get(db: Session, folder_id: uuid.UUID) -> Folder:
    f = db.get(Folder, folder_id)
    if f is None: raise NotFoundError("Folder not found", code="folder_not_found")
    return f
