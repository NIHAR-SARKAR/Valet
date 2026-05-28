"""Valet MCP Server Configuration"""

from pathlib import Path
from typing import List

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    # ------------------------------------------------------------------
    # Server
    # ------------------------------------------------------------------
    app_name: str = Field("Valet MCP", alias="APP_NAME")
    host: str = Field("0.0.0.0", alias="HOST")
    port: int = Field(9000, alias="PORT")
    debug: bool = Field(False, alias="DEBUG")
    log_level: str = Field("INFO", alias="LOG_LEVEL")

    # ------------------------------------------------------------------
    # Security
    # ------------------------------------------------------------------
    api_token: str = Field(
        "change-me-to-a-secure-random-string",
        alias="API_TOKEN",
    )

    allowed_hosts: str = Field("*", alias="ALLOWED_HOSTS")

    # ------------------------------------------------------------------
    # Paths
    # ------------------------------------------------------------------
    data_dir: Path = Field(
        Path("./app/data"),
        alias="DATA_DIR",
    )

    allowed_shell_commands: str = Field(
        "uptime,df,free,cat,ls,ps,hostname,vcgencmd,pwd,whoami",
        alias="ALLOWED_SHELL_COMMANDS",
    )

    protected_paths: str = Field(
        "/etc,/boot,/dev,/proc,/sys,/root,/var/log",
        alias="PROTECTED_PATHS",
    )

    max_file_size_mb: int = Field(
        10,
        alias="MAX_FILE_SIZE_MB",
    )

    # ------------------------------------------------------------------
    # Google OAuth
    # ------------------------------------------------------------------
    google_credentials_path: Path = Field(
        Path("./app/data/gmail_sarkarnihar93_config.json"),
        alias="GOOGLE_CREDENTIALS_PATH",
    )

    google_token_path: Path = Field(
        Path("./app/data/gmail_token.json"),
        alias="GOOGLE_TOKEN_PATH",
    )

    gmail_user: str = Field("me", alias="GMAIL_USER")
    gdrive_folder_id: str = Field("root", alias="GDRIVE_FOLDER_ID")
    calendar_id: str = Field("primary", alias="CALENDAR_ID")

        # ------------------------------------------------------------------
    # Azure
    # ------------------------------------------------------------------
    azure_subscription_id: str = Field(
        "",
        alias="AZURE_SUBSCRIPTION_ID",
    )

    azure_tenant_id: str = Field(
        "",
        alias="AZURE_TENANT_ID",
    )

    azure_client_id: str = Field(
        "",
        alias="AZURE_CLIENT_ID",
    )

    azure_client_secret: str = Field(
        "",
        alias="AZURE_CLIENT_SECRET",
    )
    # ------------------------------------------------------------------
    # Camera
    # ------------------------------------------------------------------
    camera_resolution: str = Field(
        "1640x1232",
        alias="CAMERA_RESOLUTION",
    )

    camera_format: str = Field(
        "jpeg",
        alias="CAMERA_FORMAT",
    )

    # ------------------------------------------------------------------
    # Scheduler
    # ------------------------------------------------------------------
    scheduler_enabled: bool = Field(
        True,
        alias="SCHEDULER_ENABLED",
    )

    sensor_poll_interval_seconds: int = Field(
        60,
        alias="SENSOR_POLL_INTERVAL_SECONDS",
    )

    # ------------------------------------------------------------------
    # MCP
    # ------------------------------------------------------------------
    mcp_server_name: str = Field(
        "Valet",
        alias="MCP_SERVER_NAME",
    )

    mcp_mount_path: str = Field(
        "/mcp",
        alias="MCP_MOUNT_PATH",
    )

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------
    @property
    def allowed_shell_cmds(self) -> set[str]:
        return {
            cmd.strip()
            for cmd in self.allowed_shell_commands.split(",")
            if cmd.strip()
        }

    @property
    def protected_paths_list(self) -> list[Path]:
        return [
            Path(path.strip())
            for path in self.protected_paths.split(",")
            if path.strip()
        ]

    @property
    def max_file_size_bytes(self) -> int:
        return self.max_file_size_mb * 1024 * 1024


settings = Settings()