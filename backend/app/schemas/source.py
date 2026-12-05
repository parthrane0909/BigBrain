"""Source schemas."""
from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models.source import SourceStatus, SourceType


class SourceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    notebook_id: uuid.UUID
    filename: str
    source_type: SourceType
    original_url: str | None = None
    file_size: int | None = None
    page_count: int | None = None
    status: SourceStatus
    processing_error: str | None = None
    created_at: datetime
    updated_at: datetime
    chunk_count: int = 0


class SourceTextCreate(BaseModel):
    title: str = Field(default="Pasted text", min_length=1, max_length=512)
    content: str = Field(min_length=1)
    source_type: SourceType = SourceType.TEXT


class SourceUrlCreate(BaseModel):
    url: str = Field(min_length=1, max_length=2048)
    title: str | None = Field(default=None, max_length=512)


class ChunkOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    source_id: uuid.UUID
    chunk_index: int
    page_number: int | None = None
    content: str
