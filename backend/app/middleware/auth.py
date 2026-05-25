"""
Authentication Middleware
Verifies Firebase ID token, extracts user_id and roles, and injects them into request state.
"""

from typing import Awaitable, Callable

from fastapi import Request
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import Response

from app.services.firebase_service import verify_firebase_token


class AuthMiddleware(BaseHTTPMiddleware):
    """
    Middleware to verify Firebase ID tokens on protected routes.
    Injects request.state.user_id and request.state.role.
    """

    def __init__(self, app, exclude_paths: list[str] | None = None):
        super().__init__(app)
        self.exclude_paths = exclude_paths or ["/health", "/metrics", "/openapi.json", "/docs", "/redoc"]

    async def dispatch(
        self, request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        # Default state
        request.state.user_id = None
        request.state.role = "user"
        request.state.email = None

        path = request.url.path
        if any(path.startswith(excluded) for excluded in self.exclude_paths) or request.method == "OPTIONS":
            return await call_next(request)

        auth_header = request.headers.get("authorization") or request.headers.get("Authorization")
        
        if not auth_header or not auth_header.startswith("Bearer "):
            return JSONResponse(
                status_code=401,
                content={"error": "Unauthorized", "message": "Missing or invalid Authorization header"}
            )

        token = auth_header[len("Bearer ") :].strip()
        
        try:
            decoded_token = await verify_firebase_token(token)
            
            uid = decoded_token.get("uid")
            if not uid:
                return JSONResponse(
                    status_code=401,
                    content={"error": "Unauthorized", "message": "Token missing uid"}
                )
            
            # Inject into state as requested
            request.state.user_id = uid
            request.state.email = decoded_token.get("email")
            request.state.role = decoded_token.get("role", "user")  # Role from custom claims
            
        except ValueError as e:
            return JSONResponse(
                status_code=401,
                content={"error": "Unauthorized", "message": f"Invalid token: {str(e)}"}
            )
        except Exception:
            return JSONResponse(
                status_code=401,
                content={"error": "Unauthorized", "message": "Invalid or expired token"}
            )

        return await call_next(request)

