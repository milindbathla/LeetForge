"""Tests for FastAPI application health and startup (Test Group A)."""

import os
from unittest.mock import patch

from fastapi.testclient import TestClient

from app.config import get_settings
from app.main import HealthResponse, app, create_app


def test_health_endpoint_returns_200() -> None:
    """Verify that GET /health returns HTTP 200 and expected payload."""
    client = TestClient(app)
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {
        "status": "healthy",
        "service": "LeetForge Backend",
    }


def test_health_response_conforms_to_schema() -> None:
    """Verify that GET /health response parses cleanly into HealthResponse schema."""
    client = TestClient(app)
    response = client.get("/health")

    assert response.status_code == 200
    validated = HealthResponse.model_validate(response.json())
    assert validated.status == "healthy"
    assert validated.service == "LeetForge Backend"


def test_application_operates_without_gemini_credentials() -> None:
    """Verify that the FastAPI application initializes and responds without Gemini credentials."""
    get_settings.cache_clear()
    with patch.dict(os.environ, {}, clear=True):
        fresh_app = create_app()
        client = TestClient(fresh_app)
        response = client.get("/health")

        assert response.status_code == 200
        assert response.json()["status"] == "healthy"
    get_settings.cache_clear()
