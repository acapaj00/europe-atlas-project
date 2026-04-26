"""Bounding-box clipping for GeoDataFrames."""

from __future__ import annotations

import geopandas as gpd
from shapely.geometry import box


def clip_by_bbox(
    gdf: gpd.GeoDataFrame,
    min_lon: float,
    min_lat: float,
    max_lon: float,
    max_lat: float,
) -> gpd.GeoDataFrame:
    """Return rows of ``gdf`` whose geometry intersects the given bbox.

    Uses the spatial index via ``GeoDataFrame.cx`` for an inexpensive bbox
    pre-filter, then runs a precise ``intersection`` so geometries crossing the
    bbox are trimmed to the bbox boundary.
    """
    if gdf.empty:
        return gdf

    # Coarse bbox pre-filter using the spatial index.
    candidate = gdf.cx[min_lon:max_lon, min_lat:max_lat]
    if candidate.empty:
        return candidate.copy()

    bbox_geom = box(min_lon, min_lat, max_lon, max_lat)
    clipped = candidate.copy()
    clipped["geometry"] = candidate.geometry.intersection(bbox_geom)
    # Drop empty geometries created by intersection at exact boundaries.
    clipped = clipped[~clipped.geometry.is_empty & clipped.geometry.notna()]
    return clipped
