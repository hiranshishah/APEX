"""
Travel Time Tool
================
Calculates travel time between two locations using:
  1. Nominatim (OpenStreetMap) for free geocoding — no key needed
  2. OSRM public router for free driving time — no key needed

Used by SimWeek to block travel time before meetings with a location.
  "Your 2PM is 45 min away. Blocking 1PM–1:45PM for travel."
"""

import logging

import httpx

from app.config import get_settings

logger = logging.getLogger(__name__)


class TravelTimeTool:
    """Geocode addresses and calculate driving time (all free, no API key)."""

    def __init__(self) -> None:
        settings = get_settings()
        self._nominatim_url = settings.nominatim_base_url
        self._osrm_url = settings.osrm_base_url

    async def get_travel_minutes(
        self,
        origin: str,
        destination: str,
    ) -> int | None:
        """
        Return estimated driving time in minutes between two address strings.
        Returns None if either address cannot be geocoded.
        """
        origin_coords = await self._geocode(origin)
        dest_coords = await self._geocode(destination)

        if not origin_coords or not dest_coords:
            logger.warning("Could not geocode: '%s' → '%s'", origin, destination)
            return None

        return await self._route(origin_coords, dest_coords)

    # ── Private Helpers ─────────────────────────────────────────

    async def _geocode(self, address: str) -> tuple[float, float] | None:
        """
        Convert an address string to (lat, lon) using Nominatim.
        Respects OSM usage policy: 1 req/sec, descriptive User-Agent.
        """
        params = {"q": address, "format": "json", "limit": 1}
        headers = {"User-Agent": "APEX-HackathonProject/1.0"}
        try:
            async with httpx.AsyncClient(timeout=10) as client:
                response = await client.get(
                    f"{self._nominatim_url}/search",
                    params=params,
                    headers=headers,
                )
                response.raise_for_status()
                results = response.json()
                if results:
                    return float(results[0]["lat"]), float(results[0]["lon"])
        except httpx.HTTPError as exc:
            logger.error("Nominatim error for '%s': %s", address, exc)
        return None

    async def _route(
        self,
        origin: tuple[float, float],
        destination: tuple[float, float],
    ) -> int | None:
        """
        Calculate driving duration in minutes via OSRM public router.
        """
        # OSRM expects coordinates as lon,lat
        coords = f"{origin[1]},{origin[0]};{destination[1]},{destination[0]}"
        url = f"{self._osrm_url}/route/v1/driving/{coords}"
        params = {"overview": "false", "steps": "false"}

        try:
            async with httpx.AsyncClient(timeout=15) as client:
                response = await client.get(url, params=params)
                response.raise_for_status()
                data = response.json()

            routes = data.get("routes", [])
            if routes:
                duration_seconds = routes[0].get("duration", 0)
                return max(1, round(duration_seconds / 60))
        except httpx.HTTPError as exc:
            logger.error("OSRM routing error: %s", exc)

        return None
