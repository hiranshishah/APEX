"""
Agent Models
============
Pydantic models for agent events, status, and responses.
These are what the WebSocket streams to the frontend in real time.
"""

from datetime import datetime
from enum import Enum
from pydantic import BaseModel, Field


class AgentName(str, Enum):
    ORCHESTRATOR = "orchestrator"
    SCHED = "sched_agent"
    TASK = "task_agent"
    INTEL = "intel_agent"
    MONITOR = "proactive_monitor"
    SIM = "sim_orchestrator"
    PATTERN = "pattern_agent"
    CONFLICT = "conflict_detector"
    RESOLUTION = "resolution_agent"
    RETRO = "retro_agent"


class AgentEventType(str, Enum):
    THINKING = "thinking"       # agent is processing
    TOOL_CALL = "tool_call"     # agent is calling a tool
    TOOL_RESULT = "tool_result" # tool returned a result
    RESPONSE = "response"       # agent produced final text
    ERROR = "error"             # something went wrong


class AgentEvent(BaseModel):
    """A single event streamed from an agent to the frontend."""

    event_type: AgentEventType
    agent: AgentName
    message: str = ""
    tool_name: str | None = None
    tool_args: dict | None = None
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class AgentResponse(BaseModel):
    """Final consolidated response after all agents have finished."""

    text: str
    agents_used: list[AgentName]
    events: list[AgentEvent]
    duration_seconds: float
    timestamp: datetime = Field(default_factory=datetime.utcnow)
