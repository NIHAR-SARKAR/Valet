"""Filesystem module models."""
from pydantic import BaseModel



class FileInfo(BaseModel):
    name: str
    path: str
    size: int
    is_dir: bool
    modified: str


class FileListResponse(BaseModel):
    entries: list[FileInfo]
    path: str


class FileWriteRequest(BaseModel):
    path: str
    content: str
    append: bool = False
