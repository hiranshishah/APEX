"""
Integration Tests — Simulation
================================
Tests for the SimWeek pipeline.
"""

import pytest
from datetime import datetime
from unittest.mock import AsyncMock, MagicMock, patch

from app.agents.sim_orchestrator import SimOrchestrator
from app.models.agent import AgentEventType
from app.models.blueprint import BlueprintStatus
from app.models.schedule import CalendarEvent, EventStatus, WeekSchedule


@pytest.fixture
def mock_firestore():
    fs = AsyncMock()
    fs.get_patterns.return_value = []
    fs.get_tasks.return_value = []
    fs.save_blueprint = AsyncMock()
    return fs


@pytest.fixture
def mock_token_data():
    return {
        "access_token": "fake", "refresh_token": "fake",
        "token_uri": "https://oauth2.googleapis.com/token",
        "client_id": "fake", "client_secret": "fake", "scopes": [],
    }


class TestSimOrchestrator:
    @pytest.mark.asyncio
    async def test_simulation_yields_events(self, mock_firestore, mock_token_data):
        """Full simulation pipeline should yield at least a start and end event."""
        with patch("app.agents.sim_orchestrator.GoogleCalendarTool") as mock_cal_cls, \
             patch("app.agents.sim_orchestrator.WeatherTool") as mock_weather_cls, \
             patch("app.agents.sim_orchestrator.TravelTimeTool"), \
             patch("app.agents.sim_orchestrator.ConflictDetector") as mock_conflict_cls, \
             patch("app.agents.sim_orchestrator.ResolutionAgent"):

            # Mock calendar returning empty schedule
            mock_cal = MagicMock()
            mock_cal.get_week_events.return_value = WeekSchedule(
                week_start=datetime(2024, 1, 15),
                week_end=datetime(2024, 1, 22),
            )
            mock_cal_cls.return_value = mock_cal

            # Mock weather returning empty
            mock_weather = AsyncMock()
            mock_weather.get_week_forecast.return_value = []
            mock_weather_cls.return_value = mock_weather

            # Mock conflict detector returning no conflicts
            mock_conflict = MagicMock()
            mock_conflict.build_analysis_prompt.return_value = "analyse this"

            async def fake_run(msg, context=""):
                from app.models.agent import AgentEvent
                yield AgentEvent(
                    event_type=AgentEventType.RESPONSE,
                    agent="conflict_detector",
                    message="[]",
                )

            mock_conflict.run = fake_run
            mock_conflict_cls.return_value = mock_conflict

            sim = SimOrchestrator(
                user_id="user_1",
                token_data=mock_token_data,
                firestore=mock_firestore,
            )
            events = []
            async for event in sim.run_simulation(week_start=datetime(2024, 1, 15)):
                events.append(event)

        assert len(events) > 0
        event_types = [e.event_type for e in events]
        assert AgentEventType.RESPONSE in event_types

    @pytest.mark.asyncio
    async def test_simulation_saves_blueprint(self, mock_firestore, mock_token_data):
        """Simulation should save blueprint to Firestore."""
        with patch("app.agents.sim_orchestrator.GoogleCalendarTool") as mock_cal_cls, \
             patch("app.agents.sim_orchestrator.WeatherTool") as mock_weather_cls, \
             patch("app.agents.sim_orchestrator.TravelTimeTool"), \
             patch("app.agents.sim_orchestrator.ConflictDetector") as mock_conflict_cls, \
             patch("app.agents.sim_orchestrator.ResolutionAgent"):

            mock_cal = MagicMock()
            mock_cal.get_week_events.return_value = WeekSchedule(
                week_start=datetime(2024, 1, 15),
                week_end=datetime(2024, 1, 22),
            )
            mock_cal_cls.return_value = mock_cal

            mock_weather = AsyncMock()
            mock_weather.get_week_forecast.return_value = []
            mock_weather_cls.return_value = mock_weather

            mock_conflict = MagicMock()
            mock_conflict.build_analysis_prompt.return_value = ""

            async def fake_run(msg, context=""):
                from app.models.agent import AgentEvent
                yield AgentEvent(
                    event_type=AgentEventType.RESPONSE,
                    agent="conflict_detector",
                    message="[]",
                )

            mock_conflict.run = fake_run
            mock_conflict_cls.return_value = mock_conflict

            sim = SimOrchestrator(
                user_id="user_1",
                token_data=mock_token_data,
                firestore=mock_firestore,
            )
            async for _ in sim.run_simulation(week_start=datetime(2024, 1, 15)):
                pass

        # Blueprint should have been saved at least twice
        assert mock_firestore.save_blueprint.call_count >= 2

    def test_conflict_parsing_edge_cases(self):
        # Nested JSON in text
        text = 'Analysis complete. [{"description": "Conflict", "severity": "low", "affected_events": []}]'
        result = SimOrchestrator._parse_conflicts_from_text(text)
        assert len(result) == 1
