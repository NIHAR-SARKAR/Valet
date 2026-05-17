"""Google Drive FastAPI router."""
from fastapi import APIRouter, Depends
from app.auth import verify_token
from app.shared.responses import ApiResponse
from . import service
from .models import DriveListResponse

router = APIRouter(prefix="/gdrive", tags=["gdrive"])


@router.get("/files", response_model=ApiResponse[DriveListResponse])
async def get_files(folder_id: str | None = None, page_size: int = 20, _token=Depends(verify_token)):
    data = await service.list_files(folder_id, page_size)
    return ApiResponse(success=True, data=data)
