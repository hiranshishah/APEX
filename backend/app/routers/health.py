"""
Health Router
=============
Simple health-check endpoints required by Cloud Run.
Cloud Run calls GET /health to verify the container is alive.
"""

from datetime import datetime
from fastapi import APIRouter

router = APIRouter(tags=["health"])


@router.get("/health")
async def health_check() -> dict:
    """Cloud Run health check — returns 200 if the service is running."""
    return {"status": "ok", "timestamp": datetime.utcnow().isoformat()}


@router.get("/")
async def root() -> dict:
    """Root endpoint — confirms APEX API is reachable."""
    return {"name": "APEX API", "version": "1.0.0", "status": "running"}
