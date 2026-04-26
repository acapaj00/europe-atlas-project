"""Router for /layers/{layer_name}."""

from __future__ import annotations

from fastapi import APIRouter, Path, Query

from app.geo.bbox import parse_bbox_param
from app.models.layers import LayerFeatureCollection, LayerName
from app.services import layers_service

router = APIRouter(tags=["layers"])


@router.get(
    "/layers/{layer_name}",
    response_model=LayerFeatureCollection,
    response_model_exclude_none=False,
)
def get_layer(
    layer_name: LayerName = Path(
        ..., description="One of the canonical thematic layer names."
    ),
    bbox: str = Query(
        ...,
        description="bbox as 'minLon,minLat,maxLon,maxLat' in EPSG:4326.",
    ),
    zoom: int = Query(
        ...,
        ge=0,
        le=18,
        description="Map zoom level used to pick simplification tolerance.",
    ),
) -> LayerFeatureCollection:
    """Return a clipped + simplified thematic layer for the given bbox + zoom.

    The query string ``bbox`` must follow the regex defined in §4.4 and the
    coordinates must lie inside [-180, 180] / [-90, 90]. ``zoom`` must be in
    [0, 18]. Out-of-range zoom is rejected by FastAPI's built-in validator and
    surfaced through the global ``RequestValidationError`` handler as a
    422 ``validation_error`` envelope (the spec's ``invalid_zoom`` semantic
    intent — see REVIEW.md M-1 resolution).
    """
    parsed = parse_bbox_param(bbox)
    return layers_service.get_layer(layer_name, parsed, zoom)
