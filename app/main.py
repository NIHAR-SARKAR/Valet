"""PicoClaw MCP Server main entrypoint.

Architecture:
- FastAPI application with modular routers
- Official MCP SDK (FastMCP) mounted at /mcp via SSE
- APScheduler for background jobs
- WebSocket endpoint for real-time streaming
- SSE endpoint for system events
"""
import time
import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, WebSocket, WebSocketDisconnect, Depends
from fastapi.responses import StreamingResponse, JSONResponse
from starlette.routing import Mount

from app.config import settings
from app.logger import configure_logging, get_logger
from app.auth import verify_token, optional_auth
from app.scheduler import start_scheduler, stop_scheduler
from app.plugin_loader import load_all_fastapi
from app.mcp_server import mcp, init_mcp_plugins
from app.shared.responses import ApiResponse, HealthResponse, MetricsResponse
from app.shared.hardware import get_cpu_temperature
from app.shared.security import audit_log

import psutil

configure_logging()
logger = get_logger("main")

# Track uptime
_boot_time = time.time()
_sse_clients: set[asyncio.Queue] = set()
_ws_clients: set[WebSocket] = set()


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info(f"Starting {settings.app_name}")
    start_scheduler()
    loaded = load_all_fastapi(app)
    mcp_loaded = init_mcp_plugins()
    app.state.modules_loaded = loaded + mcp_loaded
    logger.info(f"Modules loaded: {app.state.modules_loaded}")
    yield
    logger.info("Shutting down")
    stop_scheduler()


app = FastAPI(
    title=settings.app_name,
    version="1.0.0",
    debug=settings.debug,
    lifespan=lifespan,
)

# Mount MCP SSE app at /mcp
app.mount(settings.mcp_mount_path, mcp.sse_app())

# ------------------------------------------------------------------
# Health & Metrics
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
# SSE Streaming (system events)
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
            # Echo with metadata for now; modules can extend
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
        "mcp_endpoint": f"{settings.mcp_mount_path}/sse",
        "websocket": "/ws",
        "events": "/events",
        "health": "/health",
        "metrics": "/metrics",
    }


# ------------------------------------------------------------------
# Module routers loaded by plugin_loader
# ------------------------------------------------------------------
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
