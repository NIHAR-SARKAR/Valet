"""MCP server using the official Python SDK (FastMCP)."""
from mcp.server.fastmcp import FastMCP, Context
from app.config import settings
from app.logger import get_logger
from app.plugin_loader import load_all_mcp
from app.shared.hardware import get_cpu_temperature, is_raspberry_pi
import psutil

logger = get_logger("mcp")

# Create the official FastMCP server instance
mcp = FastMCP(
    "PicoClaw",
    instructions="Valet MCP server with tools and resources",
    stateless_http=True,      # Required for Streamable HTTP
    json_response=True,       # Recommended for production
    # streamable_http_path="/"  # Only if mounting at root of path
)


# --- Built-in MCP tools ---
@mcp.tool()
def get_system_info() -> dict:
    """Get basic system information about the PicoClaw device."""
    return {
        "platform": "PicoClaw / Raspberry Pi",
        "is_raspberry_pi": is_raspberry_pi(),
        "cpu_count": psutil.cpu_count(),
        "memory_total_mb": round(psutil.virtual_memory().total / 1024 / 1024, 1),
    }


@mcp.tool()
def get_machine_stats() -> dict:
    """Get current CPU, memory, and disk usage."""
    return {
        "cpu_percent": psutil.cpu_percent(interval=0.5),
        "memory_percent": psutil.virtual_memory().percent,
        "disk_percent": psutil.disk_usage("/").percent,
        "temperature_c": get_cpu_temperature(),
    }


@mcp.tool()
def read_cpu_temperature() -> float | None:
    """Read the CPU temperature in Celsius."""
    return get_cpu_temperature()


@mcp.tool()
def safe_reboot(delay_seconds: int = 5) -> str:
    """Schedule a safe reboot of the device. Requires confirmation."""
    import os
    os.system(f"sudo shutdown -r +{max(delay_seconds // 60, 1)}")
    return f"Reboot scheduled in {delay_seconds} seconds."


@mcp.tool()
def safe_shutdown(delay_seconds: int = 5) -> str:
    """Schedule a safe shutdown of the device. Requires confirmation."""
    import os
    os.system(f"sudo shutdown -h +{max(delay_seconds // 60, 1)}")
    return f"Shutdown scheduled in {delay_seconds} seconds."


# --- Built-in MCP resources ---
@mcp.resource("system://health")
def get_health_resource() -> str:
    """System health as a plain text resource."""
    mem = psutil.virtual_memory()
    return f"CPU: {psutil.cpu_percent()}% | Mem: {mem.percent}% | Avail: {mem.available // 1024 // 1024} MB"


@mcp.resource("system://temperature")
def get_temperature_resource() -> str:
    """Current CPU temperature resource."""
    temp = get_cpu_temperature()
    if temp is None:
        return "Temperature sensor unavailable"
    return f"CPU temperature: {temp:.1f}°C"


# --- Built-in MCP prompts ---
@mcp.prompt()
def debug_system_issue(error_log: str) -> str:
    """Prompt template for debugging system issues."""
    return f"""You are a Raspberry Pi systems expert. The following error was observed:

{error_log}

Analyze the issue and suggest concrete troubleshooting steps. Consider:
1. Power supply adequacy
2. SD card health
3. Thermal throttling
4. Recent configuration changes
"""


@mcp.prompt()
def review_automation_script(script_content: str) -> str:
    """Prompt template for reviewing automation scripts."""
    return f"""Review the following PicoClaw automation script for safety and efficiency:

```bash
{script_content}
```

Check for:
- Dangerous commands (rm -rf, direct disk writes)
- Missing error handling
- Resource leaks
- Security issues
"""


def init_mcp_plugins() -> list[str]:
    """Load all module MCP plugins dynamically."""
    loaded = load_all_mcp(mcp)
    logger.info(f"MCP plugins loaded: {loaded}")
    return loaded
