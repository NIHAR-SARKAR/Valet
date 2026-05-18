"""Google Calendar service."""
from pathlib import Path
from datetime import datetime, timedelta
from app.config import settings
from app.logger import get_logger
from app.shared.utils import retry
from app.shared.constants import GOOGLE_CLOUD_SCOPES

logger = get_logger("calendar.service")


def _get_credentials():
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    from google_auth_oauthlib.flow import InstalledAppFlow
    SCOPES = GOOGLE_CLOUD_SCOPES
    creds = None
    token_path = Path(settings.google_token_path)
    if token_path.exists():
        creds = Credentials.from_authorized_user_file(str(token_path), SCOPES)
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(
                str(settings.google_credentials_path), SCOPES
            )
            creds = flow.run_local_server(port=0)
        token_path.write_text(creds.to_json())
    return creds


def _get_service():
    from googleapiclient.discovery import build
    creds = _get_credentials()
    return build("calendar", "v3", credentials=creds, cache_discovery=False)


@retry(max_attempts=2, delay=1.0)
async def list_events(max_results: int = 10, days_ahead: int = 7) -> dict:
    try:
        service = _get_service()
        now = datetime.utcnow().isoformat() + "Z"
        later = (datetime.utcnow() + timedelta(days=days_ahead)).isoformat() + "Z"
        results = (
            service.events()
            .list(
                calendarId=settings.calendar_id,
                timeMin=now,
                timeMax=later,
                maxResults=max_results,
                singleEvents=True,
                orderBy="startTime",
            )
            .execute()
        )
        items = results.get("items", [])
        return {
            "events": [
                {
                    "id": e["id"],
                    "summary": e.get("summary", "No Title"),
                    "start": e.get("start", {}).get("dateTime", e.get("start", {}).get("date", "")),
                    "end": e.get("end", {}).get("dateTime", e.get("end", {}).get("date", "")),
                    "description": e.get("description"),
                    "location": e.get("location"),
                }
                for e in items
            ],
            "next_page_token": results.get("nextPageToken"),
            "time_zone": results.get("timeZone", "UTC"),
        }
    except Exception as exc:
        logger.error(f"Calendar list failed: {exc}")
        return {"events": [], "next_page_token": None, "time_zone": "UTC", "error": str(exc)}
