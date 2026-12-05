"""URL ingestion: fetch page, extract main text. No fabrication; clear errors."""
from __future__ import annotations

import re
from urllib.parse import urlparse

import httpx

from app.core.exceptions import ValidationError

ALLOWED_SCHEMES = {"http", "https"}
MAX_BYTES = 5 * 1024 * 1024


def _extract_title(html: str) -> str | None:
    m = re.search(r"<title[^>]*>(.*?)</title>", html, re.IGNORECASE | re.DOTALL)
    if m:
        t = re.sub(r"\s+", " ", m.group(1)).strip()
        return t or None
    return None


def _html_to_text(html: str) -> str:
    # Strip scripts/styles, then tags; collapse whitespace. (No external readability dep.)
    html = re.sub(r"(?is)<(script|style|noscript|template|head)[^>]*>.*?</\1>", " ", html)
    html = re.sub(r"(?is)<br\s*/?>", "\n", html)
    html = re.sub(r"(?is)</(p|div|li|h[1-6]|section|article)>", "\n", html)
    text = re.sub(r"(?s)<[^>]+>", " ", html)
    # unescape common entities
    import html as _html
    text = _html.unescape(text)
    lines = [re.sub(r"[ \t]+", " ", ln).strip() for ln in text.split("\n")]
    out = [ln for ln in lines if ln]
    return "\n".join(out).strip()


def fetch_url_text(url: str) -> tuple[str, str | None]:
    parsed = urlparse(url.strip())
    if parsed.scheme.lower() not in ALLOWED_SCHEMES or not parsed.netloc:
        raise ValidationError("Only http(s) URLs are supported.", code="invalid_url")
    try:
        with httpx.Client(follow_redirects=True, timeout=20.0, headers={"User-Agent": "BigBrain/1.0"}) as client:
            resp = client.get(url.strip())
            resp.raise_for_status()
            raw = resp.content[:MAX_BYTES]
            ctype = resp.headers.get("content-type", "")
    except httpx.HTTPError as exc:
        raise ValidationError(f"Could not fetch URL: {exc}", code="fetch_failed") from exc

    if "html" in ctype or raw.lstrip()[:1] == b"<" or b"<html" in raw.lower()[:512]:
        html = raw.decode("utf-8", errors="replace")
        title = _extract_title(html)
        text = _html_to_text(html)
    else:
        title = None
        text = raw.decode("utf-8", errors="replace").strip()

    if not text:
        raise ValidationError("No extractable content at URL.", code="empty_content")
    return text, title
