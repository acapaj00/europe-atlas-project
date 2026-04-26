"""Tests for /countries and /countries/{country_id}."""

from __future__ import annotations

from fastapi.testclient import TestClient


def test_list_countries_returns_feature_collection(client: TestClient) -> None:
    """/countries returns a FeatureCollection of country features."""
    response = client.get("/countries")
    assert response.status_code == 200
    body = response.json()
    assert body["type"] == "FeatureCollection"
    iso_codes = {feat["properties"]["iso_a3"] for feat in body["features"]}
    assert {"FRA", "DEU"} <= iso_codes


def test_country_detail_known_iso(client: TestClient) -> None:
    """/countries/{iso} returns the high-detail Feature for a known country."""
    response = client.get("/countries/FRA")
    assert response.status_code == 200
    body = response.json()
    assert body["type"] == "Feature"
    assert body["properties"]["iso_a3"] == "FRA"
    assert body["properties"]["capital"] == "Paris"


def test_country_detail_missing_iso_returns_404(client: TestClient) -> None:
    """/countries/{iso} returns 404 with the canonical envelope when missing."""
    response = client.get("/countries/XYZ")
    assert response.status_code == 404
    body = response.json()
    assert body == {
        "error": "country_not_found",
        "detail": "No country with ISO-3 'XYZ'",
    }


def test_country_detail_bad_format_returns_422(client: TestClient) -> None:
    """Lowercase or non-3-letter ISO codes fail path validation with 422."""
    response = client.get("/countries/fr")
    assert response.status_code == 422
    body = response.json()
    assert body["error"] == "validation_error"
