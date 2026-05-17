"""Camera FastAPI router."""
from fastapi import APIRouter, Depends
from fastapi.responses import FileResponse
from app.auth import verify_token
from app.shared.responses import ApiResponse
from . import service
from .models import CameraSnapshot

router = APIRouter(prefix="/camera", tags=["camera"])


@router.post("/snapshot", response_model=ApiResponse[CameraSnapshot])
async def snapshot(_token=Depends(verify_token)):
    data = await service.take_snapshot()
    if "error" in data:
        return ApiResponse(success=False, error=data["error"])
    return ApiResponse(success=True, data=data)


@router.get("/latest")
async def latest_image(_token=Depends(verify_token)):
    """Return the most recent snapshot image."""
    from pathlib import Path
    from app.config import settings
    files = sorted(settings.data_dir.glob("snapshot_*"), key=lambda p: p.stat().st_mtime, reverse=True)
    if not files:
        return ApiResponse(success=False, error="No snapshots available")
    return FileResponse(files[0], media_type=f"image/{settings.camera_format}")
