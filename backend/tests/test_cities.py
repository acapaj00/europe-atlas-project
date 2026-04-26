"""Tests for /cities/{country_id}."""

from __future__ import annotations

from fastapi.testclient import TestClient


def test_cities_known_iso(client: TestClient) -> None:
    """/cities/{iso} returns the FeatureCollection of cities for the country."""
    response = client.get("/cities/FRA")
    assert response.status_code == 200
    body = response.json()
    assert body["type"] == "FeatureCollection"
    assert len(body["features"]) == 1
    feature = body["features"][0]
    assert feature["properties"]["city_id"] == "fra-paris"
    assert feature["properties"]["is_capital"] is True


def test_cities_missing_iso_returns_404(client: TestClient) -> None:
    """An ISO with no cities file returns the canonical 404 envelope."""
    response = client.get("/cities/XYZ")
    assert response.status_code == 404
    body = response.json()
    assert body["error"] == "cities_not_found"
    assert "XYZ" in (body.get("detail") or "")


def test_cities_bad_iso_format_returns_422(client: TestClient) -> None:
    """A non-conforming ISO path param fails validation with 422."""
    response = client.get("/cities/fr")
    assert response.status_code == 422
    assert response.json()["error"] == "validation_error"
