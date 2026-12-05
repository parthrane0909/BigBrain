"""Safe local filesystem storage for originals. Safe generated names; traversal protection."""
from __future__ import annotations

import re
import uuid
from pathlib import Path

from app.core.config import settings

_SAFE = re.compile(r"[^A-Za-z0-9._-]+")


def safe_storage_name(original_filename: str, *, extension: str) -> str:
    """Generate a safe storage filename; never trust the client name for the path."""
    return f"{uuid.uuid4().hex}{extension}"


def sanitize_display_name(filename: str) -> str:
    name = Path(filename).name  # strip any directory components
    name = _SAFE.sub("_", name).strip("._") or "untitled"
    return name[:255]


def notebook_dir(notebook_id: str) -> Path:
    base = settings.upload_path
    d = (base / sanitize_display_name(notebook_id)).resolve()
    _ensure_within(base, d)
    d.mkdir(parents=True, exist_ok=True)
    return d


def resolve_within_storage(path: str | Path) -> Path:
    base = settings.upload_path
    target = Path(path)
    if not target.is_absolute():
        target = (base / target).resolve()
    else:
        target = target.resolve()
    _ensure_within(base, target)
    return target


def _ensure_within(base: Path, target: Path) -> None:
    base_r = base.resolve()
    try:
        target.relative_to(base_r)
    except ValueError as exc:
        raise ValueError("Path escapes storage root") from exc
