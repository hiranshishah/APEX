"""
Task Models
===========
Pydantic models for tasks, commitments, and action items.
"""

from datetime import datetime
from enum import Enum
from pydantic import BaseModel, Field
import uuid


class TaskPriority(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    URGENT = "urgent"


class TaskStatus(str, Enum):
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    DONE = "done"
    DEFERRED = "deferred"


class CommitmentSource(str, Enum):
    EMAIL = "email"
    CALENDAR = "calendar"
    CHAT = "chat"
    MANUAL = "manual"


class Task(BaseModel):
    """A single actionable task tracked by APEX."""

    task_id: str = Field(default_factory=lambda: uuid.uuid4().hex)
    title: str
    description: str = ""
    priority: TaskPriority = TaskPriority.MEDIUM
    status: TaskStatus = TaskStatus.PENDING
    due_date: datetime | None = None
    estimated_minutes: int = 30
    google_task_id: str | None = None       # synced Google Tasks ID
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    tags: list[str] = []

    # ROI scoring (Pulse / Attention Capital feature)
    goal_alignment_score: float = 5.0       # 0–10, set by pattern agent
    roi_score: float = 5.0                  # calculated from alignment + urgency


class Commitment(BaseModel):
    """
    An implicit or explicit promise extracted from communications.
    e.g. "I'll send the report by Friday" extracted from an email.
    """

    commitment_id: str = Field(default_factory=lambda: uuid.uuid4().hex)
    raw_text: str                           # original sentence
    extracted_task: str                     # cleaned commitment
    source: CommitmentSource
    source_reference: str = ""             # email subject, slack channel, etc.
    due_date: datetime | None = None
    task_id: str | None = None             # linked task once created
    created_at: datetime = Field(default_factory=datetime.utcnow)
