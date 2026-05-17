"""Safe filesystem operations."""
import os
import aiofiles
from pathlib import Path
from datetime import datetime, timezone
from app.config import settings
from app.logger import get_logger
from app.shared.security import is_path_safe, audit_log

logger = get_logger("filesystem.service")


def _to_file_info(p: Path) -> dict:
    stat = p.stat()
    return {
        "name": p.name,
        "path": str(p),
        "size": stat.st_size,
        "is_dir": p.is_dir(),
        "modified": datetime.fromtimestamp(stat.st_mtime, tz=timezone.utc).isoformat(),
    }


async def list_directory(target_path: str) -> dict:
    p = Path(target_path).resolve()
    if not is_path_safe(p):
        return {"error": "Access to protected path denied", "entries": [], "path": str(p)}
    if not p.exists():
        return {"error": "Path does not exist", "entries": [], "path": str(p)}
    try:
        entries = [_to_file_info(child) for child in p.iterdir()]
        return {"entries": entries, "path": str(p)}
    except Exception as exc:
        return {"error": str(exc), "entries": [], "path": str(p)}


async def read_file(target_path: str, user: str = "api") -> dict:
    p = Path(target_path).resolve()
    if not is_path_safe(p):
        return {"error": "Access to protected path denied"}
    if not p.is_file():
        return {"error": "Not a file or does not exist"}
    if p.stat().st_size > settings.max_file_size_bytes:
        return {"error": f"File exceeds max size ({settings.max_file_size_mb} MB)"}
    try:
        async with aiofiles.open(p, "r", encoding="utf-8", errors="replace") as f:
            content = await f.read()
        audit_log("file_read", str(p), user)
        return {"path": str(p), "content": content, "size": len(content)}
    except Exception as exc:
        return {"error": str(exc)}


async def write_file(target_path: str, content: str, append: bool, user: str = "api") -> dict:
    p = Path(target_path).resolve()
    if not is_path_safe(p):
        return {"error": "Access to protected path denied"}
    if len(content.encode("utf-8")) > settings.max_file_size_bytes:
        return {"error": f"Content exceeds max size ({settings.max_file_size_mb} MB)"}
    try:
        mode = "a" if append else "w"
        async with aiofiles.open(p, mode, encoding="utf-8") as f:
            await f.write(content)
        audit_log("file_write", str(p), user)
        return {"path": str(p), "bytes_written": len(content.encode("utf-8"))}
    except Exception as exc:
        return {"error": str(exc)}
