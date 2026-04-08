"""
Master Orchestrator
===================
The top-level agent that receives user messages and routes them
to the right sub-agent(s). It coordinates parallel execution where
possible and streams all events back through the WebSocket.

Routing logic (priority order):
  1. "simulate week"           -> SimOrchestrator
  2. "retrospective"           -> RetroAgent
  3. Schedule/calendar intent  -> SchedAgent
  4. Task/email intent         -> TaskAgent
  5. Research/briefing intent  -> IntelAgent (only if no other agent matched)
  6. Fallback                  -> Orchestrator's own Gemini
"""

import asyncio
import logging
from datetime import datetime, timedelta
from typing import AsyncGenerator

from app.agents.base_agent import BaseAgent
from app.agents.intel_agent import IntelAgent
from app.agents.retro_agent import RetroAgent
from app.agents.sched_agent import SchedAgent
from app.agents.sim_orchestrator import SimOrchestrator
from app.agents.task_agent import TaskAgent
from app.config import get_settings
from app.models.agent import AgentEvent, AgentEventType, AgentName
from app.services.firestore_service import FirestoreService

logger = logging.getLogger(__name__)

# Keywords that indicate which agent should handle the request
SCHED_KEYWORDS = {"calendar", "schedule", "meeting", "event", "appointment", "book", "slot", "free time", "available"}
TASK_KEYWORDS = {"task", "todo", "remind", "commitment", "promise", "deadline", "finish"}
EMAIL_KEYWORDS = {"email", "mail", "send", "compose", "draft"}
INTEL_KEYWORDS = {"research", "brief", "prepare", "find out", "tell me about", "who is"}
SIM_KEYWORDS = {"simulate", "simulation", "week ahead", "next week", "plan my week", "optimize week"}
RETRO_KEYWORDS = {"retrospective", "retro", "review week"}


class Orchestrator(BaseAgent):
    """
    Master agent that understands user intent and coordinates sub-agents.
    Streams all events from all agents back to the WebSocket.
    """

    def __init__(
        self,
        user_id: str,
        token_data: dict,
        firestore: FirestoreService,
    ) -> None:
        self._user_id = user_id
        self._token_data = token_data
        self._firestore = firestore

        # Lazy-initialise sub-agents (only create if needed)
        self._sched: SchedAgent | None = None
        self._task: TaskAgent | None = None
        self._intel: IntelAgent | None = None

        super().__init__()

    @property
    def name(self) -> AgentName:
        return AgentName.ORCHESTRATOR

    @property
    def system_prompt(self) -> str:
        today = datetime.utcnow().strftime("%A, %B %d, %Y")
        return (
            f"You are APEX, an intelligent personal assistant. Today is {today}.\n"
            "You manage schedules, tasks, emails, and information.\n"
            "You coordinate specialist agents to help the user.\n"
            "Be concise, proactive, and always suggest next steps.\n"
            "If the user's request involves multiple areas (e.g. 'prepare for my meeting "
            "and add a task'), handle all of them."
        )

    @property
    def tool_declarations(self) -> list[dict]:
        return []

    async def execute_tool(self, tool_name: str, args: dict):
        return {}

    # -- Main Entry Point --

    async def handle(
        self,
        message: str,
    ) -> AsyncGenerator[AgentEvent, None]:
        """
        Route the user's message to the appropriate agent(s) and
        stream all events back.
        """
        msg_lower = message.lower()

        # Determine which agents are needed
        needs_sched = any(kw in msg_lower for kw in SCHED_KEYWORDS)
        needs_task = any(kw in msg_lower for kw in TASK_KEYWORDS)
        needs_email = any(kw in msg_lower for kw in EMAIL_KEYWORDS)
        needs_sim = any(kw in msg_lower for kw in SIM_KEYWORDS)
        needs_retro = any(kw in msg_lower for kw in RETRO_KEYWORDS)

        # Email requests go to TaskAgent (which has send_email tool)
        if needs_email:
            needs_task = True

        # Intel is ONLY used when no other specific agent matches
        # This prevents "what is in my calendar" from triggering IntelAgent
        needs_intel = False
        if not any([needs_sched, needs_task, needs_sim, needs_retro]):
            needs_intel = any(kw in msg_lower for kw in INTEL_KEYWORDS)

        # Default: let Orchestrator's own Gemini handle simple questions
        if not any([needs_sched, needs_task, needs_intel, needs_sim, needs_retro]):
            async for event in self.run(message):
                yield event
            return

        # -- Simulation request --
        if needs_sim:
            sim = self._make_sim_orchestrator()
            async for event in sim.run_simulation():
                yield event
            return

        # -- Retrospective request --
        if needs_retro:
            retro = RetroAgent(self._user_id, self._token_data, self._firestore)
            async for event in retro.run_retrospective():
                yield event
            return

        # -- Single or multi-agent routing --
        agents_to_run: list[tuple[str, BaseAgent]] = []

        if needs_sched:
            agents_to_run.append(("schedule", self._get_sched()))
        if needs_task:
            agents_to_run.append(("tasks", self._get_task()))
        if needs_intel:
            agents_to_run.append(("research", self._get_intel()))

        # Run a single agent directly
        if len(agents_to_run) == 1:
            _, agent = agents_to_run[0]
            async for event in agent.run(message):
                yield event
            return

        # Run multiple agents and merge their streams
        async for event in self._run_agents_sequentially(agents_to_run, message):
            yield event

    async def _run_agents_sequentially(
        self,
        agents: list[tuple[str, BaseAgent]],
        message: str,
    ) -> AsyncGenerator[AgentEvent, None]:
        """Run multiple agents one after another, yielding all their events."""
        for label, agent in agents:
            yield AgentEvent(
                event_type=AgentEventType.THINKING,
                agent=self.name,
                message=f"Handing off to {label} agent...",
            )
            async for event in agent.run(message):
                yield event

    # -- Sub-agent Factories --

    def _get_sched(self) -> SchedAgent:
        if not self._sched:
            self._sched = SchedAgent(self._token_data)
        return self._sched

    def _get_task(self) -> TaskAgent:
        if not self._task:
            self._task = TaskAgent(self._user_id, self._token_data, self._firestore)
        return self._task

    def _get_intel(self) -> IntelAgent:
        if not self._intel:
            self._intel = IntelAgent(self._user_id, self._firestore)
        return self._intel

    def _make_sim_orchestrator(self) -> SimOrchestrator:
        return SimOrchestrator(
            user_id=self._user_id,
            token_data=self._token_data,
            firestore=self._firestore,
        )
