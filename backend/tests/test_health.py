"""Tests for /health."""

from __future__ import annotations

from fastapi.testclient import TestClient

from app import __version__


def test_health_returns_ok(client: TestClient) -> None:
    """/health returns 200 with the expected envelope."""
    response = client.get("/health")
    assert response.status_code == 200
    body = response.json()
    assert body == {"status": "ok", "version": __version__}


def test_health_sets_timing_header(client: TestClient) -> None:
    """The timing middleware adds X-Response-Time-ms to every response."""
    response = client.get("/health")
    assert "X-Response-Time-ms" in response.headers
