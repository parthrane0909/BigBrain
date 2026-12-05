"""Web search provider abstraction. No fabricated results; clear config guidance when unavailable."""
from __future__ import annotations

from dataclasses import dataclass

from app.core.config import settings
from app.core.exceptions import ProviderNotConfigured


@dataclass
class WebSearchResult:
    title: str
    url: str
    description: str


class WebSearchProvider:
    name = "base"

    def search(self, query: str, *, limit: int = 8) -> list[WebSearchResult]:
        raise NotImplementedError


class NoopWebSearchProvider(WebSearchProvider):
    """Default when no provider is configured. Never invents results."""

    name = "none"

    def search(self, query: str, *, limit: int = 8) -> list[WebSearchResult]:
        raise ProviderNotConfigured(
            "Web search is not configured. Set WEB_SEARCH_PROVIDER and WEB_SEARCH_API_KEY "
            "for a supported provider (none configured in this environment). "
            "PDF upload, pasted text, notes, and URL ingestion remain available; no results are fabricated."
        )


def get_web_search_provider() -> WebSearchProvider:
    provider = (settings.web_search_provider or "").strip().lower()
    if provider in ("", "none", "noop"):
        return NoopWebSearchProvider()
    # Extensible: register concrete providers here. Unknown provider -> clear error.
    raise ProviderNotConfigured(
        f"Unknown web search provider '{provider}'. Supported in this build: none configured. "
        "Provide a provider implementation; no results are fabricated."
    )
