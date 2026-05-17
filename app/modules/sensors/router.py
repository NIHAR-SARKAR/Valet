"""Sensors FastAPI router."""
from fastapi import APIRouter, Depends
from app.auth import verify_token
from app.shared.responses import ApiResponse
from . import service
from .models import SensorSnapshot

router = APIRouter(prefix="/sensors", tags=["sensors"])


@router.get("/snapshot", response_model=ApiResponse[SensorSnapshot])
async def snapshot(_token=Depends(verify_token)):
    data = await service.get_sensor_snapshot()
    return ApiResponse(success=True, data=data)
