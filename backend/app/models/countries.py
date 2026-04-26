"""Pydantic models for country endpoints."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field


class CountryProperties(BaseModel):
    """Lightweight country properties for the Europe overview FeatureCollection."""

    iso_a3: str = Field(..., description="ISO 3166-1 alpha-3 code (uppercase).")
    iso_a2: str = Field(..., description="ISO 3166-1 alpha-2 code (uppercase).")
    name: str = Field(..., description="English country name.")
    name_local: str | None = Field(default=None, description="Local-language name.")


class CountryFeature(BaseModel):
    """A simplified country GeoJSON feature."""

    type: Literal["Feature"]
    geometry: dict[str, Any]
    properties: CountryProperties


class CountriesFeatureCollection(BaseModel):
    """FeatureCollection of simplified country borders."""

    type: Literal["FeatureCollection"]
    features: list[CountryFeature]


class CountryMetadata(BaseModel):
    """Detailed country metadata served from per-country GeoJSON files."""

    iso_a3: str
    iso_a2: str
    name: str
    name_local: str | None = None
    area_km2: float
    population: int | None = None
    capital: str | None = None


class CountryDetailResponse(BaseModel):
    """High-detail country GeoJSON Feature with full metadata."""

    type: Literal["Feature"]
    geometry: dict[str, Any]
    properties: CountryMetadata
