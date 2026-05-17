"""Calendar FastAPI router."""
from fastapi import APIRouter, Depends
from app.auth import verify_token
from app.shared.responses import ApiResponse
from . import service
from .models import CalendarListResponse

router = APIRouter(prefix="/calendar", tags=["calendar"])


@router.get("/events", response_model=ApiResponse[CalendarListResponse])
async def get_events(max_results: int = 10, days_ahead: int = 7, _token=Depends(verify_token)):
    data = await service.list_events(max_results, days_ahead)
    return ApiResponse(success=True, data=data)
