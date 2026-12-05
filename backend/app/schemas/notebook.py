"""Notebook schemas."""
from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class NotebookCreate(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    description: str | None = Field(default=None, max_length=5000)


class NotebookUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=255)
    description: str | None = Field(default=None, max_length=5000)
    is_favorite: bool | None = None
    folder_id: uuid.UUID | None = None


class NotebookOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    description: str | None = None
    created_at: datetime
    updated_at: datetime
    last_accessed_at: datetime | None = None
    source_count: int = 0
    note_count: int = 0
    is_favorite: bool = False
    folder_id: uuid.UUID | None = None
    folder_name: str | None = None
