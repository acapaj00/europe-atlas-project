"""Zoom-aware Douglas-Peucker simplification helpers."""

from __future__ import annotations

from typing import Final

import geopandas as gpd

# §6 — exact zoom -> tolerance (degrees) table.
_ZOOM_BANDS: Final[tuple[tuple[int, int, float], ...]] = (
    (0, 3, 0.20),
    (4, 5, 0.08),
    (6, 7, 0.03),
    (8, 9, 0.01),
    (10, 11, 0.005),
    (12, 13, 0.002),
    (14, 18, 0.0005),
)

_MIN_ZOOM: Final[int] = 0
_MAX_ZOOM: Final[int] = 18


def tolerance_for_zoom(zoom: int) -> float:
    """Return the simplification tolerance in degrees for a given map zoom."""
    if zoom < _MIN_ZOOM or zoom > _MAX_ZOOM:
        raise ValueError(f"zoom must be within [{_MIN_ZOOM}, {_MAX_ZOOM}].")
    for low, high, tolerance in _ZOOM_BANDS:
        if low <= zoom <= high:
            return tolerance
    # Defensive — the bands cover [0, 18] exhaustively.
    raise ValueError(f"No tolerance band defined for zoom={zoom}.")


def simplify_geom(
    gdf: gpd.GeoDataFrame, tolerance: float
) -> gpd.GeoDataFrame:
    """Run Douglas-Peucker simplification on every geometry.

    ``preserve_topology=True`` keeps polygons valid. Point geometries are
    untouched because Douglas-Peucker is undefined for points (§6).
    """
    if gdf.empty or tolerance <= 0:
        return gdf

    out = gdf.copy()
    geoms = out.geometry
    is_point = geoms.geom_type.isin(["Point", "MultiPoint"])
    # Only simplify non-point geometries.
    if (~is_point).any():
        simplified = geoms[~is_point].simplify(tolerance, preserve_topology=True)
        out.loc[~is_point, "geometry"] = simplified
    return out
