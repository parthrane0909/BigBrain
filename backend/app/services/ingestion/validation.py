"""Upload validation: actual content, type, size, safe handling. No execution."""
from __future__ import annotations

from app.core.config import settings
from app.core.exceptions import ValidationError

PDF_MAGIC = b"%PDF-"
PDF_EXTENSIONS = {".pdf"}
PDF_MIME = {"application/pdf", "application/x-pdf", "application/acrobat"}


def validate_pdf_upload(
    *,
    filename: str | None,
    content_type: str | None,
    data: bytes,
    max_size: int | None = None,
) -> str:
    """Validate a PDF upload; return the safe display name. Raises ValidationError."""
    limit = max_size if max_size is not None else settings.max_upload_size

    if not data:
        raise ValidationError("Uploaded file is empty.", code="empty_file")

    if len(data) > limit:
        raise ValidationError(
            f"File exceeds maximum size of {limit} bytes.", code="file_too_large"
        )

    name = (filename or "untitled.pdf").strip()
    # Reject path traversal in the supplied name.
    if "/" in name or "\\" in name or name in {"..", "."}:
        raise ValidationError("Invalid filename.", code="invalid_filename")

    lower = name.lower()
    if not any(lower.endswith(ext) for ext in PDF_EXTENSIONS):
        raise ValidationError("Only PDF files are supported.", code="invalid_file_type")

    # Validate ACTUAL content via magic bytes, not just extension.
    head = data[:1024]
    if PDF_MAGIC not in head:
        raise ValidationError(
            "File content is not a valid PDF (missing %PDF header).", code="invalid_pdf"
        )

    # If a content type is provided, it must not contradict PDF.
    if content_type and content_type.split(";")[0].strip().lower() not in PDF_MIME | {"application/octet-stream"}:
        raise ValidationError("Uploaded content type is not PDF.", code="invalid_file_type")

    from app.services.ingestion.storage import sanitize_display_name

    return sanitize_display_name(name)
