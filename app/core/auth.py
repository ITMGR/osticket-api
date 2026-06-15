"""
API key authentication middleware.
"""

from fastapi import Security, HTTPException, Depends, status
from fastapi.security import APIKeyHeader
from app.core.config import settings

api_key_header = APIKeyHeader(name=settings.api_key_header, auto_error=False)


async def verify_api_key(api_key: str = Security(api_key_header)) -> str:
    """
    Verify the API key from the X-API-Key header.
    If no keys are configured, all requests are allowed.
    """
    valid_keys = settings.valid_api_keys

    # If no keys configured, allow all
    if not valid_keys:
        return "unauthenticated"

    if not api_key or api_key not in valid_keys:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing API key",
        )

    return api_key