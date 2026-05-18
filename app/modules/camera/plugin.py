"""MCP plugin for integrating camera control, enabling snapshot tools, and providing access to the latest image resources."""
from fastapi import FastAPI
from .router import router


def register(app: FastAPI) -> None:
    app.include_router(router)


def register_mcp(mcp) -> None:
    from . import service

    @mcp.tool()
    async def camera_take_snapshot() -> dict:
        """Captures a camera snapshot via the MCP server, enabling automation and remote image capture tools."""
        return await service.take_snapshot()

    @mcp.resource("camera://latest")
    async def camera_latest_resource() -> str:
        """Information about the latest camera snapshot."""
        from pathlib import Path
        from app.config import settings
        files = sorted(settings.data_dir.glob("snapshot_*"), key=lambda p: p.stat().st_mtime, reverse=True)
        if not files:
            return "No snapshots available."
        st = files[0].stat()
        return f"Latest snapshot: {files[0].name} ({st.st_size} bytes)"
