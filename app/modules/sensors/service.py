"""Sensor monitoring service with lazy hardware loading."""
import time
from datetime import datetime, timezone
from app.config import settings
from app.logger import get_logger
from app.shared.hardware import LazyGPIO, is_raspberry_pi, get_cpu_temperature

logger = get_logger("sensors.service")


def _read_gpio_sensors() -> list[dict]:
    """Read sensors via gpiozero if available."""
    readings = []
    gpio = LazyGPIO.get()
    if not gpio:
        return readings
    try:
        cpu_temp_cls = gpio.get("cpu_temp")
        if cpu_temp_cls:
            t = cpu_temp_cls()
            readings.append({"name": "cpu_temp", "value": t.temperature, "unit": "°C"})
    except Exception as exc:
        logger.debug(f"gpiozero sensor error: {exc}")
    return readings


async def get_sensor_snapshot() -> dict:
    """Collect all available sensor readings."""
    ts = datetime.now(timezone.utc).isoformat()
    readings = []

    # CPU temperature (always try)
    temp = get_cpu_temperature()
    if temp is not None:
        readings.append({"name": "cpu_temp", "value": round(temp, 2), "unit": "°C", "timestamp": ts})

    # GPIO sensors
    for r in _read_gpio_sensors():
        r["timestamp"] = ts
        readings.append(r)

    return {"readings": readings, "source": "gpiozero" if is_raspberry_pi() else "sysfs"}
