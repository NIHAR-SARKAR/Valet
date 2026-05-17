"""Camera service with lazy picamera2 loading."""
import io
import time
from datetime import datetime, timezone
from pathlib import Path
from app.config import settings
from app.logger import get_logger
from app.shared.hardware import LazyCamera

logger = get_logger("camera.service")


def _parse_resolution(res: str) -> tuple[int, int]:
    w, h = res.lower().split("x")
    return int(w), int(h)


async def take_snapshot() -> dict:
    """Capture a camera snapshot and save to DATA_DIR."""
    Picamera2 = LazyCamera.get()
    if Picamera2 is None:
        logger.error("picamera2 not available")
        return {"error": "picamera2 not available"}

    try:
        camera = Picamera2()
        w, h = _parse_resolution(settings.camera_resolution)
        camera_config = camera.create_still_configuration(main={"size": (w, h)})
        camera.configure(camera_config)
        camera.start()
        time.sleep(0.5)  # Allow AE/AWB to settle

        data = io.BytesIO()
        camera.capture_file(data, format=settings.camera_format)
        camera.stop()
        camera.close()

        ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
        fname = f"snapshot_{ts}.{settings.camera_format}"
        fpath = settings.data_dir / fname
        settings.data_dir.mkdir(parents=True, exist_ok=True)
        fpath.write_bytes(data.getvalue())

        return {
            "filename": fname,
            "path": str(fpath),
            "size_bytes": len(data.getvalue()),
            "format": settings.camera_format,
            "resolution": settings.camera_resolution,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
    except Exception as exc:
        logger.exception("Camera snapshot failed")
        return {"error": str(exc)}
