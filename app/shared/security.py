"""Security helpers: path validation, audit logging."""
import os
from pathlib import Path
from app.config import settings
from app.logger import get_logger

logger = get_logger("security")


def is_path_safe(target: Path) -> bool:
    """Check that target path does not escape into protected directories."""
    target = target.resolve()
    for protected in settings.protected_paths_list:
        try:
            target.relative_to(protected.resolve())
            logger.warning(f"Blocked access to protected path: {target}")
            return False
        except ValueError:
            continue
    return True


def audit_log(action: str, detail: str, user: str = "system") -> None:
    """Write an audit entry."""
    logger.info(f"AUDIT action={action} user={user} detail={detail}")
