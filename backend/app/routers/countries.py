"""Routers for /countries and /countries/{country_id}."""

from __future__ import annotations

from fastapi import APIRouter, Path

from app.models.countries import (
    CountriesFeatureCollection,
    CountryDetailResponse,
)
from app.services import countries_service

router = APIRouter(tags=["countries"])


@router.get("/countries", response_model=CountriesFeatureCollection)
def list_countries() -> CountriesFeatureCollection:
    """Return the simplified Europe-wide country borders FeatureCollection."""
    return countries_service.get_countries_overview()


@router.get(
    "/countries/{country_id}",
    response_model=CountryDetailResponse,
)
def get_country(
    country_id: str = Path(
        ...,
        pattern=r"^[A-Z]{3}$",
        description="ISO 3166-1 alpha-3 code, uppercase.",
    ),
) -> CountryDetailResponse:
    """Return the high-detail Feature for the requested ISO-3 country code."""
    return countries_service.get_country_detail(country_id)
