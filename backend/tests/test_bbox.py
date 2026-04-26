"""Unit tests for bbox parsing."""

from __future__ import annotations

import pytest
from fastapi import HTTPException

from app.geo.bbox import parse_bbox_param


def test_parse_bbox_accepts_negative_coords() -> None:
    """Negative longitudes and latitudes are valid as long as min < max."""
    bbox = parse_bbox_param("-10.5,-2.0,5.0,10.0")
    assert bbox == (-10.5, -2.0, 5.0, 10.0)


def test_parse_bbox_accepts_integer_only_values() -> None:
    """Integer-only coordinates without decimals are accepted by the regex."""
    bbox = parse_bbox_param("0,0,1,1")
    assert bbox == (0.0, 0.0, 1.0, 1.0)


def test_parse_bbox_rejects_swapped_lon() -> None:
    """minLon >= maxLon is rejected with invalid_bbox."""
    with pytest.raises(HTTPException) as exc_info:
        parse_bbox_param("5.0,0.0,2.0,1.0")
    assert exc_info.value.status_code == 422
    assert exc_info.value.detail["error"] == "invalid_bbox"


def test_parse_bbox_rejects_swapped_lat() -> None:
    """minLat >= maxLat is rejected with invalid_bbox."""
    with pytest.raises(HTTPException) as exc_info:
        parse_bbox_param("0.0,5.0,1.0,2.0")
    assert exc_info.value.status_code == 422
    assert exc_info.value.detail["error"] == "invalid_bbox"


def test_parse_bbox_rejects_lon_out_of_range() -> None:
    """Longitudes outside [-180, 180] are rejected."""
    with pytest.raises(HTTPException) as exc_info:
        parse_bbox_param("-200.0,0.0,10.0,5.0")
    assert exc_info.value.status_code == 422
    assert exc_info.value.detail["error"] == "invalid_bbox"


def test_parse_bbox_rejects_lat_out_of_range() -> None:
    """Latitudes outside [-90, 90] are rejected."""
    with pytest.raises(HTTPException) as exc_info:
        parse_bbox_param("0.0,-95.0,5.0,10.0")
    assert exc_info.value.status_code == 422
    assert exc_info.value.detail["error"] == "invalid_bbox"


def test_parse_bbox_rejects_wrong_part_count() -> None:
    """Strings with fewer than four numeric components are rejected."""
    with pytest.raises(HTTPException):
        parse_bbox_param("1.0,2.0,3.0")


def test_parse_bbox_rejects_non_numeric() -> None:
    """Non-numeric components are rejected."""
    with pytest.raises(HTTPException):
        parse_bbox_param("a,b,c,d")


def test_parse_bbox_rejects_spaces() -> None:
    """Whitespace inside the bbox value is rejected by the regex."""
    with pytest.raises(HTTPException):
        parse_bbox_param("0.0, 0.0, 1.0, 1.0")
