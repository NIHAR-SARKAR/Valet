"""Notifications plugin registration."""
from fastapi import FastAPI
from .router import router


def register(app: FastAPI) -> None:
    app.include_router(router)


def register_mcp(mcp) -> None:
    from . import service

    @mcp.tool()
    async def notifications_create(title: str, body: str, level: str = "info") -> dict:
        """Creates a system notification via the MCP server—forwarding alerts/messages to connected user interfaces or services."""
        return await service.create(title, body, level)

    @mcp.tool()
    async def notifications_list(unread_only: bool = False) -> list[dict]:
        """Lists system notifications through the MCP server, supporting automation and UI workflows."""
        return await service.list_all(unread_only)

    @mcp.resource("notifications://recent")
    async def notifications_recent_resource() -> str:
        """Recent notifications as text."""
        notes = await service.list_all()
        lines = [f"[{n['level'].upper()}] {n['title']}: {n['body']}" for n in notes[:10]]
        return "\n".join(lines) if lines else "No notifications."
