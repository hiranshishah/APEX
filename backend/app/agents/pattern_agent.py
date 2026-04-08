"""
Pattern Agent
=============
Learns behavioural patterns from historical blueprints and
provides them as context to the SimOrchestrator each week.

Examples of patterns it learns:
  - "User consistently overbooks Wednesdays"
  - "Deep work tasks scheduled before 10 AM are rarely completed"
  - "User needs 30 min prep time before any external meeting"
"""

import logging
from typing import Any

from app.agents.base_agent import BaseAgent
from app.models.agent import AgentName
from app.models.blueprint import PatternInsight
from app.services.firestore_service import FirestoreService

logger = logging.getLogger(__name__)


class PatternAgent(BaseAgent):
    """
    Analyses past week blueprints to learn the user's working patterns.
    Runs as part of the RetroAgent on Fridays, and is queried by
    SimOrchestrator every Sunday before running the new simulation.
    """

    def __init__(self, user_id: str, firestore: FirestoreService) -> None:
        self._user_id = user_id
        self._firestore = firestore
        super().__init__()

    @property
    def name(self) -> AgentName:
        return AgentName.PATTERN

    @property
    def system_prompt(self) -> str:
        return (
            "You are APEX's Pattern Agent. You analyse historical data to identify "
            "recurring behavioural patterns in how the user works. "
            "Look for: days with consistent overload, times when tasks are left undone, "
            "types of meetings that always run long, gaps between plan and reality. "
            "Express each pattern as a concise, actionable insight with a confidence score (0–1). "
            "Patterns should help the SimOrchestrator make better predictions."
        )

    @property
    def tool_declarations(self) -> list[dict]:
        return [
            {
                "name": "get_historical_blueprints",
                "description": "Retrieve past week blueprints to analyse for patterns.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "limit": {"type": "integer", "description": "Number of past weeks to analyse (default 8)"},
                    },
                },
            },
            {
                "name": "save_pattern",
                "description": "Save a newly discovered behavioural pattern.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "description":    {"type": "string", "description": "Human-readable insight"},
                        "confidence":     {"type": "number",  "description": "0.0 to 1.0"},
                        "sample_count":   {"type": "integer", "description": "Number of observations"},
                    },
                    "required": ["description", "confidence", "sample_count"],
                },
            },
            {
                "name": "get_existing_patterns",
                "description": "Retrieve all previously learned patterns.",
                "parameters": {"type": "object", "properties": {}},
            },
        ]

    async def execute_tool(self, tool_name: str, args: dict) -> Any:
        if tool_name == "get_historical_blueprints":
            limit = args.get("limit", 8)
            blueprints = await self._firestore.get_blueprints(self._user_id, limit=limit)
            # Summarise each blueprint for Gemini (avoid sending full object)
            summaries = []
            for bp in blueprints:
                summaries.append(
                    {
                        "week_start": str(bp.week_start.date()),
                        "events_count": len(bp.original_events),
                        "conflicts_found": len(bp.conflicts_found),
                        "deviations": bp.deviations_detected,
                        "retro_insights": bp.retro_insights,
                        "total_tasks": len(bp.original_tasks),
                    }
                )
            return {"blueprints": summaries, "count": len(summaries)}

        if tool_name == "save_pattern":
            pattern = PatternInsight(
                description=args["description"],
                confidence=float(args["confidence"]),
                sample_count=int(args["sample_count"]),
            )
            await self._firestore.save_pattern(self._user_id, pattern)
            return {"saved": True, "insight_id": pattern.insight_id}

        if tool_name == "get_existing_patterns":
            patterns = await self._firestore.get_patterns(self._user_id)
            return [
                {"id": p.insight_id, "description": p.description, "confidence": p.confidence}
                for p in patterns
            ]

        return {"error": f"Unknown tool: {tool_name}"}

    async def analyse_and_update(self) -> list[PatternInsight]:
        """
        Convenience method called by RetroAgent.
        Runs the full pattern analysis loop and returns new patterns.
        """
        events: list[Any] = []
        async for event in self.run(
            "Analyse all historical blueprints, identify the top 5 behavioural patterns, "
            "and save each one. Focus on actionable patterns that will improve future simulations."
        ):
            events.append(event)
        return await self._firestore.get_patterns(self._user_id)
