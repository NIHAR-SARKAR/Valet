"""In-memory notification service (SQLite-backed in production)."""
import uuid
import time
from datetime import datetime, timezone
from app.logger import get_logger

logger = get_logger("notifications.service")

# In-memory store (lightweight; swap for SQLite if persistence needed)
_store: list[dict] = []


async def create(title: str, body: str, level: str = "info") -> dict:
    note = {
        "id": str(uuid.uuid4())[:8],
        "title": title,
        "body": body,
        "level": level,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "read": False,
    }
    _store.append(note)
    # Keep only last 100 to limit memory
    if len(_store) > 100:
        _store.pop(0)
    logger.info(f"Notification created: {title} ({level})")
    return note


async def list_all(unread_only: bool = False) -> list[dict]:
    notes = [n for n in _store if not unread_only or not n["read"]]
    return list(reversed(notes))


async def mark_read(note_id: str) -> dict | None:
    for n in _store:
        if n["id"] == note_id:
            n["read"] = True
            return n
    return None


async def clear_all() -> dict:
    count = len(_store)
    _store.clear()
    return {"cleared": count}
