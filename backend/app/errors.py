"""Centralised exception handlers producing the canonical error envelope."""

from __future__ import annotations

import logging
from typing import Any

from fastapi import FastAPI
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.requests import Request

from app.models.common import ErrorResponse

logger = logging.getLogger("app.errors")


def _envelope(error: str, detail: str | None, status_code: int) -> JSONResponse:
    body = ErrorResponse(error=error, detail=detail).model_dump()
    return JSONResponse(status_code=status_code, content=jsonable_encoder(body))


def _summarize_validation_error(exc: RequestValidationError) -> str:
    """Produce a short human-readable detail string from the first failure."""
    errors = exc.errors()
    if not errors:
        return "Request validation failed."
    first = errors[0]
    loc = ".".join(str(part) for part in first.get("loc", ()))
    msg = first.get("msg", "invalid value")
    return f"{loc}: {msg}" if loc else msg


def _http_exception_to_envelope(exc: StarletteHTTPException) -> JSONResponse:
    """Translate an HTTPException into the canonical error envelope.

    The ``detail`` field of the exception may already contain the canonical
    ``{"error": ..., "detail": ...}`` payload (set by routers); pass it through
    unchanged in that case.
    """
    detail: Any = exc.detail
    if isinstance(detail, dict) and "error" in detail:
        return _envelope(
            error=str(detail.get("error", "http_error")),
            detail=(
                str(detail["detail"]) if detail.get("detail") is not None else None
            ),
            status_code=exc.status_code,
        )
    return _envelope(
        error="http_error",
        detail=str(detail) if detail is not None else None,
        status_code=exc.status_code,
    )


async def validation_exception_handler(
    _request: Request, exc: RequestValidationError
) -> JSONResponse:
    """Map FastAPI validation errors to the canonical envelope."""
    return _envelope(
        error="validation_error",
        detail=_summarize_validation_error(exc),
        status_code=422,
    )


async def http_exception_handler(
    _request: Request, exc: StarletteHTTPException
) -> JSONResponse:
    """Map raised HTTPExceptions to the canonical envelope."""
    return _http_exception_to_envelope(exc)


async def unhandled_exception_handler(
    request: Request, exc: Exception
) -> JSONResponse:
    """Catch-all handler — never leaks internals; logs full traceback."""
    logger.exception(
        "unhandled_exception path=%s method=%s err=%r",
        request.url.path,
        request.method,
        exc,
    )
    return _envelope(error="internal_error", detail=None, status_code=500)


def register_exception_handlers(app: FastAPI) -> None:
    """Attach the three exception handlers to the FastAPI app."""
    app.add_exception_handler(RequestValidationError, validation_exception_handler)
    app.add_exception_handler(StarletteHTTPException, http_exception_handler)
    app.add_exception_handler(Exception, unhandled_exception_handler)
