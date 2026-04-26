"""Unit tests for the in-process GeoJSON IO + caching layer (geo_io)."""

from __future__ import annotations

import json
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

import pytest

from app.services import geo_io


def _square_polygon(min_lon: float, min_lat: float, max_lon: float, max_lat: float) -> dict[str, Any]:
    return {
        "type": "Polygon",
        "coordinates": [
            [
                [min_lon, min_lat],
                [max_lon, min_lat],
                [max_lon, max_lat],
                [min_lon, max_lat],
                [min_lon, min_lat],
            ]
        ],
    }


def _write_collection(path: Path, properties: dict[str, Any]) -> None:
    payload = {
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                "geometry": _square_polygon(0.0, 0.0, 1.0, 1.0),
                "properties": properties,
            }
        ],
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload), encoding="utf-8")


@pytest.fixture(autouse=True)
def _isolate_cache() -> None:
    """Ensure each test starts with an empty geo_io cache."""
    geo_io.clear_cache()
    yield
    geo_io.clear_cache()


def test_load_cached_raises_geo_file_not_found(tmp_path: Path) -> None:
    """Missing files must surface as ``GeoFileNotFoundError``."""
    missing = tmp_path / "does_not_exist.geojson"
    with pytest.raises(geo_io.GeoFileNotFoundError):
        geo_io._load_cached(missing)


def test_load_cached_caches_after_first_read(tmp_path: Path) -> None:
    """Subsequent calls return the cached GeoDataFrame without re-reading."""
    target = tmp_path / "sample.geojson"
    _write_collection(target, {"name": "first"})

    first = geo_io._load_cached(target)
    second = geo_io._load_cached(target)
    assert first is second  # cached identity


def test_load_cached_double_check_locks_under_concurrency(tmp_path: Path) -> None:
    """Concurrent first-time reads must read the file at most once."""
    target = tmp_path / "concurrent.geojson"
    _write_collection(target, {"name": "shared"})

    barrier = threading.Barrier(8)

    def _race() -> int:
        barrier.wait()
        gdf = geo_io._load_cached(target)
        return len(gdf)

    with ThreadPoolExecutor(max_workers=8) as ex:
        results = list(ex.map(lambda _i: _race(), range(8)))

    # All threads should observe the same single feature.
    assert results == [1] * 8

    # And subsequent calls return the same cached instance.
    cached = geo_io._load_cached(target)
    assert cached is geo_io._load_cached(target)


def test_load_cached_propagates_missing_file_after_lock(tmp_path: Path) -> None:
    """If the file disappears between calls the error propagates cleanly."""
    target = tmp_path / "vanishing.geojson"
    _write_collection(target, {"name": "ghost"})

    geo_io._load_cached(target)
    geo_io.clear_cache()
    target.unlink()

    with pytest.raises(geo_io.GeoFileNotFoundError):
        geo_io._load_cached(target)
