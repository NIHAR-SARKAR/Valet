"""Gmail plugin registration."""
from fastapi import FastAPI
from .router import router
from app.logger import get_logger

logger = get_logger("gmail.plugin")


def register(app: FastAPI) -> None:
    app.include_router(router)


def register_mcp(mcp) -> None:
    from . import service

    @mcp.tool()
    async def gmail_list_messages(max_results: int = 10, query: str = "") -> dict:
        """Lists recent Gmail messages using the MCP server, making message data available for workflows and automation."""
        return await service.list_messages(max_results, query)

    @mcp.resource("gmail://inbox")
    async def gmail_inbox_resource() -> str:
        """Latest inbox messages/email as a text resource."""
        result = await service.list_messages(max_results=5)
        msgs = result.get("messages", [])
        lines = [f"- {m['subject']} (from {m['sender']})" for m in msgs]
        return "\n".join(lines) if lines else "Inbox is empty."
