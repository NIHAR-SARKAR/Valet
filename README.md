# Valet MCP Server

A lightweight, modular MCP (Model Context Protocol) server platform built for **Raspberry Pi Zero 2 W** and **Valet** hardware. Runs under system Python with minimal overhead.

## Features

| Feature                         | Status |
| ------------------------------- | ------ |
| MCP Tools / Resources / Prompts | ✅     |
| FastAPI REST API                | ✅     |
| Gmail polling                   | ✅     |
| Google Drive file listing       | ✅     |
| Google Calendar event listing   | ✅     |
| Camera snapshots                | ✅     |
| GPIO / sensor monitoring        | ✅     |
| CPU temperature                 | ✅     |
| Machine stats (CPU/RAM/disk)    | ✅     |
| Safe file manager               | ✅     |
| Safe reboot / shutdown          | ✅     |
| APScheduler jobs                | ✅     |
| SSE streaming                   | ✅     |
| WebSocket streaming             | ✅     |
| Health & metrics endpoints      | ✅     |
| Token auth & audit logging      | ✅     |
| systemd service                 | ✅     |

## Architecture

```
┌─────────────────────────────────────────────┐
│           FastAPI Application               │
│  ┌─────────┐  ┌─────────┐  ┌─────────────┐  │
│  │  REST   │  │   SSE   │  │  WebSocket  │  │
│  │ Routers │  │ /events │  │    /ws      │  │
│  └────┬────┘  └────┬────┘  └─────┬───────┘  │
│       └─────────────┴─────────────┘          │
│                    │                         │
│         ┌──────────┴──────────┐              │
│         │   Plugin Loader     │              │
│         │  (auto-discovery)   │              │
│         └──────────┬──────────┘              │
│    ┌───────────────┼───────────────┐          │
│    ▼               ▼               ▼          │
│ ┌──────┐    ┌────────┐    ┌──────────┐       │
│ │gmail │    │camera  │    │machine   │ ...   │
│ │gdrive│    │sensors │    │filesystem│       │
│ └──────┘    └────────┘    └──────────┘       │
│                                              │
│  ┌──────────────────────────────────────┐    │
│  │  MCP Server (FastMCP) mounted at    │    │
│  │  /mcp via SSE transport             │    │
│  └──────────────────────────────────────┘    │
└─────────────────────────────────────────────┘
```

## Quick Start

### 1. Clone & Setup

```bash
git clone <repo-url> pico-claw-mcp
cd pico-claw-mcp
bash scripts/setup.sh
```

### 2. Configure

```bash
cp .env.example .env
nano .env
```

**Minimum required changes:**

```ini
API_TOKEN=your-very-secret-token-here
```

### 3. Run

**Development:**

```bash
make dev
```

**Production (systemd):**

```bash
make install
sudo systemctl start pico-claw-mcp
sudo systemctl status pico-claw-mcp
```

## API Examples

### Health Check (no auth)

```bash
curl http://localhost:9000/health
```

### Machine Stats

```bash
curl -H "Authorization: Bearer $API_TOKEN"   http://localhost:9000/machine/stats
```

### Take Camera Snapshot

```bash
curl -X POST -H "Authorization: Bearer $API_TOKEN"   http://localhost:9000/camera/snapshot
```

### List Gmail Messages

```bash
curl -H "Authorization: Bearer $API_TOKEN"   "http://localhost:9000/gmail/messages?max_results=5"
```

### Safe Reboot

```bash
curl -X POST -H "Authorization: Bearer $API_TOKEN"   -H "Content-Type: application/json"   -d '{"action":"reboot","delay_seconds":10,"confirmed":true}'   http://localhost:9000/machine/reboot
```

### Read File

```bash
curl -H "Authorization: Bearer $API_TOKEN"   "http://localhost:9000/fs/read?path=/home/pi/test.txt"
```

## MCP Examples

The MCP server is mounted at `/mcp/sse`.

### Connect with an MCP Client

```python
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

# Or use SSE transport directly
async with sse_client("http://localhost:9000/mcp/sse") as (read, write):
    async with ClientSession(read, write) as session:
        await session.initialize()

        # Call a tool
        result = await session.call_tool("machine_get_stats", {})
        print(result)

        # Read a resource
        resource = await session.read_resource("system://health")
        print(resource)
```

### Available MCP Tools

