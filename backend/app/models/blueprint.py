"""
Blueprint Models
================
Pydantic models for SimWeek's Week Blueprint — the pre-simulated,
optimised plan that NEXUS monitors against throughout the week.
"""

from datetime import datetime
from enum import Enum
from pydantic import BaseModel, Field
import uuid

from app.models.schedule import CalendarEvent, ScheduleConflict
from app.models.task import Task


class BlueprintStatus(str, Enum):
    SIMULATING = "simulating"       # simulation in progress
    ACTIVE = "active"               # current week's blueprint
    DEVIATED = "deviated"           # real week diverged from plan
    COMPLETED = "completed"         # week is over, sent to retro
    ARCHIVED = "archived"           # older blueprint


class ProposedFix(BaseModel):
    """A single resolution proposed by the Resolution Agent."""

    fix_id: str = Field(default_factory=lambda: uuid.uuid4().hex)
    conflict_id: str
    description: str
    action_type: str                        # "reschedule" | "create_task" | "block_time" | "notify"
    action_payload: dict = {}               # structured data for the action
    approved: bool | None = None            # None = pending user decision
    applied_at: datetime | None = None


class PatternInsight(BaseModel):
    """A behavioural pattern learned about the user."""

    insight_id: str = Field(default_factory=lambda: uuid.uuid4().hex)
    description: str                        # human-readable insight
    confidence: float                       # 0.0 – 1.0
    sample_count: int                       # how many weeks this is based on
    created_at: datetime = Field(default_factory=datetime.utcnow)
    last_updated: datetime = Field(default_factory=datetime.utcnow)


class WeekBlueprint(BaseModel):
    """
    The pre-simulated, conflict-resolved plan for a week.

    Created every Sunday by SimOrchestrator.
    Monitored in real time by ProactiveMonitor Mon–Fri.
    Compared against reality on Friday by RetroAgent.
    """

    blueprint_id: str = Field(default_factory=lambda: uuid.uuid4().hex)
    user_id: str
    week_start: datetime                    # Monday 00:00 UTC
    week_end: datetime                      # Sunday 23:59 UTC
    status: BlueprintStatus = BlueprintStatus.SIMULATING

    # Simulation inputs
    original_events: list[CalendarEvent] = []
    original_tasks: list[Task] = []
    patterns_applied: list[PatternInsight] = []

    # Simulation outputs
    conflicts_found: list[ScheduleConflict] = []
    proposed_fixes: list[ProposedFix] = []
    optimised_events: list[CalendarEvent] = []  # events after fixes applied

    # Deviation tracking (updated Mon–Fri by ProactiveMonitor)
    deviations_detected: int = 0
    mini_sims_triggered: int = 0

    # Retrospective data (filled Friday by RetroAgent)
    actual_events: list[CalendarEvent] = []
    retro_insights: list[str] = []

    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
