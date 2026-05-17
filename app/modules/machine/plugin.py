"""Machine plugin registration."""
from fastapi import FastAPI
from .router import router


def register(app: FastAPI) -> None:
    app.include_router(router)


def register_mcp(mcp) -> None:
    from . import service

    @mcp.tool()
    async def machine_get_stats() -> dict:
        """Get machine CPU, memory, disk, and temperature stats."""
        return await service.get_stats()

    @mcp.tool()
    async def machine_reboot(delay_seconds: int = 5, confirmed: bool = False) -> str:
        """Reboot the Raspberry Pi. Must set confirmed=true."""
        result = await service.reboot(delay_seconds, confirmed)
        return result.get("message") or result.get("error", "Unknown")

    @mcp.tool()
    async def machine_shutdown(delay_seconds: int = 5, confirmed: bool = False) -> str:
        """Shutdown the Raspberry Pi. Must set confirmed=true."""
        result = await service.shutdown(delay_seconds, confirmed)
        return result.get("message") or result.get("error", "Unknown")

    @mcp.resource("machine://stats")
    async def machine_stats_resource() -> str:
        """Machine statistics as a text resource."""
        stats = await service.get_stats()
        lines = [
            f"CPU: {stats['cpu_percent']}%",
            f"Memory: {stats['memory_percent']}%",
            f"Disk: {stats['disk_percent']}%",
            f"Temperature: {stats['temperature_c']}°C" if stats['temperature_c'] else "Temperature: N/A",
        ]
        return "\n".join(lines)
