"""Pydantic models for thematic layer endpoints."""

from __future__ import annotations

from enum import Enum
from typing import Any, Literal

from pydantic import BaseModel, Field


class LayerName(str, Enum):
    """Canonical thematic layer identifiers."""

    terrain = "terrain"
    hydrology = "hydrology"
    vegetation = "vegetation"
    agriculture = "agriculture"


class LayerFeatureProperties(BaseModel):
    """Open-ended feature properties for thematic layers.

    Common keys are typed; everything else is allowed via ``extra='allow'``.
    """

    model_config = {"extra": "allow"}

    class_name: str | None = None
    value: float | None = None
    name: str | None = None


class LayerFeature(BaseModel):
    """A single thematic-layer feature (Polygon, MultiPolygon, LineString, ...)."""

    type: Literal["Feature"]
    geometry: dict[str, Any]
    properties: LayerFeatureProperties


class LayerMetadata(BaseModel):
    """Echoed metadata describing what was clipped, simplified, and returned."""

    layer: LayerName
    zoom: int = Field(..., ge=0, le=18)
    bbox: tuple[float, float, float, float]
    feature_count: int = Field(..., ge=0)
    simplified_tolerance: float = Field(..., ge=0.0)


class LayerFeatureCollection(BaseModel):
    """FeatureCollection envelope for a clipped + simplified thematic layer."""

    type: Literal["FeatureCollection"]
    features: list[LayerFeature]
    metadata: LayerMetadata
