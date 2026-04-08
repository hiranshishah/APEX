"""
Weather Tool
============
Fetches weather forecasts from Open-Meteo API.
Completely FREE — no API key required.
https://open-meteo.com/

Used by SimWeek to factor weather into the week simulation:
  "Storm forecast Wednesday — pre-prepare Zoom link for in-person meeting."
"""

import logging
from datetime import datetime, date

import httpx

from app.config import get_settings

logger = logging.getLogger(__name__)

# WMO weather code → human-readable description
WMO_CODES: dict[int, str] = {
    0: "Clear sky",
    1: "Mainly clear", 2: "Partly cloudy", 3: "Overcast",
    45: "Foggy", 48: "Icy fog",
    51: "Light drizzle", 53: "Moderate drizzle", 55: "Dense drizzle",
    61: "Slight rain", 63: "Moderate rain", 65: "Heavy rain",
    71: "Slight snow", 73: "Moderate snow", 75: "Heavy snow",
    80: "Slight showers", 81: "Moderate showers", 82: "Violent showers",
    95: "Thunderstorm", 96: "Thunderstorm with hail", 99: "Severe thunderstorm",
}


class WeatherTool:
    """Fetch weather forecasts for a location (free, no key needed)."""

    def __init__(self) -> None:
        self._base_url = get_settings().open_meteo_base_url

    async def get_week_forecast(
        self,
        latitude: float,
        longitude: float,
    ) -> list[dict]:
        """
        Return a 7-day daily weather forecast.

        Each item:
          date, max_temp_c, min_temp_c, weather_code, description,
          precipitation_mm, is_bad_weather (bool)
        """
        params = {
            "latitude": latitude,
            "longitude": longitude,
            "daily": "weather_code,temperature_2m_max,temperature_2m_min,precipitation_sum",
            "timezone": "UTC",
            "forecast_days": 7,
        }
        try:
            async with httpx.AsyncClient(timeout=10) as client:
                response = await client.get(f"{self._base_url}/forecast", params=params)
                response.raise_for_status()
                data = response.json()

            daily = data.get("daily", {})
            dates = daily.get("time", [])
            codes = daily.get("weather_code", [])
            max_temps = daily.get("temperature_2m_max", [])
            min_temps = daily.get("temperature_2m_min", [])
            precip = daily.get("precipitation_sum", [])

            forecast = []
            for i, d in enumerate(dates):
                code = codes[i] if i < len(codes) else 0
                forecast.append(
                    {
                        "date": d,
                        "max_temp_c": max_temps[i] if i < len(max_temps) else None,
                        "min_temp_c": min_temps[i] if i < len(min_temps) else None,
                        "weather_code": code,
                        "description": WMO_CODES.get(code, "Unknown"),
                        "precipitation_mm": precip[i] if i < len(precip) else 0,
                        "is_bad_weather": code >= 61,   # rain or worse
                    }
                )
            return forecast

        except httpx.HTTPError as exc:
            logger.error("Weather API error: %s", exc)
            return []

    @staticmethod
    def summarise_for_agent(forecast: list[dict]) -> str:
        """Convert forecast list to a concise string for agent context."""
        if not forecast:
            return "Weather data unavailable."
        lines = []
        for day in forecast:
            flag = " ⚠️ BAD WEATHER" if day["is_bad_weather"] else ""
            lines.append(
                f"{day['date']}: {day['description']}, "
                f"{day['min_temp_c']}–{day['max_temp_c']}°C, "
                f"{day['precipitation_mm']}mm rain{flag}"
            )
        return "\n".join(lines)
