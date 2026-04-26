"""GeoJSON file IO with simple in-process caching.

Each file is loaded lazily on first request and cached in a module-level
dictionary keyed by the absolute filesystem path. Files are small enough
(< 200 MB total expected) to keep resident for the process lifetime (§8).
"""

from __future__ import annotations

import logging
import threading
from pathlib import Path

import geopandas as gpd

from app import config as config_module
from app.config import Settings
from app.models.layers import LayerName

logger = logging.getLogger("app.geo_io")

_CACHE: dict[str, gpd.GeoDataFrame] = {}
_CACHE_LOCK = threading.Lock()


class GeoFileNotFoundError(FileNotFoundError):
    """Raised when a required GeoJSON artifact is missing on disk."""


def _data_dir(settings: Settings | None = None) -> Path:
    # Look up ``get_settings`` on the module so test monkeypatches that
    # replace ``app.config.get_settings`` are honored.
    return (settings or config_module.get_settings()).data_dir


def _load_cached(path: Path) -> gpd.GeoDataFrame:
    """Return the cached GeoDataFrame for ``path`` or read it from disk."""
    key = str(path.resolve())
    cached = _CACHE.get(key)
    if cached is not None:
        return cached

    with _CACHE_LOCK:
        cached = _CACHE.get(key)
        if cached is not None:
            return cached
        # Existence check is performed inside the lock to avoid a
        # time-of-check / time-of-use race where the file could disappear
        # between an outer ``exists()`` and the read below (REVIEW.md M-4).
        if not path.exists():
            raise GeoFileNotFoundError(f"GeoJSON file not found: {path}")
        logger.info("Loading GeoJSON from disk: %s", path)
        try:
            gdf = gpd.read_file(path)
        except FileNotFoundError as exc:
            # If the file vanishes between the existence check and the read
            # (e.g. concurrent deletion), surface our domain-specific error
            # rather than the bare FileNotFoundError.
            raise GeoFileNotFoundError(
                f"GeoJSON file not found: {path}"
            ) from exc
        _CACHE[key] = gdf
        return gdf


def clear_cache() -> None:
    """Drop every cached GeoDataFrame. Intended for tests."""
    with _CACHE_LOCK:
        _CACHE.clear()


def load_countries_simplified(
    settings: Settings | None = None,
) -> gpd.GeoDataFrame:
    """Load the pre-simplified Europe-wide countries FeatureCollection."""
    path = _data_dir(settings) / "countries_simplified.geojson"
    return _load_cached(path)


def load_country(
    iso3: str, settings: Settings | None = None
) -> gpd.GeoDataFrame:
    """Load a high-detail single-country GeoJSON file by ISO-3 code."""
    iso3_norm = iso3.upper()
    path = _data_dir(settings) / "countries" / f"{iso3_norm}.geojson"
    return _load_cached(path)


def load_layer(
    layer_name: LayerName, settings: Settings | None = None
) -> gpd.GeoDataFrame:
    """Load a thematic layer GeoJSON file."""
    path = _data_dir(settings) / "layers" / f"{layer_name.value}.geojson"
    return _load_cached(path)


def load_cities(
    iso3: str, settings: Settings | None = None
) -> gpd.GeoDataFrame:
    """Load the city points file for a country."""
    iso3_norm = iso3.upper()
    path = _data_dir(settings) / "cities" / f"{iso3_norm}.geojson"
    return _load_cached(path)
