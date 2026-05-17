"""Camera module models."""
from pydantic import BaseModel


class CameraSnapshot(BaseModel):
    filename: str
    path: str
    size_bytes: int
    format: str
    resolution: str
    timestamp: str
