"""Notes routes — separate from sources; not auto-indexed."""
from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError
from app.db.session import get_db
from app.models.note import Note
from app.models.notebook import Notebook
from app.schemas.note import NoteCreate, NoteOut, NoteUpdate

router = APIRouter(tags=["notes"])


@router.post("/api/notebooks/{notebook_id}/notes", response_model=NoteOut, status_code=201)
def create_note(notebook_id: uuid.UUID, payload: NoteCreate, db: Session = Depends(get_db)) -> NoteOut:
    if db.get(Notebook, notebook_id) is None:
        raise NotFoundError("Notebook not found", code="notebook_not_found")
    note = Note(notebook_id=notebook_id, title=payload.title.strip() or "Untitled note", content=payload.content)
    db.add(note)
    db.commit()
    db.refresh(note)
    return NoteOut.model_validate(note)


@router.get("/api/notebooks/{notebook_id}/notes", response_model=list[NoteOut])
def list_notes(notebook_id: uuid.UUID, q: str | None = None, db: Session = Depends(get_db)) -> list[NoteOut]:
    if db.get(Notebook, notebook_id) is None:
        raise NotFoundError("Notebook not found", code="notebook_not_found")
    stmt = select(Note).where(Note.notebook_id == notebook_id)
    if q:
        like = f"%{q}%"
        stmt = stmt.where(or_(Note.title.ilike(like), Note.content.ilike(like)))
    stmt = stmt.order_by(Note.updated_at.desc())
    return [NoteOut.model_validate(n) for n in db.execute(stmt).scalars().all()]


@router.patch("/api/notes/{note_id}", response_model=NoteOut)
def update_note(note_id: uuid.UUID, payload: NoteUpdate, db: Session = Depends(get_db)) -> NoteOut:
    note = _get(db, note_id)
    if payload.title is not None:
        note.title = payload.title.strip() or note.title
    if payload.content is not None:
        note.content = payload.content
    db.commit()
    db.refresh(note)
    return NoteOut.model_validate(note)


@router.delete("/api/notes/{note_id}", status_code=204)
def delete_note(note_id: uuid.UUID, db: Session = Depends(get_db)) -> None:
    note = _get(db, note_id)
    db.delete(note)
    db.commit()


def _get(db: Session, note_id: uuid.UUID) -> Note:
    note = db.get(Note, note_id)
    if note is None:
        raise NotFoundError("Note not found", code="note_not_found")
    return note
