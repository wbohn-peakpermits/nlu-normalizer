"""Tests for FastAPI routes."""

from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient

from src.nlu import __version__
from src.nlu.api import app
from src.nlu.models import Confidence, NormalizationResult


@pytest.fixture
def client():
    """Create test client with mocked normalizer."""
    with TestClient(app) as client:
        yield client


class TestHealthEndpoint:
    """Tests for /health endpoint."""

    def test_health_returns_ok(self, client):
        response = client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert data["version"] == __version__


class TestNormalizeEndpoint:
    """Tests for /normalize endpoint."""

    def test_normalize_single_term(self, client):
        response = client.post(
            "/normalize",
            json={"terms": ["Tesla Powerwall 3"], "dry_run": True},
        )

        assert response.status_code == 200
        data = response.json()
        assert len(data["results"]) == 1
        assert data["results"][0]["raw"] == "Tesla Powerwall 3"
        assert data["results"][0]["canonical"] == "Tesla Powerwall 3"
        assert data["results"][0]["confidence"] == "high"

    def test_normalize_batch(self, client):
        response = client.post(
            "/normalize",
            json={
                "terms": ["PW3", "IQ8+", "Unknown Thing"],
                "dry_run": True,
            },
        )

        assert response.status_code == 200
        data = response.json()
        assert len(data["results"]) == 3
        # Known aliases
        assert data["results"][0]["canonical"] == "Tesla Powerwall 3"
        assert data["results"][1]["canonical"] == "Enphase IQ8+"
        # Unknown
        assert data["results"][2]["canonical"] is None

    def test_normalize_with_category(self, client):
        response = client.post(
            "/normalize",
            json={
                "terms": ["QCells 430"],
                "category": "module",
                "dry_run": True,
            },
        )

        assert response.status_code == 200
        data = response.json()
        assert len(data["results"]) == 1

    def test_normalize_empty_terms_rejected(self, client):
        response = client.post(
            "/normalize",
            json={"terms": []},
        )

        assert response.status_code == 422  # Validation error

    def test_normalize_missing_terms_rejected(self, client):
        response = client.post(
            "/normalize",
            json={"category": "inverter"},
        )

        assert response.status_code == 422


class TestDenormalizeEndpoint:
    """Tests for /denormalize endpoint."""

    def test_denormalize_dry_run(self, client):
        response = client.post(
            "/denormalize",
            json={
                "canonical_term": "Tesla Powerwall 3",
                "site_id": "sce",
                "dry_run": True,
            },
        )

        assert response.status_code == 200
        data = response.json()
        # Dry run returns canonical term unchanged
        assert data["site_term"] == "Tesla Powerwall 3"
        assert data["cached"] is False

    def test_denormalize_missing_fields(self, client):
        response = client.post(
            "/denormalize",
            json={"canonical_term": "Tesla Powerwall 3"},
        )

        assert response.status_code == 422


class TestCacheEndpoints:
    """Tests for cache management endpoints."""

    def test_cache_stats(self, client):
        # Make some requests to populate stats
        client.post("/normalize", json={"terms": ["PW3"], "dry_run": True})
        client.post("/normalize", json={"terms": ["PW3"], "dry_run": True})

        response = client.get("/cache/stats")
        assert response.status_code == 200
        data = response.json()
        assert "normalize" in data
        assert "denormalize" in data
        assert "hits" in data["normalize"]
        assert "misses" in data["normalize"]
        assert "hit_rate" in data["normalize"]

    def test_cache_clear(self, client):
        # Populate cache
        client.post("/normalize", json={"terms": ["PW3"], "dry_run": True})

        # Clear cache
        response = client.post("/cache/clear")
        assert response.status_code == 200
        assert response.json()["message"] == "Cache cleared"

        # Stats should be reset
        stats = client.get("/cache/stats").json()
        assert stats["normalize"]["hits"] == 0
        assert stats["normalize"]["misses"] == 0


class TestErrorHandling:
    """Tests for error handling."""

    def test_invalid_json(self, client):
        response = client.post(
            "/normalize",
            content="not json",
            headers={"Content-Type": "application/json"},
        )
        assert response.status_code == 422

    def test_wrong_method(self, client):
        response = client.get("/normalize")
        assert response.status_code == 405
