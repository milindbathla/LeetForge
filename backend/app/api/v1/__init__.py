"""API v1 router aggregator."""

from fastapi import APIRouter

from app.api.v1.health import router as health_router
from app.api.v1.problems import router as problems_router
from app.api.v1.solves import router as solves_router

v1_router = APIRouter(prefix="/api/v1")
v1_router.include_router(health_router)
v1_router.include_router(problems_router)
v1_router.include_router(solves_router)

__all__ = ["v1_router"]
