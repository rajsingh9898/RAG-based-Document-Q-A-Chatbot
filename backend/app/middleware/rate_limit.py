from __future__ import annotations

from fastapi import Request
from slowapi import Limiter
from slowapi.util import get_remote_address

from app.config import settings

limiter = Limiter(
    key_func=lambda request: get_user_id_from_request(request),
    storage_uri=settings.REDIS_URL,
    default_limits=[settings.RATE_LIMIT_DEFAULT],
)


def get_user_id_from_request(request: Request) -> str:
    """Best-effort key for rate limiting.

    We rate-limit primarily by Firebase UID when present; otherwise fallback to IP.
    Token verification is intentionally avoided here (rate limit should be cheap).
    """

    firebase_uid = getattr(request.state, "firebase_uid", None)
    if isinstance(firebase_uid, str) and firebase_uid:
        return firebase_uid

    return get_remote_address(request)
