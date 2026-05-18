"""Gmail service with lazy Google API loading."""
import os
from pathlib import Path
from app.config import settings
from app.logger import get_logger
from app.shared.utils import retry

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from app.shared.constants import GOOGLE_CLOUD_SCOPES
        
logger = get_logger("gmail.service")


def _get_credentials():
    """Lazy load Google credentials."""
    try:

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
    except Exception as exc:
        logger.error(f"Failed to load Google credentials: {exc}")
        raise RuntimeError("Google API credentials error") from exc


def _get_service():
    from googleapiclient.discovery import build
    creds = _get_credentials()
    return build("gmail", "v1", credentials=creds, cache_discovery=False)


@retry(max_attempts=2, delay=1.0)
async def list_messages(max_results: int = 10, query: str = "") -> dict:
    """List recent Gmail messages."""
    try:
        service = _get_service()
        result = (
            service.users()
            .messages()
            .list(userId=settings.gmail_user, q=query, maxResults=max_results)
            .execute()
        )
        messages = result.get("messages", [])
        out = []
        for msg in messages:
            detail = (
                service.users()
                .messages()
                .get(userId=settings.gmail_user, id=msg["id"], format="metadata")
                .execute()
            )
            headers = {h["name"]: h["value"] for h in detail.get("payload", {}).get("headers", [])}
            out.append({
                "id": msg["id"],
                "thread_id": msg.get("threadId", ""),
                "snippet": detail.get("snippet", ""),
                "sender": headers.get("From", ""),
                "subject": headers.get("Subject", "No Subject"),
                "date": headers.get("Date", ""),
                "labels": detail.get("labelIds", []),
            })
        return {"messages": out, "next_page_token": result.get("nextPageToken")}
    except Exception as exc:
        logger.error(f"Gmail list failed: {exc}")
        # Graceful fallback: return empty list so the server stays up
        return {"messages": [], "next_page_token": None, "error": str(exc)}
