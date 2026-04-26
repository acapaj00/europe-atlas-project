"""Service helpers for the /cities endpoint."""

from __future__ import annotations

import json
import logging
from typing import Any

from fastapi import HTTPException, status

from app.models.cities import (
    CitiesFeatureCollection,
    CityFeature,
    CityProperties,
)
from app.services import geo_io

logger = logging.getLogger("app.cities")


def _gdf_to_geojson_dict(gdf: Any) -> dict[str, Any]:
    return json.loads(gdf.to_json())


def get_cities_for_country(iso3: str) -> CitiesFeatureCollection:
    """Return the FeatureCollection of cities for ``iso3``."""
    iso3_norm = iso3.upper()
    try:
        gdf = geo_io.load_cities(iso3_norm)
    except geo_io.GeoFileNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "error": "cities_not_found",
                "detail": f"No cities file for ISO-3 '{iso3_norm}'",
            },
        ) from exc

    raw = _gdf_to_geojson_dict(gdf)
    features = [
        CityFeature(
            type="Feature",
            geometry=feat["geometry"],
            properties=CityProperties(**feat["properties"]),
        )
        for feat in raw.get("features", [])
    ]
    return CitiesFeatureCollection(type="FeatureCollection", features=features)
