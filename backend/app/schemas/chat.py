"""Chat / conversation schemas."""
from __future__ import annotations

import enum
import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models.conversation import MessageRole


class RetrievalMode(str, enum.Enum):
    ALL = "ALL"
    SELECTED = "SELECTED"


class ChatRequest(BaseModel):
    question: str = Field(min_length=1, max_length=10000)
    conversation_id: uuid.UUID | None = None
    mode: RetrievalMode = RetrievalMode.ALL
    selected_source_ids: list[uuid.UUID] = Field(default_factory=list)
    top_k: int | None = None


class CitationOut(BaseModel):
    source_id: uuid.UUID
    source_filename: str
    chunk_id: uuid.UUID
    page_number: int | None = None
    cited_text: str
    original_source_location: str | None = None
    relevance: float | None = None


class MessageOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    conversation_id: uuid.UUID
    role: MessageRole
    content: str
    created_at: datetime
    citations: list[CitationOut] = Field(default_factory=list)


class ConversationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    notebook_id: uuid.UUID
    title: str
    created_at: datetime
    updated_at: datetime
