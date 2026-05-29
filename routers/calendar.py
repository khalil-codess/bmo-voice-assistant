from datetime import datetime

from fastapi import APIRouter
from pydantic import BaseModel

from services import calendar

router = APIRouter(prefix="/calendar", tags=["calendar"])


class CreateCalendarEventRequest(BaseModel):
    title: str
    start: datetime
    remind_minutes: int = 10


@router.get("/today")
async def get_today_events():
    events = await calendar.today_events()
    return {
        "events": [
            {
                "id": event.get("id", ""),
                "title": event["title"],
                "start": event["start"].isoformat(),
                "remind_minutes": event.get("remind_minutes"),
                "source": event.get("source", "local"),
            }
            for event in events
        ]
    }


@router.post("/create")
async def create_calendar_event(request: CreateCalendarEventRequest):
    event = calendar.create_event(
        title=request.title,
        start=request.start,
        remind_minutes=request.remind_minutes,
    )
    return {"event": event}


@router.get("/reminders")
async def get_due_reminders():
    reminders = calendar.due_reminders()
    return {
        "reminders": [
            {
                "id": event.get("id", ""),
                "title": event["title"],
                "start": event["start"].isoformat(),
                "remind_minutes": event.get("remind_minutes"),
            }
            for event in reminders
        ]
    }
