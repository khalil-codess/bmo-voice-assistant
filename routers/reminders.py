from datetime import datetime

from fastapi import APIRouter
from pydantic import BaseModel

from services import reminders

router = APIRouter(prefix="/reminders", tags=["reminders"])


class CreateReminderRequest(BaseModel):
    text: str
    due_at: datetime


@router.post("/create")
async def create_reminder(request: CreateReminderRequest):
    reminder = reminders.create_reminder(request.text, request.due_at)
    return {"reminder": reminder}


@router.get("/active")
async def get_active_reminders():
    active = reminders.list_active_reminders()
    return {
        "reminders": [
            {
                "id": reminder["id"],
                "text": reminder["text"],
                "due_at": reminder["due_at"].isoformat(),
            }
            for reminder in active
        ]
    }


@router.get("/due")
async def get_due_reminders():
    due = reminders.due_reminders()
    return {
        "reminders": [
            {
                "id": reminder["id"],
                "text": reminder["text"],
                "due_at": reminder["due_at"].isoformat(),
            }
            for reminder in due
        ]
    }
