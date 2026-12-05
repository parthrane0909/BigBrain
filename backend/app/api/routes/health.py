"""Health endpoint."""
from __future__ import annotations

from fastapi import APIRouter
from sqlalchemy import text

from app.core.config import settings
from app.db.session import engine
from app.services.embeddings.embedding_service import EMBEDDING_DIM

router = APIRouter()


@router.get("/api/health")
def health() -> dict:
    db_ok = False
    pgvector_ok = False
    db_error: str | None = None
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
            db_ok = True
            row = conn.execute(text("SELECT extname FROM pg_extension WHERE extname='vector'")).first()
            pgvector_ok = row is not None
    except Exception as exc:  # noqa: BLE001
        db_error = exc.__class__.__name__

    return {
        "status": "ok" if db_ok else "degraded",
        "app": settings.app_name,
        "database": {"connected": db_ok, "pgvector": pgvector_ok, "error": db_error},
        "embedding_model": settings.embedding_model,
        "embedding_dim": EMBEDDING_DIM,
        "llm": {"provider": "groq", "model": settings.groq_model, "configured": settings.groq_configured},
        "web_search": {"provider": settings.web_search_provider, "configured": bool(settings.web_search_provider and settings.web_search_api_key)},
    }
