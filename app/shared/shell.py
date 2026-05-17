"""Safe shell execution with allowlist and timeouts."""
import asyncio
import shlex
from pathlib import Path
from app.config import settings
from app.logger import get_logger
from app.shared.security import audit_log

logger = get_logger("shell")


async def safe_shell(cmd: str, timeout: int = 30, user: str = "api") -> dict:
    """Execute a shell command safely.

    Rules:
    - Only single commands (no pipes, no semicolons).
    - Command must be in the allowlist.
    - Arguments are parsed via shlex.
    """
    cmd = cmd.strip()
    if not cmd:
        return {"stdout": "", "stderr": "", "returncode": 0}

    # Reject dangerous characters
    dangerous = [";", "|", "&", "$", "`", "\\", "<", ">"]
    for char in dangerous:
        if char in cmd:
            audit_log("shell_rejected", f"Dangerous char {char!r} in: {cmd}", user)
            return {"stdout": "", "stderr": f"Dangerous character rejected: {char}", "returncode": 1}

    parts = shlex.split(cmd)
    if not parts:
        return {"stdout": "", "stderr": "", "returncode": 0}

    base_cmd = parts[0]
    if base_cmd not in settings.allowed_shell_cmds:
        audit_log("shell_rejected", f"Command not allowed: {base_cmd}", user)
        return {"stdout": "", "stderr": f"Command not in allowlist: {base_cmd}", "returncode": 1}

    audit_log("shell_exec", cmd, user)
    logger.info(f"Executing shell: {cmd}")

    try:
        proc = await asyncio.create_subprocess_shell(
            cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        stdout, stderr = await asyncio.wait_for(proc.communicate(), timeout=timeout)
        return {
            "stdout": stdout.decode("utf-8", errors="replace").strip(),
            "stderr": stderr.decode("utf-8", errors="replace").strip(),
            "returncode": proc.returncode or 0,
        }
    except asyncio.TimeoutError:
        logger.error(f"Shell command timed out: {cmd}")
        try:
            proc.kill()
        except Exception:
            pass
        return {"stdout": "", "stderr": "Command timed out", "returncode": 124}
    except Exception as exc:
        logger.exception("Shell execution failed")
        return {"stdout": "", "stderr": str(exc), "returncode": 1}
