"""MCP plugin for integrating Google Calendar functions, providing event listing and event resource access."""
from fastapi import FastAPI
from .router import router


def register(app: FastAPI) -> None:
    app.include_router(router)


def register_mcp(mcp) -> None:
    from . import service

    @mcp.tool()
    async def calendar_list_events(max_results: int = 10, days_ahead: int = 7) -> dict:
        """Lists upcoming events from Google Calendar for the MCP server, returning events as a dictionary for automation or workflow integration."""
        return await service.list_events(max_results, days_ahead)

    @mcp.resource("calendar://upcoming")
    async def calendar_upcoming_resource() -> str:
        """Upcoming events as a readable list."""
        result = await service.list_events(max_results=5, days_ahead=7)
        events = result.get("events", [])
        lines = [f"- {e['summary']} at {e['start']}" for e in events]
        return "\n".join(lines) if lines else "No upcoming events."
