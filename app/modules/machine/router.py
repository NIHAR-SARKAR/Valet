"""Machine FastAPI router."""
from fastapi import APIRouter, Depends
from app.auth import verify_token
from app.shared.responses import ApiResponse
from . import service
from .models import MachineStats, PowerAction

router = APIRouter(prefix="/machine", tags=["machine"])


@router.get("/stats", response_model=ApiResponse[MachineStats])
async def stats(_token=Depends(verify_token)):
    data = await service.get_stats()
    return ApiResponse(success=True, data=data)


@router.post("/reboot", response_model=ApiResponse[dict])
async def reboot(action: PowerAction, _token=Depends(verify_token)):
    result = await service.reboot(action.delay_seconds, action.confirmed)
    if "error" in result:
        return ApiResponse(success=False, error=result["error"])
    return ApiResponse(success=True, data=result)


@router.post("/shutdown", response_model=ApiResponse[dict])
async def shutdown(action: PowerAction, _token=Depends(verify_token)):
    result = await service.shutdown(action.delay_seconds, action.confirmed)
    if "error" in result:
        return ApiResponse(success=False, error=result["error"])
    return ApiResponse(success=True, data=result)
