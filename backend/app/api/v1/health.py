"""Health check endpoint for v1 API."""

from fastapi import APIRouter

from app.api.schemas import HealthResponse

router = APIRouter(tags=["Health"])


@router.get("/health", response_model=HealthResponse)
async def api_health() -> HealthResponse:
    """Check API operational health status."""
    return HealthResponse(status="healthy", service="LeetForge Backend", version="0.1.0")
