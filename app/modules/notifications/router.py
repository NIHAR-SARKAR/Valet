"""Notifications FastAPI router."""
from fastapi import APIRouter, Depends
from app.auth import verify_token, optional_auth
from app.shared.responses import ApiResponse
from . import service
from .models import Notification

router = APIRouter(prefix="/notifications", tags=["notifications"])


@router.get("/list", response_model=ApiResponse[list[Notification]])
async def list_notes(unread_only: bool = False, _token=Depends(verify_token)):
    data = await service.list_all(unread_only)
    return ApiResponse(success=True, data=data)


@router.post("/create", response_model=ApiResponse[Notification])
async def create_note(title: str, body: str, level: str = "info", _token=Depends(verify_token)):
    data = await service.create(title, body, level)
    return ApiResponse(success=True, data=data)


@router.post("/read/{note_id}", response_model=ApiResponse[Notification | None])
async def read_note(note_id: str, _token=Depends(verify_token)):
    data = await service.mark_read(note_id)
    return ApiResponse(success=True, data=data)


@router.delete("/clear", response_model=ApiResponse[dict])
async def clear_notes(_token=Depends(verify_token)):
    data = await service.clear_all()
    return ApiResponse(success=True, data=data)
