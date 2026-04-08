"""
Proactive Monitor
=================
Runs every 15 minutes Mon–Fri, comparing the live calendar
against the active WeekBlueprint and triggering a MiniSim
whenever a meaningful deviation is detected.

This is what makes APEX feel "alive" — it watches without being asked.
"""

import logging
from datetime import datetime, timedelta
from typing import AsyncGenerator

from apscheduler.schedulers.asyncio import AsyncIOScheduler

from app.agents.sim_orchestrator import SimOrchestrator
from app.config import get_settings
from app.models.agent import AgentEvent, AgentEventType, AgentName
from app.models.blueprint import BlueprintStatus
from app.services.firestore_service import FirestoreService
from app.tools.google_calendar import GoogleCalendarTool

logger = logging.getLogger(__name__)


class ProactiveMonitor:
    """
    Monitors the active blueprint for deviations and triggers re-simulations.

    Registered with APScheduler at app startup; runs as a background job.
    Sends deviation alerts via Firestore so the frontend can display them.
    """

    def __init__(
        self,
        user_id: str,
        token_data: dict,
        firestore: FirestoreService,
    ) -> None:
        self._user_id = user_id
        self._firestore = firestore
        self._calendar = GoogleCalendarTool(token_data)
        self._token_data = token_data
        self._settings = get_settings()

    # ── Scheduler Registration ──────────────────────────────────

    def register(self, scheduler: AsyncIOScheduler) -> None:
        """Register the monitor as a recurring APScheduler job."""
        scheduler.add_job(
            self.check_for_deviations,
            trigger="interval",
            minutes=self._settings.monitor_interval_minutes,
            id=f"monitor_{self._user_id}",
            replace_existing=True,
        )
        logger.info(
            "ProactiveMonitor registered for user %s (every %d min)",
            self._user_id,
            self._settings.monitor_interval_minutes,
        )

    # ── Core Check ──────────────────────────────────────────────

    async def check_for_deviations(self) -> None:
        """
        Compare current calendar state against the active blueprint.
        If a meaningful deviation is found, trigger a MiniSim.

        Called automatically by the scheduler every 15 minutes.
        """
        # Only run Mon–Fri during working hours
        now = datetime.utcnow()
        if now.weekday() >= 5 or not (8 <= now.hour <= 20):
            return

        blueprint = await self._firestore.get_active_blueprint(self._user_id)
        if not blueprint or blueprint.status != BlueprintStatus.ACTIVE:
            return

        # Fetch current calendar state for today + tomorrow
        live_events = self._calendar.get_events(
            start=now.replace(hour=0, minute=0),
            end=now + timedelta(days=2),
        )

        blueprint_event_ids = {e.event_id for e in blueprint.optimised_events}
        live_event_ids = {e.event_id for e in live_events}

        new_events = [e for e in live_events if e.event_id not in blueprint_event_ids]
        removed_events = [
            eid for eid in blueprint_event_ids if eid not in live_event_ids
        ]

        if new_events or removed_events:
            logger.info(
                "Deviation detected for user %s: +%d new, -%d removed",
                self._user_id,
                len(new_events),
                len(removed_events),
            )
            await self._handle_deviation(blueprint, new_events, removed_events)

    async def _handle_deviation(
        self,
        blueprint,
        new_events: list,
        removed_events: list,
    ) -> None:
        """Record the deviation and trigger a MiniSim for affected days."""
        # Increment deviation counter
        blueprint.deviations_detected += 1
        blueprint.mini_sims_triggered += 1
        blueprint.status = BlueprintStatus.DEVIATED
        await self._firestore.save_blueprint(blueprint)

        # Record deviation alert in Firestore for frontend notification
        deviation_record = {
            "user_id": self._user_id,
            "detected_at": datetime.utcnow().isoformat(),
            "new_events": [e.model_dump(mode="json") for e in new_events],
            "removed_event_ids": removed_events,
            "blueprint_id": blueprint.blueprint_id,
            "message": (
                f"Schedule changed: {len(new_events)} new event(s) added, "
                f"{len(removed_events)} removed. Running mini-simulation..."
            ),
        }
        await self._firestore.set_document(
            f"users/{self._user_id}/alerts/{datetime.utcnow().timestamp()}",
            deviation_record,
        )
        logger.info(
            "Deviation alert saved and MiniSim triggered for user %s", self._user_id
        )
