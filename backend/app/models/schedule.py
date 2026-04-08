"""
Schedule Models
===============
Pydantic models for calendar events and schedule data.
"""

from datetime import datetime
from enum import Enum
from pydantic import BaseModel, Field, field_validator


class EventStatus(str, Enum):
    CONFIRMED = "confirmed"
    TENTATIVE = "tentative"
    CANCELLED = "cancelled"


class CalendarEvent(BaseModel):
    """A single calendar event from Google Calendar."""

    event_id: str
    title: str
    start: datetime
    end: datetime
    location: str | None = None
    description: str | None = None
    attendees: list[str] = []
    status: EventStatus = EventStatus.CONFIRMED
    is_all_day: bool = False
    calendar_id: str = "primary"

    @property
    def duration_minutes(self) -> int:
        delta = self.end - self.start
        return int(delta.total_seconds() / 60)


class ScheduleConflict(BaseModel):
    """Represents a detected conflict or problem in the schedule."""

    conflict_id: str = Field(default_factory=lambda: __import__("uuid").uuid4().hex)
    description: str = ""
    severity: str = "medium"
    affected_events: list[str] = []
    suggested_fix: str | None = None
    detected_at: datetime = Field(default_factory=datetime.utcnow)

    @field_validator("affected_events", mode="before")
    @classmethod
    def coerce_affected_events(cls, v):
        if isinstance(v, str):
            return [v] if v.strip() else []
        if v is None:
            return []
        return v

    @field_validator("severity", mode="before")
    @classmethod
    def normalize_severity(cls, v):
        if isinstance(v, str):
            v = v.lower().strip()
            if v in ("low", "medium", "high"):
                return v
        return "medium"


class WeekSchedule(BaseModel):
    week_start: datetime
    week_end: datetime
    events: list[CalendarEvent] = []
    total_meeting_hours: float = 0.0
    free_blocks: list[dict] = []
