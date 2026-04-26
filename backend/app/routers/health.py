"""Liveness probe endpoint."""

from __future__ import annotations

from fastapi import APIRouter

from app import __version__
from app.models.common import HealthResponse

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthResponse)
def get_health() -> HealthResponse:
    """Return a static liveness response with the running app version."""
    return HealthResponse(status="ok", version=__version__)
