"""Service helpers for the /layers endpoint."""

from __future__ import annotations

import json
import logging
from typing import Any

from fastapi import HTTPException, status

from app.geo.clip import clip_by_bbox
from app.geo.simplify import simplify_geom, tolerance_for_zoom
from app.models.layers import (
    LayerFeature,
    LayerFeatureCollection,
    LayerFeatureProperties,
    LayerMetadata,
    LayerName,
)
from app.services import geo_io

logger = logging.getLogger("app.layers")

# 10 MB serialized payload cap (§6).
PAYLOAD_LIMIT_BYTES: int = 10 * 1024 * 1024


def _gdf_to_geojson_dict(gdf: Any) -> dict[str, Any]:
    return json.loads(gdf.to_json())


def _build_collection(
    *,
    gdf: Any,
    layer: LayerName,
    zoom: int,
    bbox: tuple[float, float, float, float],
    tolerance: float,
) -> LayerFeatureCollection:
    raw = _gdf_to_geojson_dict(gdf)
    raw_features: list[dict[str, Any]] = raw.get("features", [])
    features = [
        LayerFeature(
            type="Feature",
            geometry=feat["geometry"],
            properties=LayerFeatureProperties(**(feat.get("properties") or {})),
        )
        for feat in raw_features
    ]
    metadata = LayerMetadata(
        layer=layer,
        zoom=zoom,
        bbox=bbox,
        feature_count=len(features),
        simplified_tolerance=tolerance,
    )
    return LayerFeatureCollection(
        type="FeatureCollection", features=features, metadata=metadata
    )


def _serialized_size(payload: LayerFeatureCollection) -> int:
    return len(payload.model_dump_json().encode("utf-8"))


def get_layer(
    layer_name: LayerName,
    bbox: tuple[float, float, float, float],
    zoom: int,
) -> LayerFeatureCollection:
    """Clip + simplify a thematic layer to ``bbox`` for the given ``zoom``.

    Implements the 10 MB / retry-once / ``payload_too_large`` rule (§6).
    """
    try:
        gdf = geo_io.load_layer(layer_name)
    except geo_io.GeoFileNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "error": "layer_not_found",
                "detail": f"Layer '{layer_name.value}' is not available.",
            },
        ) from exc

    min_lon, min_lat, max_lon, max_lat = bbox
    clipped = clip_by_bbox(gdf, min_lon, min_lat, max_lon, max_lat)

    tolerance = tolerance_for_zoom(zoom)
    simplified = simplify_geom(clipped, tolerance)
    collection = _build_collection(
        gdf=simplified,
        layer=layer_name,
        zoom=zoom,
        bbox=bbox,
        tolerance=tolerance,
    )

    if _serialized_size(collection) <= PAYLOAD_LIMIT_BYTES:
        return collection

    # Retry once with double tolerance (§6).
    retry_tolerance = tolerance * 2.0
    logger.warning(
        "layer payload exceeded limit; retrying layer=%s zoom=%d tolerance=%.4f",
        layer_name.value,
        zoom,
        retry_tolerance,
    )
    simplified_retry = simplify_geom(clipped, retry_tolerance)
    collection_retry = _build_collection(
        gdf=simplified_retry,
        layer=layer_name,
        zoom=zoom,
        bbox=bbox,
        tolerance=retry_tolerance,
    )
    if _serialized_size(collection_retry) <= PAYLOAD_LIMIT_BYTES:
        return collection_retry

    raise HTTPException(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        detail={
            "error": "payload_too_large",
            "detail": (
                "Resulting payload exceeds 10 MB. Zoom out or request a "
                "smaller bbox."
            ),
        },
    )
