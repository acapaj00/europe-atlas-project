"""Tests for /layers/{layer_name}."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient


def test_layer_returns_feature_collection_with_metadata(
    client: TestClient,
) -> None:
    """A valid bbox + zoom returns a FeatureCollection with full metadata."""
    response = client.get(
        "/layers/vegetation",
        params={"bbox": "2.0,48.5,2.7,49.1", "zoom": 8},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["type"] == "FeatureCollection"
    metadata = body["metadata"]
    assert metadata["layer"] == "vegetation"
    assert metadata["zoom"] == 8
    assert metadata["bbox"] == [2.0, 48.5, 2.7, 49.1]
    assert metadata["simplified_tolerance"] == 0.01
    assert metadata["feature_count"] == len(body["features"])


def test_layer_unknown_name_returns_422(client: TestClient) -> None:
    """Unknown layer enum values are rejected by FastAPI as validation errors."""
    response = client.get(
        "/layers/unknown",
        params={"bbox": "2.0,48.5,2.7,49.1", "zoom": 8},
    )
    assert response.status_code == 422
    assert response.json()["error"] == "validation_error"


def test_layer_invalid_bbox_format_returns_422(client: TestClient) -> None:
    """A malformed bbox string yields the canonical invalid_bbox envelope."""
    response = client.get(
        "/layers/vegetation",
        params={"bbox": "not-a-bbox", "zoom": 8},
    )
    assert response.status_code == 422
    assert response.json()["error"] == "invalid_bbox"


def test_layer_swapped_bbox_returns_422(client: TestClient) -> None:
    """minLon >= maxLon must be rejected with invalid_bbox."""
    response = client.get(
        "/layers/vegetation",
        params={"bbox": "5.0,48.5,2.0,49.1", "zoom": 8},
    )
    assert response.status_code == 422
    assert response.json()["error"] == "invalid_bbox"


def test_layer_zoom_out_of_range_returns_422(client: TestClient) -> None:
    """zoom outside [0, 18] is rejected by FastAPI's Query(ge=0, le=18) validator.

    The global RequestValidationError handler normalizes the failure to the
    canonical ``validation_error`` envelope (per REVIEW.md M-1 resolution).
    """
    response = client.get(
        "/layers/vegetation",
        params={"bbox": "2.0,48.5,2.7,49.1", "zoom": 99},
    )
    assert response.status_code == 422
    assert response.json()["error"] == "validation_error"


def test_layer_zoom_band_tolerances(client: TestClient) -> None:
    """The simplified_tolerance metadata follows the §6 zoom-band table."""
    cases = {
        2: 0.20,
        4: 0.08,
        6: 0.03,
        9: 0.01,
        11: 0.005,
        12: 0.002,
        15: 0.0005,
    }
    for zoom, expected in cases.items():
        response = client.get(
            "/layers/terrain",
            params={"bbox": "-10.0,35.0,30.0,60.0", "zoom": zoom},
        )
        assert response.status_code == 200, response.text
        assert response.json()["metadata"]["simplified_tolerance"] == expected


def test_layer_clip_excludes_features_outside_bbox(client: TestClient) -> None:
    """Clipping should drop features wholly outside the requested bbox."""
    response = client.get(
        "/layers/vegetation",
        params={"bbox": "2.0,48.5,2.7,49.1", "zoom": 8},
    )
    assert response.status_code == 200
    body = response.json()
    # Only the Paris-area sample feature should remain; the Finland sample is
    # outside the bbox.
    assert body["metadata"]["feature_count"] == 1


def test_layer_payload_too_large_returns_422(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Twice-oversized payload after the retry-once doubling raises 422."""
    from app.services import layers_service

    # Force the size check to always exceed the limit so both attempts fail.
    monkeypatch.setattr(
        layers_service,
        "_serialized_size",
        lambda _: layers_service.PAYLOAD_LIMIT_BYTES + 1,
    )

    response = client.get(
        "/layers/vegetation",
        params={"bbox": "2.0,48.5,2.7,49.1", "zoom": 8},
    )
    assert response.status_code == 422
    assert response.json()["error"] == "payload_too_large"


def test_layer_payload_recovers_on_retry(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    """If the retry-once shrinks the payload below the cap the request succeeds."""
    from app.services import layers_service

    cap = layers_service.PAYLOAD_LIMIT_BYTES
    sizes = iter([cap + 1, cap - 1])

    def _fake_size(_payload: object) -> int:
        return next(sizes)

    monkeypatch.setattr(layers_service, "_serialized_size", _fake_size)

    response = client.get(
        "/layers/vegetation",
        params={"bbox": "2.0,48.5,2.7,49.1", "zoom": 8},
    )
    assert response.status_code == 200
    # Retry doubles the tolerance from 0.01 (zoom=8) to 0.02.
    assert response.json()["metadata"]["simplified_tolerance"] == 0.02
