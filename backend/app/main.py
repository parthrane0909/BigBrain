"""FastAPI application factory."""
from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import chat, folders, health, notebooks, notes, research, sources
from app.core.config import settings
from app.core.exceptions import register_exception_handlers
from app.core.logging import configure_logging, get_logger

logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    configure_logging(settings.log_level)
    settings.upload_path  # ensure dir
    logger.info("%s starting; upload_dir=%s", settings.app_name, settings.upload_path)
    # Controlled warmup: load embedding model once per process + verify 384-dim; no paid Groq call.
    try:
        from app.services.embeddings.embedding_service import get_embedding_service
        get_embedding_service().warmup()
        logger.info("embedding model warmed up; ready=%s", get_embedding_service().ready)
    except Exception as exc:  # noqa: BLE001
        logger.warning("embedding warmup failed (will lazy-load on first request): %s", exc)
    if not settings.groq_configured:
        logger.warning("GROQ_API_KEY not set — AI answer generation disabled (clear error to clients).")
    yield


def create_app() -> FastAPI:
    app = FastAPI(title=settings.app_name, version="1.0.0", lifespan=lifespan)

    origins = [o.strip() for o in settings.frontend_origin.split(",") if o.strip()]
    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    register_exception_handlers(app)

    app.include_router(health.router)
    app.include_router(notebooks.router)
    app.include_router(folders.router)
    app.include_router(sources.router)
    app.include_router(chat.router)
    app.include_router(notes.router)
    app.include_router(research.router)

    return app


app = create_app()
