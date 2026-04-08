"""
Retro Agent
===========
Runs every Friday evening (automated).
Compares the WeekBlueprint (what was planned) against reality
(what actually happened), extracts insights, and updates the
PatternDB so next Sunday's simulation is smarter.

This closes the predict → execute → LEARN loop.
"""

import logging
from datetime import datetime, timedelta
from typing import Any, AsyncGenerator

from app.agents.base_agent import BaseAgent
from app.agents.pattern_agent import PatternAgent
from app.models.agent import AgentEvent, AgentEventType, AgentName
from app.models.blueprint import BlueprintStatus
from app.services.firestore_service import FirestoreService
from app.tools.google_calendar import GoogleCalendarTool

logger = logging.getLogger(__name__)


class RetroAgent(BaseAgent):
    """
    Friday retrospective agent.
    Compares plan vs reality and feeds learnings into PatternAgent.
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
        self._pattern_agent = PatternAgent(user_id, firestore)
        super().__init__()

    @property
    def name(self) -> AgentName:
        return AgentName.RETRO

    @property
    def system_prompt(self) -> str:
        return (
            "You are APEX's Retrospective Agent. Every Friday you compare what was "
            "planned for the week against what actually happened. "
            "Your job: identify where the plan was wrong, what caused deviations, "
            "and what the user could do differently next week. "
            "Express insights as concise, actionable observations. "
            "Focus on patterns, not one-off events."
        )

    @property
    def tool_declarations(self) -> list[dict]:
        return [
            {
                "name": "get_actual_events",
                "description": "Get the events that actually occurred this week from Google Calendar.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "week_start": {"type": "string", "description": "ISO datetime of Monday"},
                    },
                    "required": ["week_start"],
                },
            },
            {
                "name": "save_retro_insights",
                "description": "Save retrospective insights to the completed blueprint.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "blueprint_id": {"type": "string"},
                        "insights":     {"type": "array", "items": {"type": "string"}},
                    },
                    "required": ["blueprint_id", "insights"],
                },
            },
        ]

    async def execute_tool(self, tool_name: str, args: dict) -> Any:
        if tool_name == "get_actual_events":
            week_start = datetime.fromisoformat(args["week_start"])
            week_end = week_start + timedelta(days=7)
            events = self._calendar.get_events(week_start, week_end)
            return [e.model_dump(mode="json") for e in events]

        if tool_name == "save_retro_insights":
            blueprint = await self._firestore.get_active_blueprint(self._user_id)
            if blueprint and blueprint.blueprint_id == args["blueprint_id"]:
                blueprint.retro_insights = args["insights"]
                blueprint.status = BlueprintStatus.COMPLETED
                await self._firestore.save_blueprint(blueprint)
            return {"saved": True, "insight_count": len(args["insights"])}

        return {"error": f"Unknown tool: {tool_name}"}

    async def run_retrospective(self) -> AsyncGenerator[AgentEvent, None]:
        """Run the full Friday retrospective pipeline."""
        blueprint = await self._firestore.get_active_blueprint(self._user_id)
        if not blueprint:
            yield AgentEvent(
                event_type=AgentEventType.RESPONSE,
                agent=self.name,
                message="No active blueprint found for this week. Nothing to retrospect.",
            )
            return

        yield AgentEvent(
            event_type=AgentEventType.THINKING,
            agent=self.name,
            message="Starting Friday retrospective...",
        )

        prompt = (
            f"Run the retrospective for the week of {blueprint.week_start.date()}.\n\n"
            f"BLUEPRINT (planned): {len(blueprint.original_events)} events, "
            f"{len(blueprint.original_tasks)} tasks, "
            f"{len(blueprint.conflicts_found)} conflicts pre-detected.\n\n"
            f"DEVIATIONS during week: {blueprint.deviations_detected}\n\n"
            f"Blueprint ID: {blueprint.blueprint_id}\n\n"
            f"1. Call get_actual_events to see what really happened.\n"
            f"2. Compare with the planned events.\n"
            f"3. Identify 3–5 insights about the gap between plan and reality.\n"
            f"4. Call save_retro_insights with your findings."
        )

        async for event in self.run(prompt):
            yield event

        # After retro is done, run PatternAgent to update learned patterns
        yield AgentEvent(
            event_type=AgentEventType.THINKING,
            agent=AgentName.PATTERN,
            message="Updating learned patterns from this week...",
        )
        await self._pattern_agent.analyse_and_update()

        yield AgentEvent(
            event_type=AgentEventType.RESPONSE,
            agent=self.name,
            message="Retrospective complete. Patterns updated. Next week's simulation will be smarter.",
        )
