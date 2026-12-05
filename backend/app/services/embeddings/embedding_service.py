"""Embedding service — isolated. sentence-transformers/all-MiniLM-L6-v2, 384-dim, cosine-ready."""
from __future__ import annotations

import threading
from typing import Any

from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)

EMBEDDING_DIM = settings.embedding_dim  # 384


class EmbeddingError(Exception):
    pass


class EmbeddingService:
    """Singleton wrapper around a sentence-transformers model.

    Same model + preprocessing for documents and queries. Vectors are L2-normalized
    so cosine similarity reduces to a dot product; pgvector still applies cosine `<=>`.
    """

    _instance: "EmbeddingService | None" = None
    _lock = threading.Lock()

    def __init__(self, model_name: str, dim: int):
        self.model_name = model_name
        self.dim = dim
        self._model: Any | None = None

    @classmethod
    def get(cls) -> "EmbeddingService":
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = cls(settings.embedding_model, settings.embedding_dim)
        return cls._instance

    def _load(self) -> Any:
        if self._model is None:
            try:
                from sentence_transformers import SentenceTransformer

                logger.info("Loading embedding model %s", self.model_name)
                self._model = SentenceTransformer(self.model_name)
            except Exception as exc:  # noqa: BLE001
                raise EmbeddingError(f"Failed to load embedding model '{self.model_name}': {exc}") from exc
        return self._model

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return self._encode(texts)

    def embed_query(self, text: str) -> list[float]:
        vecs = self._encode([text])
        return vecs[0]

    def _encode(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        model = self._load()
        try:
            embeddings = model.encode(
                texts,
                convert_to_numpy=True,
                normalize_embeddings=True,
                show_progress_bar=False,
            )
        except Exception as exc:  # noqa: BLE001
            raise EmbeddingError(f"Embedding generation failed: {exc}") from exc

        out: list[list[float]] = []
        for vec in embeddings:
            values = [float(x) for x in vec]
            self.verify_dim(values)
            out.append(values)
        return out

    def warmup(self) -> None:
        """Load model once + verify 384-dim locally at startup. No external calls."""
        self._load()
        vec = self._encode(["warmup"])[0]
        self.verify_dim(vec)

    @property
    def ready(self) -> bool:
        return self._model is not None

    def verify_dim(self, values: list[float]) -> None:
        if len(values) != self.dim:
            raise EmbeddingError(
                f"Embedding dimension mismatch: got {len(values)}, expected {self.dim}. "
                "Refusing to persist incompatible vector."
            )


def get_embedding_service() -> EmbeddingService:
    return EmbeddingService.get()
