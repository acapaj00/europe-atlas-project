"""Pydantic models for city endpoints."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field


class CityProperties(BaseModel):
    """Properties carried by a city Point feature."""

    city_id: str = Field(..., description="Stable slug, e.g. 'fra-paris'.")
    name: str
    population: int | None = None
    is_capital: bool = False


class CityFeature(BaseModel):
    """A city GeoJSON Point feature."""

    type: Literal["Feature"]
    geometry: dict[str, Any]
    properties: CityProperties


class CitiesFeatureCollection(BaseModel):
    """FeatureCollection of cities for a single country."""

    type: Literal["FeatureCollection"]
    features: list[CityFeature]
