"""Notifications module models."""
from pydantic import BaseModel



class Notification(BaseModel):
    id: str
    title: str
    body: str
    level: str = "info"  # info, warning, error
    timestamp: str
    read: bool = False
