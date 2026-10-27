"""Tests for /api/v1/health endpoint."""

from fastapi.testclient import TestClient

from app.api.schemas import HealthResponse
from app.main import app


def test_v1_health_endpoint_returns_200() -> None:
    """Verify that GET /api/v1/health returns HTTP 200 and expected payload."""
    client = TestClient(app)
    response = client.get("/api/v1/health")

    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert data["service"] == "LeetForge Backend"
    assert data["version"] == "0.1.0"


def test_v1_health_response_schema() -> None:
    """Verify that GET /api/v1/health validates into HealthResponse schema."""
    client = TestClient(app)
    response = client.get("/api/v1/health")

    assert response.status_code == 200
    validated = HealthResponse.model_validate(response.json())
    assert validated.status == "healthy"


def test_openapi_schema_contains_all_v1_endpoints() -> None:
    """Verify that OpenAPI schema defines all expected v1 endpoints."""
    client = TestClient(app)
    response = client.get("/openapi.json")

    assert response.status_code == 200
    schema = response.json()
    paths = schema.get("paths", {})

    assert "/health" in paths
    assert "/api/v1/health" in paths
    assert "/api/v1/problems/{problem_id}" in paths
    assert "/api/v1/solves" in paths
    assert "/api/v1/solves/{job_id}" in paths
    assert "/api/v1/solves/{job_id}/events" in paths

