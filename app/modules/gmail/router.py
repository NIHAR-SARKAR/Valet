"""Gmail FastAPI router."""
from fastapi import APIRouter, Depends
from app.auth import verify_token
from app.shared.responses import ApiResponse
from . import service
from .models import GmailListResponse

router = APIRouter(prefix="/gmail", tags=["gmail"])


@router.get("/messages", response_model=ApiResponse[GmailListResponse])
async def get_messages(max_results: int = 10, query: str = "", _token=Depends(verify_token)):
    data = await service.list_messages(max_results=max_results, query=query)
    return ApiResponse(success=True, data=data)
