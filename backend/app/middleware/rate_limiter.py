"""
Rate Limiting Middleware
Provides per-user rate limiting using slowapi and Redis.
Configures custom limits for different endpoints and injects rate limit headers.
"""

import json
from typing import Callable

from fastapi import Request, Response
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address

from app.utils.secrets import secrets


def get_user_id_for_rate_limit(request: Request) -> str:
    """
    Extract user ID from request state, fallback to IP address.
    """
    if hasattr(request.state, "user_id") and request.state.user_id:
        return request.state.user_id
    return get_remote_address(request)


# Initialize slowapi Limiter with Redis storage
limiter = Limiter(
    key_func=get_user_id_for_rate_limit,
    storage_uri=secrets.REDIS_URL,
    default_limits=["60/minute"],
    headers_enabled=True,  # Enables X-RateLimit-Remaining and X-RateLimit-Reset headers
)


def custom_rate_limit_exceeded_handler(request: Request, exc: RateLimitExceeded) -> Response:
    """
    Custom handler for 429 Rate Limit Exceeded.
    Returns a graceful JSON response and includes the Retry-After header.
    """
    response = _rate_limit_exceeded_handler(request, exc)
    
    # Extract the limit info from the exception
    limit_info = exc.detail if hasattr(exc, "detail") else "Rate limit exceeded."
    
    # Get retry-after from the slowapi generated response headers if available
    retry_after = response.headers.get("Retry-After", "60")
    
    return Response(
        content=json.dumps({
            "error": "Too Many Requests",
            "message": limit_info,
            "retry_after": retry_after
        }),
        status_code=429,
        media_type="application/json",
        headers={
            "Retry-After": retry_after
        }
    )


# Decorators for specific endpoint limits
def query_limit() -> Callable:
    """Decorator for /query endpoints (20 req/min)"""
    return limiter.limit("20/minute")


def ingest_limit() -> Callable:
    """Decorator for /ingest endpoints (5 req/min)"""
    return limiter.limit("5/minute")

