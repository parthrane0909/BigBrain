"""LLM service — isolated. Groq provider. Clear error when not configured; no fake answers."""
from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass

from app.core.config import settings
from app.core.exceptions import LLMNotConfigured
from app.core.logging import get_logger

_GROQ_API_SUFFIX = "/openai/v1"


def normalize_base_url(url: str | None) -> str:
    """Normalize Groq base URL so the SDK appends /openai/v1/chat/completions exactly once.

    groq SDK appends `/openai/v1/chat/completions`. Passing a base that already ends in
    `/openai/v1` would duplicate it. Strip trailing slashes + any trailing `/openai/v1`.
    Never append the API path ourselves.
    """
    if not url or not url.strip():
        return "https://api.groq.com"
    u = url.strip().rstrip("/")
    while u.endswith(_GROQ_API_SUFFIX):
        u = u[: -len(_GROQ_API_SUFFIX)].rstrip("/")
    # collapse accidental duplicated suffix
    while (_GROQ_API_SUFFIX + _GROQ_API_SUFFIX) in u:
        u = u.replace(_GROQ_API_SUFFIX + _GROQ_API_SUFFIX, _GROQ_API_SUFFIX)
    return u or "https://api.groq.com"

logger = get_logger(__name__)


@dataclass
class LLMConfig:
    api_key: str | None
    model: str
    base_url: str
    temperature: float
    max_tokens: int
    timeout: float = 30.0


def current_config() -> LLMConfig:
    return LLMConfig(
        api_key=settings.groq_api_key,
        model=settings.groq_model,
        base_url=normalize_base_url(settings.groq_base_url),
        temperature=settings.llm_temperature,
        max_tokens=settings.llm_max_tokens,
        timeout=settings.llm_timeout,
    )


class LLMService:
    """Streaming chat completions. Provider isolated; model not hard-coded across app."""

    def __init__(self, config: LLMConfig | None = None):
        self.config = config or current_config()
        self._client = None
        self._client_key = None

    def ensure_configured(self) -> None:
        if not self.config.api_key or not self.config.api_key.strip():
            raise LLMNotConfigured(
                "Groq API key is not configured. Set GROQ_API_KEY in your environment "
                "(.env). AI answer generation is disabled; source ingestion and retrieval still work."
            )

    def _get_client(self):
        key = (self.config.api_key or "", normalize_base_url(self.config.base_url), self.config.timeout)
        cached = getattr(self, "_client_key", None)
        if self._client is None or cached != key:
            from groq import Groq
            self._client = Groq(api_key=self.config.api_key, base_url=normalize_base_url(self.config.base_url), timeout=self.config.timeout)
            self._client_key = key
        return self._client

    def complete_chat(self, messages: list[dict], *, temperature: float | None = None,
                        max_tokens: int | None = None) -> str:
        """Non-streaming chat completion. Same validated config as streaming."""
        self.ensure_configured()
        try:
            client = self._get_client()
            resp = client.chat.completions.create(
                model=self.config.model, messages=messages,  # type: ignore[arg-type]
                temperature=self.config.temperature if temperature is None else temperature,
                max_tokens=self.config.max_tokens if max_tokens is None else max_tokens,
                stream=False,
            )
            return (resp.choices[0].message.content or "").strip()  # type: ignore[union-attr]
        except LLMNotConfigured:
            raise
        except Exception as exc:  # noqa: BLE001
            logger.error("Groq request failed: %s", _safe(exc, self.config.api_key))
            raise LLMProviderError(_provider_message(exc, self.config.api_key)) from exc

    def stream_chat(self, messages: list[dict], *, temperature: float | None = None,
                    max_tokens: int | None = None) -> Iterator[str]:
        """Synchronous streaming generator of text deltas."""
        self.ensure_configured()
        try:
            client = self._get_client()
            stream = client.chat.completions.create(
                model=self.config.model,
                messages=messages,  # type: ignore[arg-type]
                temperature=self.config.temperature if temperature is None else temperature,
                max_tokens=self.config.max_tokens if max_tokens is None else max_tokens,
                stream=True,
            )
            for chunk in stream:
                try:
                    delta = chunk.choices[0].delta.content  # type: ignore[union-attr]
                except (IndexError, AttributeError):
                    delta = None
                if delta:
                    yield delta  # type: ignore[return-value]
        except LLMNotConfigured:
            raise
        except Exception as exc:  # noqa: BLE001
            logger.error("Groq request failed: %s", _safe(exc, self.config.api_key))
            raise LLMProviderError(_provider_message(exc, self.config.api_key)) from exc


class LLMProviderError(Exception):
    pass


_llm_singleton: LLMService | None = None


def get_llm_service() -> LLMService:
    """Reuse one LLM service + HTTP client across requests; re-sync config from settings each call."""
    global _llm_singleton
    if _llm_singleton is None:
        _llm_singleton = LLMService()
    else:
        cfg = current_config()
        _llm_singleton.config.api_key = cfg.api_key
        _llm_singleton.config.model = cfg.model
        _llm_singleton.config.base_url = cfg.base_url
        _llm_singleton.config.timeout = cfg.timeout
        _llm_singleton.config.temperature = cfg.temperature
        _llm_singleton.config.max_tokens = cfg.max_tokens
    return _llm_singleton


def _safe(exc: Exception, api_key: str | None) -> str:
    msg = str(exc)
    if api_key:
        msg = msg.replace(api_key, "<redacted>")
    return msg[:500]


def _provider_message(exc: Exception, api_key: str | None = None) -> str:
    name = exc.__class__.__name__
    if name in ("AuthenticationError", "PermissionDeniedError"):
        return "Groq authentication failed. Check GROQ_API_KEY. (Key not shown.)"
    if name == "NotFoundError":
        return "Groq returned 404. Verify GROQ_BASE_URL (no duplicated /openai/v1) and that GROQ_MODEL is a valid model id."
    if name in ("APITimeoutError", "TimeoutException"):
        return "Groq request timed out."
    if name in ("APIConnectionError", "APIError"):
        return "Groq provider unavailable or unreachable."
    if name == "RateLimitError":
        return "Groq rate limit reached. Try again shortly."
    if name == "BadRequestError":
        return "Groq rejected the request. Verify model and parameters."
    return f"AI provider error: {_safe(exc, api_key)[:200]}"
