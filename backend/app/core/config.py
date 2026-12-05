"""Application configuration via environment variables (pydantic-settings)."""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore", case_sensitive=False
    )

    # App
    app_name: str = "BigBrain"
    environment: str = "development"
    log_level: str = "INFO"

    # Database
    database_url: str = "postgresql+psycopg://vb:vb@localhost:5433/vectorbrain"

    # CORS
    frontend_origin: str = "http://localhost:5173"

    # Server
    backend_host: str = "0.0.0.0"
    backend_port: int = 8000

    # File storage
    upload_dir: str = "storage/uploads"
    max_upload_size: int = 50 * 1024 * 1024  # bytes

    # Embeddings
    embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"
    embedding_dim: int = 384

    # Retrieval
    retrieval_top_k: int = 5
    chunk_size_tokens: int = 800
    chunk_overlap_tokens: int = 120

    # LLM (Groq)
    groq_api_key: str | None = None
    groq_model: str = "llama-3.1-8b-instant"
    groq_base_url: str = "https://api.groq.com"
    llm_temperature: float = 0.2
    llm_max_tokens: int = 1024
    llm_timeout: float = 30.0
    max_history_messages: int = 8

    # Web research
    web_search_provider: str | None = None
    web_search_api_key: str | None = None
    web_search_base_url: str | None = None

    @property
    def upload_path(self) -> Path:
        p = Path(self.upload_dir)
        p.mkdir(parents=True, exist_ok=True)
        return p.resolve()

    @property
    def groq_configured(self) -> bool:
        return bool(self.groq_api_key and self.groq_api_key.strip())


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
