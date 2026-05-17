"""Machine monitoring and power management."""
import os
import time
import asyncio
import psutil
from app.config import settings
from app.logger import get_logger
from app.shared.hardware import get_cpu_temperature, get_gpu_temperature
from app.shared.security import audit_log

logger = get_logger("machine.service")


async def get_stats() -> dict:
    """Get comprehensive machine statistics."""
    load_avg = os.getloadavg() if hasattr(os, "getloadavg") else None
    return {
        "cpu_percent": psutil.cpu_percent(interval=0.5),
        "memory_percent": psutil.virtual_memory().percent,
        "disk_percent": psutil.disk_usage("/").percent,
        "temperature_c": get_cpu_temperature(),
        "boot_time": psutil.boot_time(),
        "load_avg_1m": load_avg[0] if load_avg else None,
        "processes": len(psutil.pids()),
    }


async def reboot(delay_seconds: int, confirmed: bool, user: str = "api") -> dict:
    if not confirmed:
        return {"error": "Reboot requires confirmed=true"}
    audit_log("reboot", f"delay={delay_seconds}s", user)
    logger.warning(f"Rebooting system in {delay_seconds}s (user={user})")
    await asyncio.sleep(delay_seconds)
    os.system("sudo shutdown -r now")
    return {"message": "Reboot initiated"}


async def shutdown(delay_seconds: int, confirmed: bool, user: str = "api") -> dict:
    if not confirmed:
        return {"error": "Shutdown requires confirmed=true"}
    audit_log("shutdown", f"delay={delay_seconds}s", user)
    logger.warning(f"Shutting down system in {delay_seconds}s (user={user})")
    await asyncio.sleep(delay_seconds)
    os.system("sudo shutdown -h now")
    return {"message": "Shutdown initiated"}
