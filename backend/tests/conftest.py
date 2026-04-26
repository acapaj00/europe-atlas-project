"""Pytest fixtures: build a temp data dir of valid sample GeoJSON files."""

from __future__ import annotations

import json
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient


def _square_polygon(
    min_lon: float, min_lat: float, max_lon: float, max_lat: float
) -> dict[str, Any]:
    """Return a closed-ring Polygon geometry for the given bbox."""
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


def _write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload), encoding="utf-8")


def _build_sample_data(root: Path) -> None:
    """Populate ``root`` with the minimal processed-data tree for tests."""
    countries_simplified = {
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                "geometry": _square_polygon(-5.0, 41.0, 9.5, 51.0),
                "properties": {
                    "iso_a3": "FRA",
                    "iso_a2": "FR",
                    "name": "France",
                    "name_local": "France",
                },
            },
            {
                "type": "Feature",
                "geometry": _square_polygon(5.5, 47.0, 15.0, 55.0),
                "properties": {
                    "iso_a3": "DEU",
                    "iso_a2": "DE",
                    "name": "Germany",
                    "name_local": "Deutschland",
                },
            },
        ],
    }
    _write_json(root / "countries_simplified.geojson", countries_simplified)

    fra_detail = {
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                "geometry": _square_polygon(-5.0, 41.0, 9.5, 51.0),
                "properties": {
                    "iso_a3": "FRA",
                    "iso_a2": "FR",
                    "name": "France",
                    "name_local": "France",
                    "area_km2": 643801.0,
                    "population": 67750000,
                    "capital": "Paris",
                },
            }
        ],
    }
    _write_json(root / "countries" / "FRA.geojson", fra_detail)

    layer_payload = {
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                "geometry": _square_polygon(2.0, 48.5, 2.7, 49.1),
                "properties": {
                    "class_name": "broadleaf_forest",
                    "value": 0.78,
                },
            },
            {
                "type": "Feature",
                "geometry": _square_polygon(20.0, 60.0, 21.0, 61.0),
                "properties": {
                    "class_name": "needleleaf_forest",
                    "value": 0.42,
                },
            },
        ],
    }
    for layer in ("terrain", "hydrology", "vegetation", "agriculture"):
        _write_json(root / "layers" / f"{layer}.geojson", layer_payload)

    cities_fra = {
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                "geometry": {"type": "Point", "coordinates": [2.3522, 48.8566]},
                "properties": {
                    "city_id": "fra-paris",
                    "name": "Paris",
                    "population": 2148000,
                    "is_capital": True,
                },
            }
        ],
    }
    _write_json(root / "cities" / "FRA.geojson", cities_fra)


@pytest.fixture()
def data_dir(tmp_path: Path) -> Path:
    """Materialize a fresh temporary processed-data tree per test."""
    root = tmp_path / "processed"
    _build_sample_data(root)
    return root


@pytest.fixture()
def client(data_dir: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[TestClient]:
    """Yield a TestClient with Settings.data_dir patched to ``data_dir``."""
    from app import config as config_module
    from app.services import geo_io

    config_module.get_settings.cache_clear()

    def _settings_factory() -> config_module.Settings:
        return config_module.Settings(data_dir=data_dir)

    monkeypatch.setattr(config_module, "get_settings", _settings_factory)
    geo_io.clear_cache()

    from app.main import create_app

    app = create_app()
    with TestClient(app) as test_client:
        yield test_client

    geo_io.clear_cache()
