"""Gmail module models."""
from pydantic import BaseModel



class GmailMessage(BaseModel):
    id: str
    thread_id: str
    snippet: str
    sender: str
    subject: str
    date: str
    labels: list[str]


class GmailListResponse(BaseModel):
    messages: list[GmailMessage]
    next_page_token: str | None = None
