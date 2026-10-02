"""
Simple API key authentication for Placement2Invoice.
Set API_KEY in your .env file. All API routes require the
X-API-Key header to match.
"""

from fastapi import Header, HTTPException, status
from app.config import settings


async def require_api_key(x_api_key: str = Header(default="")) -> None:
    """FastAPI dependency — raises 401 if X-API-Key header is missing or wrong."""
    expected = settings.api_key
    if not expected:
        # No key configured — block all access to avoid accidental open access
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="API_KEY environment variable is not configured.",
        )
    if x_api_key != expected:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing API key.",
            headers={"WWW-Authenticate": "X-API-Key"},
        )
