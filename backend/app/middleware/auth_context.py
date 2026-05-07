from __future__ import annotations

from typing import Awaitable, Callable, Optional

from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import Response

from app.services.firebase_service import verify_firebase_token


class AuthContextMiddleware(BaseHTTPMiddleware):
    """Attach authenticated Firebase UID to request state when possible.

    This allows rate limiting and downstream services to key on `firebase_uid`
    without re-verifying the token multiple times per request.
    """

    async def dispatch(
        self, request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        request.state.firebase_uid = None

        auth_header = request.headers.get("authorization") or request.headers.get("Authorization")
        if auth_header and auth_header.startswith("Bearer "):
            token = auth_header[len("Bearer ") :].strip()
            if token:
                try:
                    decoded = await verify_firebase_token(token)
                    uid = decoded.get("uid")
                    if isinstance(uid, str) and uid:
                        request.state.firebase_uid = uid
                except Exception:
                    # Do not block the request here; the route dependency will enforce auth.
                    request.state.firebase_uid = None

        return await call_next(request)

