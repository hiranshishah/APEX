"""
Schedule Router
===============
REST endpoints for calendar data.
"""

from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException

from app.models.schedule import WeekSchedule
from app.services.firestore_service import FirestoreService
from app.tools.google_calendar import GoogleCalendarTool
from app.utils.security import get_current_user, get_firestore

router = APIRouter(prefix="/schedule", tags=["schedule"])


@router.get("/week")
async def get_current_week(
    user: dict = Depends(get_current_user),
    firestore: FirestoreService = Depends(get_firestore),
) -> WeekSchedule:
    """Return this week's calendar events with free blocks calculated."""
    user_id = user["sub"]
    token_data = await firestore.get_google_tokens(user_id)
    if not token_data:
        raise HTTPException(status_code=400, detail="Google account not connected")

    calendar = GoogleCalendarTool(token_data)
    today = datetime.utcnow()
    # Start from Monday of the current week
    monday = today - timedelta(days=today.weekday())
    monday = monday.replace(hour=0, minute=0, second=0, microsecond=0)

    return calendar.get_week_events(monday)


@router.get("/events")
async def get_events(
    start: str,
    end: str,
    user: dict = Depends(get_current_user),
    firestore: FirestoreService = Depends(get_firestore),
):
    """Return events between two ISO datetime strings."""
    user_id = user["sub"]
    token_data = await firestore.get_google_tokens(user_id)
    if not token_data:
        raise HTTPException(status_code=400, detail="Google account not connected")

    try:
        start_dt = datetime.fromisoformat(start)
        end_dt = datetime.fromisoformat(end)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid date format. Use ISO 8601.")

    calendar = GoogleCalendarTool(token_data)
    events = calendar.get_events(start_dt, end_dt)
    return [e.model_dump(mode="json") for e in events]
