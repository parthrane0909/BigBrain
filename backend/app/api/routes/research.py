"""Source discovery / web research routes (provider abstraction; explicit import)."""
from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.services.research.web_search_provider import WebSearchResult, get_web_search_provider

router = APIRouter(tags=["research"])


class WebSearchRequest(BaseModel):
    query: str = Field(min_length=1, max_length=1000)
    limit: int = Field(default=8, ge=1, le=20)


class WebSearchResultOut(BaseModel):
    title: str
    url: str
    description: str


@router.post("/api/notebooks/{notebook_id}/sources/search", response_model=list[WebSearchResultOut])
def web_search(notebook_id: uuid.UUID, payload: WebSearchRequest, db: Session = Depends(get_db)) -> list[WebSearchResultOut]:
    # Notebook existence enforced server-side.
    from app.core.exceptions import NotFoundError
    from app.models.notebook import Notebook
    if db.get(Notebook, notebook_id) is None:
        raise NotFoundError("Notebook not found", code="notebook_not_found")

    provider = get_web_search_provider()
    results: list[WebSearchResult] = provider.search(payload.query, limit=payload.limit)
    # Results are NOT auto-imported; caller explicitly imports selected results via sources/url.
    return [WebSearchResultOut(title=r.title, url=r.url, description=r.description) for r in results]
