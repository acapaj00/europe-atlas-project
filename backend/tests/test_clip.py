"""Unit tests for ``app.geo.clip`` bbox clipping helpers."""

from __future__ import annotations

import geopandas as gpd
from shapely.geometry import Polygon

from app.geo.clip import clip_by_bbox


def _square(min_lon: float, min_lat: float, max_lon: float, max_lat: float) -> Polygon:
    return Polygon(
        [
            (min_lon, min_lat),
            (max_lon, min_lat),
            (max_lon, max_lat),
            (min_lon, max_lat),
            (min_lon, min_lat),
        ]
    )


def test_clip_returns_empty_when_no_features_intersect() -> None:
    """Geometries entirely outside the bbox are excluded."""
    far_away = _square(50.0, 50.0, 60.0, 60.0)
    gdf = gpd.GeoDataFrame({"name": ["far"]}, geometry=[far_away], crs="EPSG:4326")

    clipped = clip_by_bbox(gdf, 0.0, 0.0, 1.0, 1.0)
    assert clipped.empty


def test_clip_passes_through_empty_input() -> None:
    """An empty input GeoDataFrame returns empty without error."""
    empty = gpd.GeoDataFrame({"name": []}, geometry=[], crs="EPSG:4326")
    result = clip_by_bbox(empty, 0.0, 0.0, 1.0, 1.0)
    assert result.empty


def test_clip_prunes_empty_geometries_after_intersection() -> None:
    """Boundary-touching geometries that produce empty results are pruned."""
    overlapping = _square(0.0, 0.0, 1.0, 1.0)
    boundary = _square(2.0, 2.0, 3.0, 3.0)  # entirely outside
    gdf = gpd.GeoDataFrame(
        {"name": ["overlapping", "boundary"]},
        geometry=[overlapping, boundary],
        crs="EPSG:4326",
    )

    clipped = clip_by_bbox(gdf, 0.0, 0.0, 1.0, 1.0)
    # Only the overlapping polygon survives (no empty-geometry rows).
    assert len(clipped) == 1
    assert clipped.iloc[0]["name"] == "overlapping"
    assert not clipped.geometry.is_empty.any()


def test_clip_trims_geometry_crossing_bbox() -> None:
    """Polygons crossing the bbox are trimmed to the bbox boundary."""
    crossing = _square(-0.5, -0.5, 0.5, 0.5)
    gdf = gpd.GeoDataFrame({"name": ["x"]}, geometry=[crossing], crs="EPSG:4326")

    clipped = clip_by_bbox(gdf, 0.0, 0.0, 1.0, 1.0)
    assert len(clipped) == 1
    geom = clipped.iloc[0].geometry
    minx, miny, maxx, maxy = geom.bounds
    assert minx >= 0.0 and miny >= 0.0
    assert maxx <= 0.5 and maxy <= 0.5
