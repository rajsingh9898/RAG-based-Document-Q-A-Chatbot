"""
CORS and Security Headers Middleware
Provides strict CORS configuration limiting access to VITE_APP_URL
and injects standard security headers to all responses.
"""

from typing import Awaitable, Callable

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import Response

from app.utils.secrets import secrets

class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """
    Injects strict security headers into all HTTP responses.
    """
    async def dispatch(
        self, request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        response = await call_next(request)
        
        # Prevent clickjacking
        response.headers["X-Frame-Options"] = "DENY"
        
        # Prevent MIME type sniffing
        response.headers["X-Content-Type-Options"] = "nosniff"
        
        # Strict HTTP routing
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
        
        # Content Security Policy (Basic lockdown for an API)
        response.headers["Content-Security-Policy"] = "default-src 'none'; frame-ancestors 'none'"
        
        return response


def setup_cors_and_security(app: FastAPI) -> None:
    """
    Configures CORS and adds security header middleware to the FastAPI app.
    """
    # Strict CORS using VITE_APP_URL
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[secrets.VITE_APP_URL],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    
    # Add Security Headers
    app.add_middleware(SecurityHeadersMiddleware)
