"""Shared constants."""
from enum import Enum


class ModuleNames(str, Enum):
    GMAIL = "gmail"
    GDRIVE = "gdrive"
    CALENDAR = "calendar"
    SENSORS = "sensors"
    CAMERA = "camera"
    MACHINE = "machine"
    FILESYSTEM = "filesystem"
    NOTIFICATIONS = "notifications"
    AZURE = "azure"


DEFAULT_DB_PATH = "pico_claw.db"
HEALTH_OK = "ok"
HEALTH_DEGRADED = "degraded"
GOOGLE_CLOUD_SCOPES = ["https://www.googleapis.com/auth/gmail.readonly", 
                  "https://www.googleapis.com/auth/drive.readonly",
                  "https://www.googleapis.com/auth/calendar.readonly"]