| Tool                   | Description                |
| ---------------------- | -------------------------- |
| `get_system_info`      | Basic device info          |
| `get_machine_stats`    | CPU, memory, disk, temp    |
| `read_cpu_temperature` | CPU temperature only       |
| `safe_reboot`          | Reboot with confirmation   |
| `safe_shutdown`        | Shutdown with confirmation |
| `gmail_list_messages`  | List Gmail messages        |
| `gdrive_list_files`    | List Drive files           |
| `calendar_list_events` | List Calendar events       |
| `camera_take_snapshot` | Capture image              |
| `sensors_snapshot`     | Read all sensors           |
| `fs_read_file`         | Read file content          |
| `fs_list_directory`    | List directory             |
| `fs_write_file`        | Write file content         |
| `notifications_create` | Create notification        |
| `notifications_list`   | List notifications         |

### Available MCP Resources

| Resource                     | Description           |
| ---------------------------- | --------------------- |
| `system://health`            | System health text    |
| `system://temperature`       | CPU temperature text  |
| `gmail://inbox`              | Latest inbox messages |
| `gdrive://files/{folder_id}` | Drive file list       |
| `calendar://upcoming`        | Upcoming events       |
| `sensors://current`          | Sensor readings       |
| `camera://latest`            | Latest snapshot info  |
| `machine://stats`            | Machine stats text    |
| `notifications://recent`     | Recent notifications  |

### Available MCP Prompts

| Prompt                     | Description              |
| -------------------------- | ------------------------ |
| `debug_system_issue`       | Debug a system error log |
| `review_automation_script` | Review a shell script    |

## WebSocket & SSE

### WebSocket (`/ws`)

```javascript
const ws = new WebSocket("ws://localhost:9000/ws");
ws.onmessage = (e) => console.log(JSON.parse(e.data));
ws.send("hello");
```

### SSE (`/events`)

```javascript
const es = new EventSource("http://localhost:9000/events", {
  headers: { Authorization: "Bearer TOKEN" },
});
es.onmessage = (e) => console.log(e.data);
```

## Project Structure

```
pico-claw-mcp/
├── app/
│   ├── main.py              # FastAPI entrypoint + lifespan
│   ├── config.py            # Pydantic settings
│   ├── auth.py              # Bearer token auth
│   ├── logger.py            # structlog configuration
│   ├── scheduler.py         # APScheduler wrapper
│   ├── plugin_loader.py     # Dynamic module discovery
│   ├── mcp_server.py        # FastMCP server instance
│   ├── modules/             # Pluggable modules
│   │   ├── gmail/
│   │   ├── gdrive/
│   │   ├── calendar/
│   │   ├── sensors/
│   │   ├── camera/
│   │   ├── machine/
│   │   ├── filesystem/
│   │   └── notifications/
│   └── shared/              # Common utilities
│       ├── shell.py
│       ├── hardware.py
│       ├── security.py
│       ├── responses.py
│       ├── utils.py
│       └── constants.py
├── scripts/
│   ├── setup.sh             # Raspberry Pi setup
│   └── install.sh           # systemd install
├── tests/
│   └── test_basic.py
├── requirements.txt
├── Makefile
├── pico-claw-mcp.service    # systemd unit
├── .env.example
└── README.md
```

## Adding a New Module

Create a new folder under `app/modules/my_module/` with:

```python
# models.py   → Pydantic models
# service.py  → Business logic
# router.py   → FastAPI routes
# plugin.py   → Registration hooks
```

**plugin.py template:**

```python
from fastapi import FastAPI
from .router import router

def register(app: FastAPI) -> None:
    app.include_router(router)

def register_mcp(mcp) -> None:
    @mcp.tool()
    async def my_tool() -> str:
        """Tool description."""
        return "Hello from my module!"
```

Add the module name to `app/shared/constants.py` → `ModuleNames` enum.

## Security

- **Token authentication** on all sensitive endpoints
- **Audit logging** for shell execution, file access, reboot/shutdown
- **Shell allowlist** — only pre-approved commands
- **Protected paths** — block access to `/etc`, `/boot`, `/dev`, etc.
- **File size limits** — configurable max file size
- **Rate limiting** ready via `shared/utils.py`

## Raspberry Pi Optimization

- Single worker (`--workers 1`) to minimize RAM
- Lazy loading of `gpiozero` and `picamera2`
- Graceful fallbacks when hardware libraries are missing
- `aiofiles` for non-blocking file I/O
- Async subprocess for safe shell execution
- In-memory notification store (no SQLite overhead by default)

## Troubleshooting

**Permission denied on camera/GPIO:**

```bash
sudo usermod -a -G video,gpio pi
```

**Service fails to start:**

```bash
sudo journalctl -u pico-claw-mcp -n 50 --no-pager
```

**Port already in use:**

```bash
sudo lsof -i :9000
```

## License

MIT
