"""Structured API errors and exception handlers (no stack traces / secrets to clients)."""
from __future__ import annotations

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException


class AppError(Exception):
    def __init__(self, message: str, *, code: str = "error", status_code: int = 400):
        super().__init__(message)
        self.message = message
        self.code = code
        self.status_code = status_code


class NotFoundError(AppError):
    def __init__(self, message: str, *, code: str = "not_found"):
        super().__init__(message, code=code, status_code=404)


class ValidationError(AppError):
    def __init__(self, message: str, *, code: str = "validation_error"):
        super().__init__(message, code=code, status_code=422)


class ProcessingError(AppError):
    def __init__(self, message: str, *, code: str = "processing_failed"):
        super().__init__(message, code=code, status_code=422)


class LLMNotConfigured(AppError):
    def __init__(self, message: str = "AI answer generation is not configured."):
        super().__init__(message, code="llm_not_configured", status_code=503)


class ProviderNotConfigured(AppError):
    def __init__(self, message: str):
        super().__init__(message, code="provider_not_configured", status_code=503)


def _body(code: str, message: str) -> dict:
    return {"error": {"code": code, "message": message}}


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(AppError)
    async def app_error_handler(_: Request, exc: AppError) -> JSONResponse:
        return JSONResponse(status_code=exc.status_code, content=_body(exc.code, exc.message))

    @app.exception_handler(StarletteHTTPException)
    async def http_error_handler(_: Request, exc: StarletteHTTPException) -> JSONResponse:
        return JSONResponse(status_code=exc.status_code, content=_body("http_error", str(exc.detail)))

    @app.exception_handler(RequestValidationError)
    async def validation_error_handler(_: Request, exc: RequestValidationError) -> JSONResponse:
        return JSONResponse(
            status_code=422,
            content=_body("validation_error", "Request validation failed.", ),
        )

    @app.exception_handler(Exception)
    async def unhandled_error_handler(_: Request, exc: Exception) -> JSONResponse:
        # Never leak internals; message is generic.
        return JSONResponse(status_code=500, content=_body("internal_error", "An unexpected error occurred."))
