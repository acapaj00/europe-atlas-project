"""Bbox query-string parsing and validation."""

from __future__ import annotations

import re
from typing import Final

from fastapi import HTTPException, status

# §4.4 — exactly four signed decimal numbers, comma-separated, no spaces.
BBOX_REGEX: Final[re.Pattern[str]] = re.compile(
    r"^-?\d+(\.\d+)?,-?\d+(\.\d+)?,-?\d+(\.\d+)?,-?\d+(\.\d+)?$"
)

_LON_MIN: Final[float] = -180.0
_LON_MAX: Final[float] = 180.0
_LAT_MIN: Final[float] = -90.0
_LAT_MAX: Final[float] = 90.0


def _raise_invalid_bbox(detail: str) -> None:
    raise HTTPException(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        detail={"error": "invalid_bbox", "detail": detail},
    )


def parse_bbox_param(value: str) -> tuple[float, float, float, float]:
    """Parse and validate a ``bbox=minLon,minLat,maxLon,maxLat`` query value.

    Raises :class:`HTTPException` with ``status_code=422`` and the canonical
    ``invalid_bbox`` error code when the input fails any check.
    """
    if not isinstance(value, str) or not value:
        _raise_invalid_bbox(
            "Expected 'minLon,minLat,maxLon,maxLat' with four numeric values."
        )

    if not BBOX_REGEX.match(value):
        _raise_invalid_bbox(
            "Expected 'minLon,minLat,maxLon,maxLat' with four numeric values."
        )

    parts = value.split(",")
    try:
        min_lon, min_lat, max_lon, max_lat = (float(p) for p in parts)
    except ValueError:
        _raise_invalid_bbox("Bbox values must be numeric.")
        raise  # pragma: no cover — _raise_invalid_bbox always raises.

    if not (_LON_MIN <= min_lon <= _LON_MAX and _LON_MIN <= max_lon <= _LON_MAX):
        _raise_invalid_bbox(
            f"Longitudes must be within [{_LON_MIN}, {_LON_MAX}]."
        )
    if not (_LAT_MIN <= min_lat <= _LAT_MAX and _LAT_MIN <= max_lat <= _LAT_MAX):
        _raise_invalid_bbox(
            f"Latitudes must be within [{_LAT_MIN}, {_LAT_MAX}]."
        )
    if min_lon >= max_lon:
        _raise_invalid_bbox(
            "Expected 'minLon,minLat,maxLon,maxLat' with minLon < maxLon."
        )
    if min_lat >= max_lat:
        _raise_invalid_bbox(
            "Expected 'minLon,minLat,maxLon,maxLat' with minLat < maxLat."
        )

    return (min_lon, min_lat, max_lon, max_lat)
