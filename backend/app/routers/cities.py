"""Router for /cities/{country_id}."""

from __future__ import annotations

from fastapi import APIRouter, Path

from app.models.cities import CitiesFeatureCollection
from app.services import cities_service

router = APIRouter(tags=["cities"])


@router.get(
    "/cities/{country_id}",
    response_model=CitiesFeatureCollection,
)
def get_cities(
    country_id: str = Path(
        ...,
        pattern=r"^[A-Z]{3}$",
        description="ISO 3166-1 alpha-3 code, uppercase.",
    ),
) -> CitiesFeatureCollection:
    """Return the city Point FeatureCollection for the given country."""
    return cities_service.get_cities_for_country(country_id)
