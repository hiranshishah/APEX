"""
Google Calendar Tool
====================
Wraps the Google Calendar API v3 (free).
Used by SchedAgent and SimOrchestrator.
"""

import logging
from datetime import datetime, timedelta

from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

from app.models.schedule import CalendarEvent, EventStatus, WeekSchedule

logger = logging.getLogger(__name__)

TIMEZONE = "Asia/Kolkata"


class GoogleCalendarTool:
    """Read and write calendar events for a user via their stored OAuth credentials."""

    def __init__(self, token_data: dict) -> None:
        creds = Credentials(
            token=token_data["access_token"],
            refresh_token=token_data.get("refresh_token"),
            token_uri=token_data["token_uri"],
            client_id=token_data["client_id"],
            client_secret=token_data["client_secret"],
            scopes=token_data.get("scopes"),
        )
        self._service = build("calendar", "v3", credentials=creds)

    def get_events(
        self,
        start: datetime,
        end: datetime,
        calendar_id: str = "primary",
        max_results: int = 100,
    ) -> list[CalendarEvent]:
        try:
            result = (
                self._service.events()
                .list(
                    calendarId=calendar_id,
                     timeMin=start.isoformat() + "+05:30",
                     timeMax=end.isoformat() + "+05:30",
                    timeZone=TIMEZONE,
                    maxResults=max_results,
                    singleEvents=True,
                    orderBy="startTime",
                )
                .execute()
            )
            events = [self._parse_event(e, calendar_id) for e in result.get("items", [])]
            logger.info("Fetched %d events (%s to %s)", len(events), start, end)
            return events
        except HttpError as exc:
            logger.error("Calendar API error: %s", exc)
            return []

    def get_week_events(self, week_start: datetime) -> WeekSchedule:
        week_end = week_start + timedelta(days=7)
        events = self.get_events(week_start, week_end)
        free_blocks = self._calculate_free_blocks(events, week_start, week_end)
        total_hours = sum(e.duration_minutes for e in events) / 60

        return WeekSchedule(
            week_start=week_start,
            week_end=week_end,
            events=events,
            total_meeting_hours=round(total_hours, 2),
            free_blocks=free_blocks,
        )

    def create_event(
        self,
        title: str,
        start: datetime,
        end: datetime,
        description: str = "",
        location: str = "",
        attendees: list[str] | None = None,
        calendar_id: str = "primary",
    ) -> CalendarEvent | None:
        body: dict = {
            "summary": title,
            "description": description,
            "location": location,
            "start": {"dateTime": start.isoformat(), "timeZone": TIMEZONE},
            "end": {"dateTime": end.isoformat(), "timeZone": TIMEZONE},
        }
        if attendees:
            body["attendees"] = [{"email": a} for a in attendees]

        try:
            created = (
                self._service.events()
                .insert(calendarId=calendar_id, body=body)
                .execute()
            )
            logger.info("Created event '%s' (%s)", title, created.get("id"))
            return self._parse_event(created, calendar_id)
        except HttpError as exc:
            logger.error("Failed to create event '%s': %s", title, exc)
            return None

    def update_event(self, event_id: str, updates: dict, calendar_id: str = "primary") -> bool:
        try:
            self._service.events().patch(
                calendarId=calendar_id, eventId=event_id, body=updates
            ).execute()
            return True
        except HttpError as exc:
            logger.error("Failed to update event %s: %s", event_id, exc)
            return False

    def delete_event(self, event_id: str, calendar_id: str = "primary") -> bool:
        try:
            self._service.events().delete(
                calendarId=calendar_id, eventId=event_id
            ).execute()
            return True
        except HttpError as exc:
            logger.error("Failed to delete event %s: %s", event_id, exc)
            return False

    @staticmethod
    def _parse_event(raw: dict, calendar_id: str) -> CalendarEvent:
        start_raw = raw.get("start", {})
        end_raw = raw.get("end", {})

        is_all_day = "date" in start_raw
        start_str = start_raw.get("dateTime", start_raw.get("date", ""))
        end_str = end_raw.get("dateTime", end_raw.get("date", ""))

        start = datetime.fromisoformat(start_str.replace("Z", "+00:00")).replace(tzinfo=None)
        end = datetime.fromisoformat(end_str.replace("Z", "+00:00")).replace(tzinfo=None)

        return CalendarEvent(
            event_id=raw.get("id", ""),
            title=raw.get("summary", "(no title)"),
            start=start,
            end=end,
            location=raw.get("location"),
            description=raw.get("description"),
            attendees=[a["email"] for a in raw.get("attendees", []) if "email" in a],
            status=EventStatus(raw.get("status", "confirmed")),
            is_all_day=is_all_day,
            calendar_id=calendar_id,
        )

    @staticmethod
    def _calculate_free_blocks(
        events: list[CalendarEvent],
        week_start: datetime,
        week_end: datetime,
        min_block_minutes: int = 30,
    ) -> list[dict]:
        free_blocks = []
        for day_offset in range(7):
            day_start = week_start.replace(hour=9, minute=0) + timedelta(days=day_offset)
            day_end = week_start.replace(hour=18, minute=0) + timedelta(days=day_offset)

            day_events = sorted(
                [e for e in events if e.start.date() == day_start.date()],
                key=lambda e: e.start,
            )

            cursor = day_start
            for event in day_events:
                if event.start > cursor:
                    gap_minutes = int((event.start - cursor).total_seconds() / 60)
                    if gap_minutes >= min_block_minutes:
                        free_blocks.append({
                            "start": cursor.isoformat(),
                            "end": event.start.isoformat(),
                            "minutes": gap_minutes,
                        })
                cursor = max(cursor, event.end)

            if cursor < day_end:
                gap_minutes = int((day_end - cursor).total_seconds() / 60)
                if gap_minutes >= min_block_minutes:
                    free_blocks.append({
                        "start": cursor.isoformat(),
                        "end": day_end.isoformat(),
                        "minutes": gap_minutes,
                    })

        return free_blocks