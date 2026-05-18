"""Google Drive plugin registration."""
from fastapi import FastAPI
from .router import router


def register(app: FastAPI) -> None:
    app.include_router(router)


def register_mcp(mcp) -> None:
    from . import service

    @mcp.tool()
    async def gdrive_list_files(folder_id: str = "root", page_size: int = 20) -> dict:
        """Lists files from a Google Drive folder via the MCP server, providing results for workflows and automation integration."""
        return await service.list_files(folder_id, page_size)

    @mcp.resource("gdrive://files/{folder_id}")
    async def gdrive_files_resource(folder_id: str) -> str:
        """List files in a Drive folder as text."""
        result = await service.list_files(folder_id, page_size=10)
        files = result.get("files", [])
        lines = [f"- {f['name']} ({f['mime_type']})" for f in files]
        return "\n".join(lines) if lines else "No files found."
