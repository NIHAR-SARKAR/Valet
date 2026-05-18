"""Sensors plugin registration."""
from fastapi import FastAPI
from .router import router
from app.scheduler import add_job, IntervalTrigger
from app.config import settings


def register(app: FastAPI) -> None:
    app.include_router(router)


def register_mcp(mcp) -> None:
    from . import service

    @mcp.tool()
    async def sensors_snapshot() -> dict:
        """Retrieves current sensor readings using the MCP server, exposing device data for automation and monitoring."""
        return await service.get_sensor_snapshot()

    @mcp.resource("sensors://current")
    async def sensors_current_resource() -> str:
        """Current sensor readings as text."""
        result = await service.get_sensor_snapshot()
        lines = [f"{r['name']}: {r['value']}{r['unit']}" for r in result.get("readings", [])]
        return "\n".join(lines) if lines else "No sensors available."
