"""Machine module models."""
from pydantic import BaseModel


class MachineStats(BaseModel):
    cpu_percent: float
    memory_percent: float
    disk_percent: float
    temperature_c: float | None
    boot_time: float
    load_avg_1m: float | None
    processes: int


class PowerAction(BaseModel):
    action: str  # reboot or shutdown
    delay_seconds: int = 5
    confirmed: bool = False
