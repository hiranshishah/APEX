"""
Unit Tests — Tools
==================
Tests for Google API wrappers and free external tools.
All HTTP calls are mocked.
"""

import pytest
from datetime import datetime
from unittest.mock import MagicMock, patch, AsyncMock

from app.tools.google_calendar import GoogleCalendarTool
from app.tools.weather_tool import WeatherTool
from app.tools.travel_time import TravelTimeTool


class TestGoogleCalendarTool:
    """Tests for GoogleCalendarTool — mocks the Google API client."""

    @pytest.fixture
    def mock_calendar_service(self):
        """Mock google-api-python-client service."""
        with patch("app.tools.google_calendar.build") as mock_build:
            mock_service = MagicMock()
            mock_build.return_value = mock_service
            yield mock_service

    @pytest.fixture
    def calendar_tool(self, mock_token_data, mock_calendar_service):
        return GoogleCalendarTool(mock_token_data)

    def test_get_events_returns_empty_list_on_api_error(self, calendar_tool, mock_calendar_service):
        from googleapiclient.errors import HttpError
        mock_calendar_service.events.return_value.list.return_value.execute.side_effect = (
            HttpError(MagicMock(status=403), b"Forbidden")
        )
        result = calendar_tool.get_events(
            datetime(2024, 1, 15),
            datetime(2024, 1, 22),
        )
        assert result == []

    def test_get_events_parses_response(self, calendar_tool, mock_calendar_service):
        mock_calendar_service.events.return_value.list.return_value.execute.return_value = {
            "items": [
                {
                    "id": "evt_1",
                    "summary": "Team Meeting",
                    "start": {"dateTime": "2024-01-15T09:00:00Z"},
                    "end": {"dateTime": "2024-01-15T10:00:00Z"},
                    "status": "confirmed",
                }
            ]
        }
        events = calendar_tool.get_events(
            datetime(2024, 1, 15),
            datetime(2024, 1, 22),
        )
        assert len(events) == 1
        assert events[0].title == "Team Meeting"
        assert events[0].duration_minutes == 60

    def test_free_blocks_calculated_correctly(self, calendar_tool, mock_calendar_service):
        mock_calendar_service.events.return_value.list.return_value.execute.return_value = {
            "items": [
                {
                    "id": "e1",
                    "summary": "Morning Meeting",
                    "start": {"dateTime": "2024-01-15T09:00:00Z"},
                    "end": {"dateTime": "2024-01-15T10:00:00Z"},
                    "status": "confirmed",
                }
            ]
        }
        schedule = calendar_tool.get_week_events(datetime(2024, 1, 15))
        # There should be a free block after 10 AM until 18 PM
        assert any(b["minutes"] >= 30 for b in schedule.free_blocks)

    def test_parse_all_day_event(self):
        raw = {
            "id": "all_day",
            "summary": "Holiday",
            "start": {"date": "2024-01-15"},
            "end": {"date": "2024-01-16"},
            "status": "confirmed",
        }
        event = GoogleCalendarTool._parse_event(raw, "primary")
        assert event.is_all_day is True

    def test_create_event_returns_none_on_failure(self, calendar_tool, mock_calendar_service):
        from googleapiclient.errors import HttpError
        mock_calendar_service.events.return_value.insert.return_value.execute.side_effect = (
            HttpError(MagicMock(status=500), b"Server Error")
        )
        result = calendar_tool.create_event(
            "Test", datetime(2024, 1, 15, 9), datetime(2024, 1, 15, 10)
        )
        assert result is None


class TestWeatherTool:
    """Tests for Open-Meteo weather tool (mocked HTTP)."""

    @pytest.mark.asyncio
    async def test_get_week_forecast_success(self):
        mock_response = {
            "daily": {
                "time": ["2024-01-15"],
                "weather_code": [0],
                "temperature_2m_max": [22.0],
                "temperature_2m_min": [15.0],
                "precipitation_sum": [0.0],
            }
        }
        with patch("app.tools.weather_tool.httpx.AsyncClient") as mock_client_class:
            mock_client = AsyncMock()
            mock_client_class.return_value.__aenter__.return_value = mock_client
            mock_client.get.return_value.json.return_value = mock_response
            mock_client.get.return_value.raise_for_status = MagicMock()

            tool = WeatherTool()
            forecast = await tool.get_week_forecast(51.5, -0.1)

        assert len(forecast) == 1
        assert forecast[0]["description"] == "Clear sky"
        assert forecast[0]["is_bad_weather"] is False

    @pytest.mark.asyncio
    async def test_get_week_forecast_returns_empty_on_error(self):
        import httpx
        with patch("app.tools.weather_tool.httpx.AsyncClient") as mock_client_class:
            mock_client = AsyncMock()
            mock_client_class.return_value.__aenter__.return_value = mock_client
            mock_client.get.side_effect = httpx.HTTPError("Connection error")

            tool = WeatherTool()
            result = await tool.get_week_forecast(0, 0)

        assert result == []

    def test_bad_weather_threshold(self):
        forecast = [{"weather_code": 61, "is_bad_weather": True}]
        summary = WeatherTool.summarise_for_agent(forecast)
        assert "BAD WEATHER" in summary

    def test_summarise_returns_unavailable_for_empty(self):
        result = WeatherTool.summarise_for_agent([])
        assert "unavailable" in result.lower()


class TestTravelTimeTool:
    """Tests for Nominatim + OSRM travel time (mocked HTTP)."""

    @pytest.mark.asyncio
    async def test_returns_none_when_geocode_fails(self):
        with patch("app.tools.travel_time.httpx.AsyncClient") as mock_client_class:
            mock_client = AsyncMock()
            mock_client_class.return_value.__aenter__.return_value = mock_client
            mock_client.get.return_value.json.return_value = []  # empty geocode result
            mock_client.get.return_value.raise_for_status = MagicMock()

            tool = TravelTimeTool()
            result = await tool.get_travel_minutes("Nowhere", "Somewhere")

        assert result is None

    @pytest.mark.asyncio
    async def test_returns_minutes_on_success(self):
        geocode_response = [{"lat": "51.5", "lon": "-0.1"}]
        osrm_response = {"routes": [{"duration": 1800}]}  # 30 minutes

        call_count = 0

        async def mock_get(*args, **kwargs):
            nonlocal call_count
            call_count += 1
            mock_resp = AsyncMock()
            mock_resp.raise_for_status = MagicMock()
            if call_count <= 2:  # two geocode calls
                mock_resp.json.return_value = geocode_response
            else:  # OSRM call
                mock_resp.json.return_value = osrm_response
            return mock_resp

        with patch("app.tools.travel_time.httpx.AsyncClient") as mock_client_class:
            mock_client = AsyncMock()
            mock_client.get = mock_get
            mock_client_class.return_value.__aenter__.return_value = mock_client

            tool = TravelTimeTool()
            result = await tool.get_travel_minutes("London", "Oxford")

        assert result == 30
