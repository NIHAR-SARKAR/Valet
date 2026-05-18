"""Google Drive service."""
from pathlib import Path
from app.config import settings
from app.logger import get_logger
from app.shared.utils import retry
from app.shared.constants import GOOGLE_CLOUD_SCOPES

logger = get_logger("gdrive.service")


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
    return build("drive", "v3", credentials=creds, cache_discovery=False)


@retry(max_attempts=2, delay=1.0)
async def list_files(folder_id: str | None = None, page_size: int = 20) -> dict:
    try:
        service = _get_service()
        fid = folder_id or settings.gdrive_folder_id
        results = (
            service.files()
            .list(
                q=f"'{fid}' in parents and trashed=false",
                pageSize=page_size,
                fields="nextPageToken, files(id, name, mimeType, modifiedTime, size)",
            )
            .execute()
        )
        files = results.get("files", [])
        return {
            "files": [
                {
                    "id": f["id"],
                    "name": f["name"],
                    "mime_type": f["mimeType"],
                    "modified_time": f.get("modifiedTime", ""),
                    "size": int(f["size"]) if f.get("size") else None,
                }
                for f in files
            ],
            "next_page_token": results.get("nextPageToken"),
        }
    except Exception as exc:
        logger.error(f"Drive list failed: {exc}")
        return {"files": [], "next_page_token": None, "error": str(exc)}
