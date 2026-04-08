"""
Conflict Detector
=================
Analyses a week's schedule (events + tasks + patterns + weather)
and identifies problems before they happen.

Types of conflicts it finds:
  - Back-to-back meetings with no break
  - No prep time before important external meetings
  - Deadline day overloaded with meetings
  - Travel time not accounted for
  - Bad weather affecting in-person events
"""

from typing import Any

from app.agents.base_agent import BaseAgent
from app.models.agent import AgentName
from app.models.blueprint import PatternInsight
from app.models.schedule import WeekSchedule
from app.models.task import Task


class ConflictDetector(BaseAgent):
    """
    Stateless agent — receives schedule data and returns conflicts.
    No external tools needed; Gemini reasons over the provided data.
    """

    def __init__(self) -> None:
        super().__init__()

    @property
    def name(self) -> AgentName:
        return AgentName.CONFLICT

    @property
    def system_prompt(self) -> str:
        return (
            "You are APEX's Conflict Detector. Given a week's calendar events, tasks, "
            "deadlines, travel times, and weather forecast, identify every scheduling "
            "problem or risk. For each conflict, provide: a clear description, "
            "severity (low/medium/high), and which events are affected. "
            "Be thorough — look for back-to-back meetings, missing prep time, "
            "deadline clashes, travel time gaps, and weather risks for in-person events."
        )

    @property
    def tool_declarations(self) -> list[dict]:
        # No external tools — Gemini reasons over data passed in context
        return []

    async def execute_tool(self, tool_name: str, args: dict) -> Any:
        return {"error": "No tools available for ConflictDetector"}

    def build_analysis_prompt(
        self,
        schedule: WeekSchedule,
        tasks: list[Task],
        patterns: list[PatternInsight],
        weather_summary: str,
        travel_times: dict[str, int],
    ) -> str:
        """Build the analysis prompt from structured data."""
        events_text = "\n".join(
            f"  - {e.title} | {e.start.strftime('%a %H:%M')}–{e.end.strftime('%H:%M')}"
            f"{' @ ' + e.location if e.location else ''}"
            f" ({e.duration_minutes} min)"
            for e in schedule.events
        )

        tasks_text = "\n".join(
            f"  - [{t.priority.upper()}] {t.title}"
            f"{' due ' + str(t.due_date.date()) if t.due_date else ''}"
            for t in tasks
            if t.status in ("pending", "in_progress")
        )

        patterns_text = "\n".join(
            f"  - {p.description} (confidence: {p.confidence:.0%})"
            for p in patterns
        )

        travel_text = "\n".join(
            f"  - {loc}: {mins} min drive"
            for loc, mins in travel_times.items()
        )

        return (
            f"Analyse this week ({schedule.week_start.date()} to {schedule.week_end.date()}) "
            f"for conflicts and risks.\n\n"
            f"CALENDAR EVENTS:\n{events_text or 'None'}\n\n"
            f"PENDING TASKS:\n{tasks_text or 'None'}\n\n"
            f"KNOWN USER PATTERNS:\n{patterns_text or 'None'}\n\n"
            f"WEATHER FORECAST:\n{weather_summary}\n\n"
            f"TRAVEL TIMES FROM HOME:\n{travel_text or 'None'}\n\n"
            f"List all conflicts in JSON format with fields: "
            f"description, severity, affected_events, suggested_fix."
        )
