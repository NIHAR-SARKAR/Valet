"""Simple token-based authentication for FastAPI endpoints."""
from fastapi import Request, HTTPException, status, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from app.config import settings
from app.logger import get_logger

logger = get_logger("auth")
security = HTTPBearer(auto_error=False)


async def verify_token(credentials: HTTPAuthorizationCredentials | None = Depends(security)) -> str:
    """Validate Bearer token against configured API_TOKEN."""
    if not credentials:
        logger.warning("Missing authorization header")
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing token")

    token = credentials.credentials
    if token != settings.api_token:
        logger.warning("Invalid token provided")
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Invalid token")

    return token


async def optional_auth(credentials: HTTPAuthorizationCredentials | None = Depends(security)) -> str | None:
    """Optional auth — returns token if valid, None otherwise."""
    if not credentials:
        return None
    if credentials.credentials == settings.api_token:
        return credentials.credentials
    return None
