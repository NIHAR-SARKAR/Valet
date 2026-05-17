"""Calendar module models."""
from pydantic import BaseModel



class CalendarEvent(BaseModel):
    id: str
    summary: str
    start: str
    end: str
    description: str | None = None
    location: str | None = None


class CalendarListResponse(BaseModel):
    events: list[CalendarEvent]
    next_page_token: str | None = None
    time_zone: str = "UTC"
