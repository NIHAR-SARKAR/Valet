"""Standard API response models."""
from typing import Any, Generic, TypeVar
from pydantic import BaseModel

T = TypeVar("T")


class ApiResponse(BaseModel, Generic[T]):
    success: bool = True
    data: T | None = None
    message: str | None = None
    error: str | None = None


class HealthResponse(BaseModel):
    status: str
    version: str = "1.0.0"
    uptime_seconds: float
    modules_loaded: list[str]
    memory_percent: float
    cpu_percent: float


class MetricsResponse(BaseModel):
    cpu_percent: float
    memory_percent: float
    disk_percent: float
    temperature_c: float | None
    boot_time: float
