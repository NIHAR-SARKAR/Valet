"""Google Drive module models."""
from pydantic import BaseModel



class DriveFile(BaseModel):
    id: str
    name: str
    mime_type: str
    modified_time: str
    size: int | None = None


class DriveListResponse(BaseModel):
    files: list[DriveFile]
    next_page_token: str | None = None
