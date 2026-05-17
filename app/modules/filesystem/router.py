"""Filesystem FastAPI router."""
from fastapi import APIRouter, Depends
from app.auth import verify_token
from app.shared.responses import ApiResponse
from . import service
from .models import FileListResponse, FileWriteRequest

router = APIRouter(prefix="/fs", tags=["filesystem"])


@router.get("/list", response_model=ApiResponse[FileListResponse])
async def list_dir(path: str = ".", _token=Depends(verify_token)):
    data = await service.list_directory(path)
    if "error" in data:
        return ApiResponse(success=False, error=data["error"], data=data)
    return ApiResponse(success=True, data=data)


@router.get("/read")
async def read(path: str, _token=Depends(verify_token)):
    data = await service.read_file(path)
    if "error" in data:
        return ApiResponse(success=False, error=data["error"])
    return ApiResponse(success=True, data=data)


@router.post("/write", response_model=ApiResponse[dict])
async def write(req: FileWriteRequest, _token=Depends(verify_token)):
    data = await service.write_file(req.path, req.content, req.append)
    if "error" in data:
        return ApiResponse(success=False, error=data["error"])
    return ApiResponse(success=True, data=data)
