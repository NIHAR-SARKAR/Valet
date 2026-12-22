"""Valet MCP Server — 404 POST fix."""

import time
import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, WebSocket, WebSocketDisconnect, Depends
from fastapi.responses import StreamingResponse
import psutil

from app.config import settings
from app.logger import configure_logging, get_logger
from app.auth import verify_token
from app.scheduler import start_scheduler, stop_scheduler
from app.plugin_loader import load_all_fastapi
from app.mcp_server import mcp, init_mcp_plugins
from app.shared.responses import ApiResponse, HealthResponse, MetricsResponse
from app.shared.hardware import get_cpu_temperature

configure_logging()
logger = get_logger("main")

_boot_time = time.time()
_sse_clients: set[asyncio.Queue] = set()
_ws_clients: set[WebSocket] = set()


# ═══════════════════════════════════════════════════════════════════
# FIX: ASGI wrapper that normalizes empty mount paths to "/"
# Starlette Mount strips "/mcp" → sub-app sees "" instead of "/"
# ═══════════════════════════════════════════════════════════════════
class MCPPathFix:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope.get("type") in ("http", "websocket"):
            # When mounted at "/mcp", exact "/mcp" requests give path=""
            # The MCP app expects path="/" for its root route
            if scope.get("path") == "":
                scope["path"] = "/"
        await self.app(scope, receive, send)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info(f"Starting {settings.app_name}")
    start_scheduler()
    loaded = load_all_fastapi(app)
    mcp_loaded = init_mcp_plugins()
    app.state.modules_loaded = loaded + mcp_loaded
    logger.info(f"Modules loaded: {app.state.modules_loaded}")

    # Run the MCP session manager
    async with mcp.session_manager.run():
        yield

    logger.info("Shutting down")
    stop_scheduler()


app = FastAPI(
    title=settings.app_name,
    version="1.0.0",
    debug=settings.debug,
    lifespan=lifespan,
)

# ═══════════════════════════════════════════════════════════════════
# Normalize bare "/mcp" → "/mcp/" internally (no 307 redirect).
# Starlette's Mount("/mcp") would otherwise answer a bare "/mcp" with a
# 307 Temporary Redirect to "/mcp/". Clients whose transport does not
# follow that redirect on POST (e.g. Goose / Rust rmcp) then fail the
# discover request. Rewriting the path here handles both forms directly.
# ═══════════════════════════════════════════════════════════════════
@app.middleware("http")
async def _normalize_mcp_slash(request: Request, call_next):
    if request.scope.get("path") == "/mcp":
        request.scope["path"] = "/mcp/"
    return await call_next(request)


# ═══════════════════════════════════════════════════════════════════
# Mount MCP with the path fix wrapper
# ═══════════════════════════════════════════════════════════════════
mcp.settings.streamable_http_path = "/"   # Handle at root of mount
app.mount("/mcp", MCPPathFix(mcp.streamable_http_app()))

# ------------------------------------------------------------------
# Health & Metrics (keep your existing routes)
# ------------------------------------------------------------------
@app.get("/health", response_model=ApiResponse[HealthResponse])
async def health(request: Request):
    mem = psutil.virtual_memory()
    loaded = getattr(request.app.state, "modules_loaded", [])
    data = HealthResponse(
        status="ok",
        uptime_seconds=round(time.time() - _boot_time, 1),
        modules_loaded=loaded,
        memory_percent=mem.percent,
        cpu_percent=psutil.cpu_percent(interval=0.1),
    )
    return ApiResponse(success=True, data=data)


@app.get("/metrics", response_model=ApiResponse[MetricsResponse])
async def metrics(_token: str = Depends(verify_token)):
    data = MetricsResponse(
        cpu_percent=psutil.cpu_percent(interval=0.5),
        memory_percent=psutil.virtual_memory().percent,
        disk_percent=psutil.disk_usage("/").percent,
        temperature_c=get_cpu_temperature(),
        boot_time=_boot_time,
    )
    return ApiResponse(success=True, data=data)


# ------------------------------------------------------------------
# SSE Streaming (system events — NOT MCP transport)
# ------------------------------------------------------------------
async def event_generator():
    queue: asyncio.Queue = asyncio.Queue()
    _sse_clients.add(queue)
    try:
        while True:
            msg = await queue.get()
            yield f"data: {msg}\n\n"
    except asyncio.CancelledError:
        pass
    finally:
        _sse_clients.discard(queue)


@app.get("/events")
async def events_stream(request: Request, _token: str = Depends(verify_token)):
    return StreamingResponse(event_generator(), media_type="text/event-stream")


async def broadcast_event(message: str) -> None:
    dead = set()
    for q in _sse_clients:
        try:
            q.put_nowait(message)
        except Exception:
            dead.add(q)
    for q in dead:
        _sse_clients.discard(q)


# ------------------------------------------------------------------
# WebSocket Endpoint
# ------------------------------------------------------------------
@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    _ws_clients.add(websocket)
    logger.info(f"WebSocket connected: {websocket.client}")
    try:
        while True:
            data = await websocket.receive_text()
            await websocket.send_json({
                "type": "echo",
                "received": data,
                "clients": len(_ws_clients),
            })
    except WebSocketDisconnect:
        logger.info("WebSocket disconnected")
    finally:
        _ws_clients.discard(websocket)


# ------------------------------------------------------------------
# Root
# ------------------------------------------------------------------
@app.get("/")
async def root():
    return {
        "name": settings.app_name,
        "mcp_endpoint": "/mcp",
        "websocket": "/ws",
        "events": "/events",
        "health": "/health",
        "metrics": "/metrics",
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.debug,
        log_level=settings.log_level.lower(),
        access_log=settings.debug,
    )