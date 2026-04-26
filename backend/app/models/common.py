"""Common Pydantic models shared across endpoints."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class ErrorResponse(BaseModel):
    """Canonical error envelope used by every error response."""

    error: str = Field(..., description="Snake-case error code.")
    detail: str | None = Field(default=None, description="Human-readable explanation.")


class BBox(BaseModel):
    """Validated bounding box in EPSG:4326 (lon/lat in degrees)."""

    min_lon: float = Field(..., ge=-180.0, le=180.0)
    min_lat: float = Field(..., ge=-90.0, le=90.0)
    max_lon: float = Field(..., ge=-180.0, le=180.0)
    max_lat: float = Field(..., ge=-90.0, le=90.0)

    def as_tuple(self) -> tuple[float, float, float, float]:
        """Return the bbox as a (min_lon, min_lat, max_lon, max_lat) tuple."""
        return (self.min_lon, self.min_lat, self.max_lon, self.max_lat)


class HealthResponse(BaseModel):
    """Liveness probe response."""

    status: Literal["ok"] = Field(
        default="ok",
        description="Always 'ok' when the service is healthy.",
    )
    version: str = Field(..., description="Application semantic version.")
