"""Filesystem plugin registration."""
from fastapi import FastAPI
from .router import router


def register(app: FastAPI) -> None:
    app.include_router(router)


def register_mcp(mcp) -> None:
    from . import service

    @mcp.tool()
    async def fs_read_file(path: str) -> str:
        """Reads a text file from the filesystem for the MCP server, providing automation-friendly error reporting."""
        result = await service.read_file(path)
        if "error" in result:
            return f"Error: {result['error']}"
        return result["content"]

    @mcp.tool()
    async def fs_list_directory(path: str = ".") -> str:
        """Lists directory contents for the MCP server, enabling file browsing and workflow actions with permission/error handling."""
        result = await service.list_directory(path)
        if "error" in result:
            return f"Error: {result['error']}"
        lines = [f"{'[D]' if e['is_dir'] else '[F]'} {e['name']} ({e['size']} bytes)" for e in result["entries"]]
        return "\n".join(lines) if lines else "Directory is empty."

    @mcp.tool()
    async def fs_write_file(path: str, content: str, append: bool = False) -> str:
        """Writes text content to a file via the MCP server, supporting create, overwrite, and append actions with safety checks."""
        result = await service.write_file(path, content, append)
        if "error" in result:
            return f"Error: {result['error']}"
        return f"Written {result['bytes_written']} bytes to {path}"
