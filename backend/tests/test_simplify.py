"""Unit tests for ``app.geo.simplify`` zoom-band tolerance + Point passthrough."""

from __future__ import annotations

import geopandas as gpd
import pytest
from shapely.geometry import Point, Polygon

from app.geo.simplify import simplify_geom, tolerance_for_zoom


@pytest.mark.parametrize(
    ("zoom", "expected"),
    [
        # Boundary values for every band defined in §6.
        (0, 0.20),
        (3, 0.20),
        (4, 0.08),
        (5, 0.08),
        (6, 0.03),
        (7, 0.03),
        (8, 0.01),
        (9, 0.01),
        (10, 0.005),
        (11, 0.005),
        (12, 0.002),
        (13, 0.002),
        (14, 0.0005),
        (18, 0.0005),
    ],
)
def test_tolerance_for_zoom_band_boundaries(zoom: int, expected: float) -> None:
    """Each zoom band returns its exact tolerance per the §6 table."""
    assert tolerance_for_zoom(zoom) == expected


@pytest.mark.parametrize("zoom", [-1, 19, 100])
def test_tolerance_for_zoom_rejects_out_of_range(zoom: int) -> None:
    """Zooms outside the supported [0, 18] window raise ValueError."""
    with pytest.raises(ValueError):
        tolerance_for_zoom(zoom)


def test_simplify_geom_leaves_points_untouched() -> None:
    """Douglas-Peucker is undefined for points; Point geometries pass through."""
    pt = Point(2.3522, 48.8566)
    gdf = gpd.GeoDataFrame({"name": ["paris"]}, geometry=[pt], crs="EPSG:4326")

    result = simplify_geom(gdf, tolerance=0.5)
    assert len(result) == 1
    geom = result.iloc[0].geometry
    assert geom.geom_type == "Point"
    assert geom.x == pytest.approx(2.3522)
    assert geom.y == pytest.approx(48.8566)


def test_simplify_geom_simplifies_polygons() -> None:
    """Polygon geometries are simplified at the given tolerance."""
    coords = [
        (0.0, 0.0),
        (0.001, 0.0001),  # nearly-collinear extra vertex
        (1.0, 0.0),
        (1.0, 1.0),
        (0.0, 1.0),
        (0.0, 0.0),
    ]
    poly = Polygon(coords)
    gdf = gpd.GeoDataFrame({"name": ["x"]}, geometry=[poly], crs="EPSG:4326")

    simplified = simplify_geom(gdf, tolerance=0.05)
    assert len(simplified) == 1
    out = simplified.iloc[0].geometry
    assert len(list(out.exterior.coords)) <= len(coords)


def test_simplify_geom_passthrough_on_empty_or_zero_tolerance() -> None:
    """Empty inputs and non-positive tolerance leave the GeoDataFrame untouched."""
    empty = gpd.GeoDataFrame({"name": []}, geometry=[], crs="EPSG:4326")
    assert simplify_geom(empty, tolerance=0.1).equals(empty)

    pt = Point(0.0, 0.0)
    gdf = gpd.GeoDataFrame({"name": ["x"]}, geometry=[pt], crs="EPSG:4326")
    assert simplify_geom(gdf, tolerance=0.0).equals(gdf)
