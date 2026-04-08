"""
Resolution Agent
================
Takes the conflicts found by ConflictDetector and proposes
concrete, actionable fixes that the user can approve or reject.

Each fix has a type:
  - reschedule    → move an event to a better slot
  - create_task   → add a prep/buffer task
  - block_time    → add a focus/travel block to the calendar
  - notify        → send a heads-up to an attendee
"""

from typing import Any

from app.agents.base_agent import BaseAgent
from app.models.agent import AgentName
from app.models.blueprint import ProposedFix
from app.models.schedule import ScheduleConflict, WeekSchedule
from app.services.firestore_service import FirestoreService


class ResolutionAgent(BaseAgent):
    """Proposes fixes for detected conflicts."""

    def __init__(self, user_id: str, firestore: FirestoreService) -> None:
        self._user_id = user_id
        self._firestore = firestore
        super().__init__()

    @property
    def name(self) -> AgentName:
        return AgentName.RESOLUTION

    @property
    def system_prompt(self) -> str:
        return (
            "You are APEX's Resolution Agent. Given a list of scheduling conflicts "
            "and the user's available free time blocks, propose the minimal set of "
            "changes needed to resolve each conflict. "
            "Prefer non-destructive fixes (add buffer tasks, block travel time) over "
            "moving existing events. When you must reschedule, pick the nearest "
            "available free block. Keep fixes simple and explainable."
        )

    @property
    def tool_declarations(self) -> list[dict]:
        return [
            {
                "name": "save_proposed_fix",
                "description": "Save a proposed fix for a conflict to the current blueprint.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "conflict_id":    {"type": "string"},
                        "description":    {"type": "string", "description": "Plain English explanation of the fix"},
                        "action_type":    {"type": "string", "enum": ["reschedule", "create_task", "block_time", "notify"]},
                        "action_payload": {"type": "object", "description": "Structured data for the action"},
                    },
                    "required": ["conflict_id", "description", "action_type"],
                },
            },
        ]

    async def execute_tool(self, tool_name: str, args: dict) -> Any:
        if tool_name == "save_proposed_fix":
            fix = ProposedFix(
                conflict_id=args["conflict_id"],
                description=args["description"],
                action_type=args["action_type"],
                action_payload=args.get("action_payload", {}),
            )
            # Fixes are stored on the blueprint — caller will update it
            return {"fix_id": fix.fix_id, "saved": True}

        return {"error": f"Unknown tool: {tool_name}"}

    def build_resolution_prompt(
        self,
        conflicts: list[ScheduleConflict],
        free_blocks: list[dict],
    ) -> str:
        """Build the resolution prompt."""
        conflicts_text = "\n".join(
            f"  [{c.conflict_id[:8]}] {c.description} "
            f"(severity: {c.severity}, events: {', '.join(c.affected_events)})"
            for c in conflicts
        )

        blocks_text = "\n".join(
            f"  - {b['start']} to {b['end']} ({b['minutes']} min free)"
            for b in free_blocks[:15]
        )

        return (
            f"CONFLICTS TO RESOLVE:\n{conflicts_text}\n\n"
            f"AVAILABLE FREE BLOCKS:\n{blocks_text}\n\n"
            f"For each conflict, propose the best fix and call save_proposed_fix. "
            f"Be specific about timing — include exact datetimes in action_payload."
        )
