"""Hardware abstraction with graceful fallbacks for non-Pi systems."""
import os
from app.logger import get_logger

logger = get_logger("hardware")


def get_cpu_temperature() -> float | None:
    """Read CPU temperature (°C) from thermal zone."""
    thermal_paths = [
        "/sys/class/thermal/thermal_zone0/temp",
        "/sys/class/thermal/thermal_zone1/temp",
    ]
    for path in thermal_paths:
        try:
            with open(path, "r") as f:
                raw = f.read().strip()
                return int(raw) / 1000.0
        except Exception:
            continue
    return None


def get_gpu_temperature() -> float | None:
    """Read GPU temperature via vcgencmd if available."""
    import subprocess
    try:
        out = subprocess.check_output(["vcgencmd", "measure_temp"], text=True, timeout=5)
        # temp=42.3'C
        return float(out.strip().replace("temp=", "").replace("'C", ""))
    except Exception:
        return None


def is_raspberry_pi() -> bool:
    """Heuristic to detect Raspberry Pi hardware."""
    try:
        with open("/proc/device-tree/model", "r") as f:
            model = f.read()
            return "Raspberry Pi" in model
    except Exception:
        pass
    try:
        with open("/proc/cpuinfo", "r") as f:
            return "BCM" in f.read()
    except Exception:
        return False


class LazyGPIO:
    """Lazy loader for gpiozero to avoid import overhead on non-Pi."""
    _instance = None

    @classmethod
    def get(cls):
        if cls._instance is None:
            try:
                from gpiozero import CPUTemperature, LoadAverage
                cls._instance = {"cpu_temp": CPUTemperature, "load": LoadAverage}
                logger.info("gpiozero loaded")
            except Exception as exc:
                logger.warning(f"gpiozero unavailable: {exc}")
                cls._instance = {}
        return cls._instance


class LazyCamera:
    """Lazy loader for picamera2."""
    _picam = None

    @classmethod
    def get(cls):
        if cls._picam is None:
            try:
                from picamera2 import Picamera2
                cls._picam = Picamera2
                logger.info("picamera2 loaded")
            except Exception as exc:
                logger.warning(f"picamera2 unavailable: {exc}")
                cls._picam = None
        return cls._picam
