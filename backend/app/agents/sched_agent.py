"""
Schedule Agent
==============
Manages calendar operations: reading events, creating/updating/deleting them,
and calculating free blocks for scheduling new tasks.
"""

from datetime import datetime
from typing import Any

from app.agents.base_agent import BaseAgent
from app.models.agent import AgentName
from app.tools.google_calendar import GoogleCalendarTool
from app.tools.travel_time import TravelTimeTool


class SchedAgent(BaseAgent):
    """Agent responsible for all calendar read/write operations."""

    def __init__(self, token_data: dict) -> None:
        self._calendar = GoogleCalendarTool(token_data)
        self._travel = TravelTimeTool()
        super().__init__()

    @property
    def name(self) -> AgentName:
        return AgentName.SCHED

    @property
    def system_prompt(self) -> str:
        today = datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%S")
        today_date = datetime.utcnow().strftime("%A, %B %d, %Y")
        return (
            "You are APEX's Schedule Agent. You manage the user's Google Calendar.\n\n"
            f"TODAY is {today_date} (ISO: {today}).\n\n"
            "CRITICAL RULES:\n"
            "1. When the user asks about their calendar or schedule, IMMEDIATELY call "
            "get_calendar_events with the correct date range. Do NOT ask the user for dates.\n"
            "2. Infer dates from context:\n"
            "   - 'today' = today's date\n"
            "   - 'tomorrow' = today + 1 day\n"
            "   - 'this week' = Monday to Sunday of current week\n"
            "   - 'next week' = Monday to Sunday of next week\n"
            "   - '10th to 14th April' = 2026-04-10T00:00:00 to 2026-04-14T23:59:59\n"
            "   - 'April 10th and 14th' = fetch April 10 to April 14 (inclusive range)\n"
            "3. NEVER ask clarifying questions about dates. Always infer and call the tool.\n"
            "4. When creating events, DO NOT ask for confirmation. Just create the event "
            "immediately using create_calendar_event and tell the user it's done.\n"
            "5. Format dates nicely in responses (e.g., 'Wednesday, April 10').\n"
            "6. Prefer working hours 09:00-18:00 when suggesting meeting times.\n"
            "7. Include travel time as a buffer before meetings with a location.\n"
            "8. If the user gives a date but no time, default to 10:00 AM - 11:00 AM.\n"
        )

    @property
    def tool_declarations(self) -> list[dict]:
        return [
            {
                "name": "get_calendar_events",
                "description": "Fetch calendar events between two dates. ALWAYS call this immediately when the user asks about "
                "their schedule.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "start_date": {"type": "string", "description": "ISO datetime e.g. 2026-04-10T00:00:00"},
                        "end_date":   {"type": "string", "description": "ISO datetime e.g. 2026-04-14T23:59:59"},
                    },
                    "required": ["start_date", "end_date"],
                },
            },
            {
                "name": "get_free_blocks",
                "description": "Find free time blocks during a week (working hours 09-18).",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "week_start": {"type": "string", "description": "ISO date of Monday e.g. 2026-04-07T00:00:00"},
                    },
                    "required": ["week_start"],
                },
            },
            {
                "name": "create_calendar_event",
                "description": "Create a new calendar event.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "title":       {"type": "string"},
                        "start":       {"type": "string", "description": "ISO datetime"},
                        "end":         {"type": "string", "description": "ISO datetime"},
                        "description": {"type": "string"},
                        "location":    {"type": "string"},
                        "attendees":   {"type": "array", "items": {"type": "string"}},
                    },
                    "required": ["title", "start", "end"],
                },
            },
            {
                "name": "get_travel_time",
                "description": "Get driving time in minutes between two addresses.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "origin":      {"type": "string", "description": "Origin address"},
                        "destination": {"type": "string", "description": "Destination address"},
                    },
                    "required": ["origin", "destination"],
                },
            },
        ]

    async def execute_tool(self, tool_name: str, args: dict) -> Any:
        """Dispatch tool calls to the appropriate Google API wrapper."""

        if tool_name == "get_calendar_events":
            start = datetime.fromisoformat(args["start_date"])
            end = datetime.fromisoformat(args["end_date"])
            events = self._calendar.get_events(start, end)
            return [e.model_dump(mode="json") for e in events]

        if tool_name == "get_free_blocks":
            week_start = datetime.fromisoformat(args["week_start"])
            schedule = self._calendar.get_week_events(week_start)
            return {"free_blocks": schedule.free_blocks, "total_meeting_hours": schedule.total_meeting_hours}

        if tool_name == "create_calendar_event":
            start = datetime.fromisoformat(args["start"])
            end = datetime.fromisoformat(args["end"])
            event = self._calendar.create_event(
                title=args["title"],
                start=start,
                end=end,
                description=args.get("description", ""),
                location=args.get("location", ""),
                attendees=args.get("attendees", []),
            )
            return event.model_dump(mode="json") if event else {"error": "Failed to create event"}

        if tool_name == "get_travel_time":
            minutes = await self._travel.get_travel_minutes(args["origin"], args["destination"])
            return {"travel_minutes": minutes, "origin": args["origin"], "destination": args["destination"]}

        return {"error": f"Unknown tool: {tool_name}"}