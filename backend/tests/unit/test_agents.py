"""
Unit Tests — Agents
===================
Tests for agent routing logic and tool dispatching.
Gemini API calls are mocked.
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch, AsyncMock
from datetime import datetime

from app.models.agent import AgentEventType, AgentName
from app.models.task import Task, TaskPriority


class TestOrchestrator:
    """Tests for master orchestrator routing logic."""

    def test_sched_keywords_detected(self):
        from app.agents.orchestrator import SCHED_KEYWORDS
        assert "calendar" in SCHED_KEYWORDS
        assert "meeting" in SCHED_KEYWORDS

    def test_task_keywords_detected(self):
        from app.agents.orchestrator import TASK_KEYWORDS
        assert "task" in TASK_KEYWORDS
        assert "deadline" in TASK_KEYWORDS

    def test_sim_keywords_detected(self):
        from app.agents.orchestrator import SIM_KEYWORDS
        assert "simulate" in SIM_KEYWORDS
        assert "next week" in SIM_KEYWORDS

    def test_intel_keywords_detected(self):
        from app.agents.orchestrator import INTEL_KEYWORDS
        assert "research" in INTEL_KEYWORDS
        assert "brief" in INTEL_KEYWORDS


class TestConflictDetector:
    """Tests for ConflictDetector prompt building."""

    def test_builds_prompt_with_events(self):
        from app.agents.conflict_detector import ConflictDetector
        from app.models.schedule import WeekSchedule, CalendarEvent, EventStatus

        detector = ConflictDetector.__new__(ConflictDetector)  # skip __init__

        event = CalendarEvent(
            event_id="1",
            title="Morning Meeting",
            start=datetime(2024, 1, 15, 9, 0),
            end=datetime(2024, 1, 15, 10, 0),
            status=EventStatus.CONFIRMED,
        )
        schedule = WeekSchedule(
            week_start=datetime(2024, 1, 15),
            week_end=datetime(2024, 1, 22),
            events=[event],
        )
        prompt = detector.build_analysis_prompt(
            schedule=schedule,
            tasks=[],
            patterns=[],
            weather_summary="Clear all week",
            travel_times={},
        )
        assert "Morning Meeting" in prompt
        assert "Clear all week" in prompt

    def test_builds_prompt_includes_task_priority(self):
        from app.agents.conflict_detector import ConflictDetector
        from app.models.schedule import WeekSchedule

        detector = ConflictDetector.__new__(ConflictDetector)

        task = Task(
            title="Submit deadline",
            priority=TaskPriority.URGENT,
            due_date=datetime(2024, 1, 17),
        )
        schedule = WeekSchedule(
            week_start=datetime(2024, 1, 15),
            week_end=datetime(2024, 1, 22),
        )
        prompt = detector.build_analysis_prompt(
            schedule=schedule,
            tasks=[task],
            patterns=[],
            weather_summary="",
            travel_times={},
        )
        assert "URGENT" in prompt.upper()
        assert "Submit deadline" in prompt


class TestSimOrchestrator:
    """Tests for SimOrchestrator static helpers."""

    def test_parse_conflicts_from_valid_json(self):
        from app.agents.sim_orchestrator import SimOrchestrator

        text = """
        Here are the conflicts I found:
        [
          {"description": "Back-to-back meetings", "severity": "high", "affected_events": ["e1", "e2"], "suggested_fix": "Add buffer"},
          {"description": "No prep time", "severity": "medium", "affected_events": ["e3"], "suggested_fix": "Block 30 min"}
        ]
        """
        result = SimOrchestrator._parse_conflicts_from_text(text)
        assert len(result) == 2
        assert result[0]["severity"] == "high"

    def test_parse_conflicts_returns_empty_on_invalid_json(self):
        from app.agents.sim_orchestrator import SimOrchestrator

        result = SimOrchestrator._parse_conflicts_from_text("No JSON here at all.")
        assert result == []

    def test_parse_conflicts_handles_empty_string(self):
        from app.agents.sim_orchestrator import SimOrchestrator

        result = SimOrchestrator._parse_conflicts_from_text("")
        assert result == []


class TestResolutionAgent:
    """Tests for ResolutionAgent prompt building."""

    def test_builds_resolution_prompt(self):
        from app.agents.resolution_agent import ResolutionAgent
        from app.models.schedule import ScheduleConflict

        agent = ResolutionAgent.__new__(ResolutionAgent)

        conflict = ScheduleConflict(
            description="Back-to-back meetings with no break",
            severity="high",
            affected_events=["evt_1", "evt_2"],
        )
        free_blocks = [
            {"start": "2024-01-15T10:00:00", "end": "2024-01-15T11:00:00", "minutes": 60}
        ]
        prompt = agent.build_resolution_prompt([conflict], free_blocks)

        assert "Back-to-back" in prompt
        assert "60 min free" in prompt
