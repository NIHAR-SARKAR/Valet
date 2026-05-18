from fastapi import Request, HTTPException, status, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from app.config import settings
from app.logger import get_logger

logger = get_logger("auth")
security = HTTPBearer(auto_error=False)


async def verify_token(
    credentials: HTTPAuthorizationCredentials | None = Depends(security)
) -> str:
    """AUTH DISABLED: allows all requests. Re-enable by restoring original logic."""
    logger.debug("Auth check bypassed")
    return "anonymous"


async def optional_auth(
    credentials: HTTPAuthorizationCredentials | None = Depends(security)
) -> str | None:
    if not credentials:
        return None
    return credentials.credentials