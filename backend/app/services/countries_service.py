"""Service helpers for the /countries endpoints."""

from __future__ import annotations

import json
import logging
from typing import Any

from fastapi import HTTPException, status

from app.models.countries import (
    CountriesFeatureCollection,
    CountryDetailResponse,
    CountryFeature,
    CountryMetadata,
    CountryProperties,
)
from app.services import geo_io

logger = logging.getLogger("app.countries")


def _gdf_to_geojson_dict(gdf: Any) -> dict[str, Any]:
    """Convert a GeoDataFrame to a plain GeoJSON dict via ``to_json``."""
    return json.loads(gdf.to_json())


def get_countries_overview() -> CountriesFeatureCollection:
    """Return the simplified Europe-wide countries FeatureCollection."""
    gdf = geo_io.load_countries_simplified()
    raw = _gdf_to_geojson_dict(gdf)
    features = [
        CountryFeature(
            type="Feature",
            geometry=feat["geometry"],
            properties=CountryProperties(**feat["properties"]),
        )
        for feat in raw.get("features", [])
    ]
    return CountriesFeatureCollection(type="FeatureCollection", features=features)


def get_country_detail(iso3: str) -> CountryDetailResponse:
    """Return the high-detail single-country Feature for ``iso3``."""
    iso3_norm = iso3.upper()
    try:
        gdf = geo_io.load_country(iso3_norm)
    except geo_io.GeoFileNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "error": "country_not_found",
                "detail": f"No country with ISO-3 '{iso3_norm}'",
            },
        ) from exc

    raw = _gdf_to_geojson_dict(gdf)
    features = raw.get("features", [])
    if not features:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "error": "country_not_found",
                "detail": f"No country with ISO-3 '{iso3_norm}'",
            },
        )

    feature = features[0]
    return CountryDetailResponse(
        type="Feature",
        geometry=feature["geometry"],
        properties=CountryMetadata(**feature["properties"]),
    )
