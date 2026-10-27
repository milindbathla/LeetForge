"""FastAPI application entrypoint and core endpoints."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from app.api.v1 import v1_router
from app.config import get_settings


class HealthResponse(BaseModel):
    """Schema for service health status."""

    status: str = Field(default="healthy", description="Health status indicator.")
    service: str = Field(default="LeetForge Backend", description="Service name.")


def create_app() -> FastAPI:
    """Application factory for LeetForge backend."""
    settings = get_settings()

    app = FastAPI(
        title="LeetForge Backend",
        version="0.1.0",
        description="Agentic AI-powered algorithmic problem-solving platform backend.",
        docs_url="/docs" if settings.app_env != "production" else None,
        redoc_url="/redoc" if settings.app_env != "production" else None,
    )

    # CORS configuration for local frontend development
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Root health endpoint
    @app.get("/health", response_model=HealthResponse, tags=["Health"])
    async def health_check() -> HealthResponse:
        """Health check endpoint.

        Returns service operational status without requiring active Gemini credentials.
        """
        return HealthResponse(status="healthy", service="LeetForge Backend")

    # Mount API v1 router
    app.include_router(v1_router)

    return app


app = create_app()
