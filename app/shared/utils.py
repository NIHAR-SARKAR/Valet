"""Lightweight shared utilities."""
import asyncio
import time
from functools import wraps
from typing import Callable, Any
from app.logger import get_logger

logger = get_logger("utils")


def retry(max_attempts: int = 3, delay: float = 1.0, backoff: float = 2.0):
    """Retry decorator for async functions."""
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        async def wrapper(*args: Any, **kwargs: Any) -> Any:
            attempt, current_delay = 1, delay
            while attempt <= max_attempts:
                try:
                    return await func(*args, **kwargs)
                except Exception as exc:
                    logger.warning(
                        f"Retry {attempt}/{max_attempts} for {func.__name__} failed: {exc}"
                    )
                    if attempt == max_attempts:
                        raise
                    await asyncio.sleep(current_delay)
                    current_delay *= backoff
                    attempt += 1
            return None
        return wrapper
    return decorator


class RateLimiter:
    """Simple in-memory rate limiter."""
    def __init__(self, max_calls: int = 10, window_seconds: int = 60):
        self.max_calls = max_calls
        self.window = window_seconds
        self._calls: dict[str, list[float]] = {}

    def is_allowed(self, key: str) -> bool:
        now = time.time()
        calls = self._calls.get(key, [])
        calls = [c for c in calls if now - c < self.window]
        self._calls[key] = calls
        if len(calls) >= self.max_calls:
            return False
        calls.append(now)
        return True
