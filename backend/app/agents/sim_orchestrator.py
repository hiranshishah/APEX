"""
Simulation Orchestrator
=======================
The heart of SimWeek — coordinates the full week simulation pipeline.

Pipeline:
  1. PatternAgent   -> load learned patterns from history
  2. Fetch data     -> calendar events, pending tasks, weather, travel times
  3. ConflictDetector -> find all problems in the week
  4. ResolutionAgent  -> propose fixes for each problem
  5. Store WeekBlueprint in Firestore -> NEXUS monitors against it all week
"""

import json
import logging
import re
from datetime import datetime, timedelta
from typing import AsyncGenerator

from app.agents.conflict_detector import ConflictDetector
from app.agents.resolution_agent import ResolutionAgent
from app.models.agent import AgentEvent, AgentEventType, AgentName
from app.models.blueprint import WeekBlueprint, BlueprintStatus, ProposedFix
from app.models.schedule import ScheduleConflict
from app.services.firestore_service import FirestoreService
from app.tools.google_calendar import GoogleCalendarTool
from app.tools.travel_time import TravelTimeTool
from app.tools.weather_tool import WeatherTool

logger = logging.getLogger(__name__)


class SimOrchestrator:
    """
    Orchestrates the Sunday simulation pipeline.
    Not a BaseAgent subclass — it coordinates multiple agents.
    """

    def __init__(
        self,
        user_id: str,
        token_data: dict,
        firestore: FirestoreService,
        user_home_address: str = "",
    ) -> None:
        self._user_id = user_id
        self._firestore = firestore
        self._home_address = user_home_address
        self._calendar = GoogleCalendarTool(token_data)
        self._weather = WeatherTool()
        self._travel = TravelTimeTool()
        self._conflict_detector = ConflictDetector()
        self._resolution_agent = ResolutionAgent(user_id, firestore)

    async def run_simulation(
        self,
        week_start: datetime | None = None,
        user_lat: float = 0.0,
        user_lon: float = 0.0,
    ) -> AsyncGenerator[AgentEvent, None]:
        if week_start is None:
            today = datetime.utcnow()
            days_until_monday = (7 - today.weekday()) % 7
            week_start = (today + timedelta(days=days_until_monday)).replace(
                hour=0, minute=0, second=0, microsecond=0
            )

        week_end = week_start + timedelta(days=7)

        yield AgentEvent(
            event_type=AgentEventType.THINKING,
            agent=AgentName.SIM,
            message=f"Starting simulation for week of {week_start.date()}...",
        )

        # Step 1: Create blueprint skeleton
        blueprint = WeekBlueprint(
            user_id=self._user_id,
            week_start=week_start,
            week_end=week_end,
            status=BlueprintStatus.SIMULATING,
        )
        await self._firestore.save_blueprint(blueprint)

        # Step 2: Load patterns
        yield AgentEvent(
            event_type=AgentEventType.TOOL_CALL,
            agent=AgentName.SIM,
            message="Loading learned patterns...",
            tool_name="get_patterns",
        )
        patterns = await self._firestore.get_patterns(self._user_id)
        blueprint.patterns_applied = patterns

        # Step 3: Fetch calendar events
        yield AgentEvent(
            event_type=AgentEventType.TOOL_CALL,
            agent=AgentName.SIM,
            message="Fetching calendar events...",
            tool_name="google_calendar",
        )
        schedule = self._calendar.get_week_events(week_start)
        blueprint.original_events = schedule.events

        # Step 4: Fetch tasks due this week
        yield AgentEvent(
            event_type=AgentEventType.TOOL_CALL,
            agent=AgentName.SIM,
            message="Loading pending tasks...",
            tool_name="get_tasks",
        )
        all_tasks = await self._firestore.get_tasks(self._user_id, status="pending")
        week_tasks = [
            t for t in all_tasks
            if t.due_date and week_start <= t.due_date <= week_end
        ]
        blueprint.original_tasks = week_tasks

        # Step 5: Get weather forecast
        yield AgentEvent(
            event_type=AgentEventType.TOOL_CALL,
            agent=AgentName.SIM,
            message="Fetching weather forecast...",
            tool_name="open_meteo",
        )
        weather_forecast: list[dict] = []
        if user_lat and user_lon:
            weather_forecast = await self._weather.get_week_forecast(user_lat, user_lon)
        weather_summary = WeatherTool.summarise_for_agent(weather_forecast)

        # Step 6: Calculate travel times for in-person events
        travel_times: dict[str, int] = {}
        if self._home_address:
            for event in schedule.events:
                if event.location and event.location not in travel_times:
                    yield AgentEvent(
                        event_type=AgentEventType.TOOL_CALL,
                        agent=AgentName.SIM,
                        message=f"Calculating travel time to {event.location}...",
                        tool_name="osrm_travel",
                    )
                    minutes = await self._travel.get_travel_minutes(
                        self._home_address, event.location
                    )
                    if minutes:
                        travel_times[event.location] = minutes

        # Step 7: Detect conflicts (DO NOT yield raw conflict JSON to user)
        yield AgentEvent(
            event_type=AgentEventType.THINKING,
            agent=AgentName.CONFLICT,
            message="Scanning for conflicts and risks...",
        )
        conflict_prompt = self._conflict_detector.build_analysis_prompt(
            schedule=schedule,
            tasks=week_tasks,
            patterns=patterns,
            weather_summary=weather_summary,
            travel_times=travel_times,
        )
        raw_conflicts: list[dict] = []
        async for event in self._conflict_detector.run(conflict_prompt):
            # Only yield non-RESPONSE events (thinking, tool calls)
            # The RESPONSE contains raw JSON — we parse it internally
            if event.event_type == AgentEventType.RESPONSE:
                raw_conflicts = self._parse_conflicts_from_text(event.message)
            else:
                yield event

        conflicts: list[ScheduleConflict] = []
        for c in raw_conflicts:
            try:
                conflicts.append(ScheduleConflict(
                    description=c.get("description", ""),
                    severity=c.get("severity", "medium"),
                    affected_events=c.get("affected_events", []),
                    suggested_fix=c.get("suggested_fix"),
                ))
            except Exception as exc:
                logger.warning("Skipping invalid conflict: %s", exc)

        blueprint.conflicts_found = conflicts

        yield AgentEvent(
            event_type=AgentEventType.TOOL_RESULT,
            agent=AgentName.SIM,
            message=f"Found {len(conflicts)} conflict(s)",
        )

        # Step 8: Propose resolutions
        proposed_fixes: list[ProposedFix] = []
        if conflicts:
            yield AgentEvent(
                event_type=AgentEventType.THINKING,
                agent=AgentName.RESOLUTION,
                message="Proposing fixes...",
            )
            resolution_prompt = self._resolution_agent.build_resolution_prompt(
                conflicts=conflicts,
                free_blocks=schedule.free_blocks,
            )
            async for event in self._resolution_agent.run(resolution_prompt):
                # Don't yield raw resolution JSON either
                if event.event_type != AgentEventType.RESPONSE:
                    yield event

        blueprint.proposed_fixes = proposed_fixes

        # Step 9: Finalise blueprint
        blueprint.status = BlueprintStatus.ACTIVE
        blueprint.optimised_events = schedule.events
        await self._firestore.save_blueprint(blueprint)

        # Build a nice human-readable summary
        num_events = len(schedule.events)
        num_tasks = len(week_tasks)
        num_conflicts = len(conflicts)
        num_fixes = len(proposed_fixes)

        summary = f"**SimWeek Complete!** \U0001f3af\n\n"
        summary += f"\U0001f4c5 **{num_events}** events scheduled\n"
        summary += f"\u2705 **{num_tasks}** tasks due this week\n"
        summary += f"\u26a0\ufe0f **{num_conflicts}** conflict(s) detected\n"
        summary += f"\U0001f527 **{num_fixes}** fix(es) proposed\n"

        if num_conflicts > 0:
            summary += "\n**Conflicts found:**\n"
            for i, c in enumerate(conflicts, 1):
                icon = "\U0001f534" if c.severity == "high" else "\U0001f7e1" if c.severity == "medium" else "\U0001f7e2"
                summary += f"{icon} {i}. {c.description}\n"
                if c.suggested_fix:
                    summary += f"   \u2192 Fix: {c.suggested_fix}\n"

        summary += "\nYour blueprint is now **active** \u2014 APEX will monitor for deviations throughout the week."

        yield AgentEvent(
            event_type=AgentEventType.RESPONSE,
            agent=AgentName.SIM,
            message=summary,
        )

    @staticmethod
    def _parse_conflicts_from_text(text: str) -> list[dict]:
        """Extract JSON conflict list from Gemini's response text."""
        match = re.search(r"\[.*?\]", text, re.DOTALL)
        if match:
            try:
                return json.loads(match.group())
            except json.JSONDecodeError:
                pass
        logger.warning("Could not parse conflicts from agent response")
        return []
