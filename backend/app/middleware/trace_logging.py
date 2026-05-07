from __future__ import annotations

import uuid
from typing import Awaitable, Callable

import structlog
from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import Response

logger = structlog.get_logger()


class TraceLoggingMiddleware(BaseHTTPMiddleware):
    """Emit one structured JSON log per request with ``trace_id`` on access + completion."""

    async def dispatch(
        self, request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        trace_id = request.headers.get("x-trace-id") or str(uuid.uuid4())
        request.state.trace_id = trace_id

        structlog.contextvars.clear_contextvars()
        structlog.contextvars.bind_contextvars(
            trace_id=trace_id,
            method=request.method,
            path=request.url.path,
            client=request.client.host if request.client else None,
        )

        logger.info(
            "request_started",
            query=str(request.url.query) if request.url.query else "",
        )

        status_code = 500
        try:
            response = await call_next(request)
            status_code = response.status_code
            response.headers.setdefault("x-trace-id", trace_id)
            return response
        finally:
            logger.info(
                "request_finished",
                status_code=status_code,
            )
            structlog.contextvars.clear_contextvars()
