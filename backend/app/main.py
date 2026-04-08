"""
APEX — Main Application Entry Point
=====================================
FastAPI app with:
  - CORS for frontend
  - All routers registered
  - APScheduler for automated SimWeek + Proactive Monitor
  - Lifespan context for clean startup/shutdown
"""

import logging
from contextlib import asynccontextmanager

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.routers import auth, chat, health, schedule, simulation, tasks
from app.utils.logger import setup_logging

logger = logging.getLogger(__name__)

# Global scheduler instance
scheduler = AsyncIOScheduler()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Application lifespan — runs on startup and shutdown.
    Starts the APScheduler for background jobs.
    """
    settings = get_settings()
    setup_logging(debug=settings.debug)

    # Start background scheduler
    scheduler.start()
    logger.info("APScheduler started")

    # Register automated SimWeek (every Sunday 10 PM UTC)
    scheduler.add_job(
        _run_automated_simweek,
        trigger="cron",
        day_of_week=settings.simulation_cron_day,
        hour=settings.simulation_cron_hour,
        id="simweek_auto",
        replace_existing=True,
    )
    logger.info("SimWeek cron registered: %s at %s:00 UTC",
                settings.simulation_cron_day, settings.simulation_cron_hour)

    yield  # Application runs here

    # Clean shutdown
    scheduler.shutdown(wait=False)
    logger.info("APScheduler stopped")


def create_app() -> FastAPI:
    """Factory function — creates and configures the FastAPI application."""
    settings = get_settings()

    app = FastAPI(
        title="APEX — Autonomous Predictive EXecutive",
        description=(
            "AI-powered personal assistant that predicts, executes, and learns. "
            "Combines real-time agent coordination (NEXUS) with weekly simulation (SimWeek)."
        ),
        version="1.0.0",
        lifespan=lifespan,
        docs_url="/docs",
        redoc_url="/redoc",
    )

    # ── CORS ────────────────────────────────────────────────────
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.allowed_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # ── Routers ─────────────────────────────────────────────────
    app.include_router(health.router)
    app.include_router(auth.router)
    app.include_router(chat.router)
    app.include_router(simulation.router)
    app.include_router(tasks.router)
    app.include_router(schedule.router)

    return app


async def _run_automated_simweek() -> None:
    """
    Automated Sunday SimWeek trigger.
    Runs for all users who have active tokens in Firestore.
    In a production system, you'd iterate over all users.
    Kept minimal here for clarity.
    """
    logger.info("Automated SimWeek triggered")
    # Production: query all users and run sim for each


# Create the app instance (used by uvicorn)
app = create_app()


if __name__ == "__main__":
    import uvicorn
    import os

    port = int(os.environ.get("PORT", 8000))  # Cloud Run injects PORT
    uvicorn.run("app.main:app", host="0.0.0.0", port=port, reload=False)
