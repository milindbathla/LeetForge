"""FastAPI application entrypoint and core endpoints."""

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from app.api.jobs import get_job_manager
from app.api.v1 import v1_router
from app.config import Settings, get_settings


class HealthResponse(BaseModel):
    """Schema for service health status."""

    status: str = Field(default="healthy", description="Health status indicator.")
    service: str = Field(default="LeetForge Backend", description="Service name.")


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Application lifecycle manager coordinating startup recovery and shutdown cleanup."""
    # Startup: Initialize repository and safely recover interrupted jobs
    manager = get_job_manager()
    manager.initialize()
    yield
    # Shutdown: Gracefully wait for active solve jobs and mark unfinished jobs as interrupted
    manager.shutdown(timeout=5.0)


def create_app(custom_settings: Settings | None = None) -> FastAPI:
    """Application factory for LeetForge backend."""
    settings = custom_settings or get_settings()

    app = FastAPI(
        title="LeetForge Backend",
        version="0.1.0",
        description="Agentic AI-powered algorithmic problem-solving platform backend.",
        docs_url="/docs" if settings.app_env != "production" else None,
        redoc_url="/redoc" if settings.app_env != "production" else None,
        lifespan=lifespan,
    )

    # Determine allowed origins for CORS
    allowed_origins = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ]
    if settings.frontend_origins.strip():
        configured = [
            origin.strip()
            for origin in settings.frontend_origins.split(",")
            if origin.strip()
        ]
        allowed_origins.extend(configured)
    elif settings.app_env != "production":
        allowed_origins = ["*"]
    else:
        # Default production fallback for Vercel deployment
        allowed_origins = [
            "https://leet-forge.vercel.app",
            "https://leetforge.vercel.app",
        ]

    # CORS configuration
    app.add_middleware(
        CORSMiddleware,
        allow_origins=allowed_origins if allowed_origins else ["*"],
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
