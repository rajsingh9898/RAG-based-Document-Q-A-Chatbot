from __future__ import annotations

from dataclasses import dataclass

from fastapi import Header, HTTPException, Request, status

from app.services.firebase_service import verify_firebase_token


@dataclass(frozen=True)
class AuthenticatedUser:
    """Authenticated user context derived from Firebase ID token."""

    firebase_uid: str
    email: str | None


async def get_current_user(request: Request, authorization: str = Header(...)) -> AuthenticatedUser:
    """FastAPI dependency to authenticate a request via Firebase ID token.

    Expects header: `Authorization: Bearer <firebase_id_token>`.
    Returns a minimal `AuthenticatedUser` used throughout the backend.
    """

    if not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authorization header",
        )

    # If middleware already decoded a valid token, reuse it.
    state_uid = getattr(request.state, "firebase_uid", None)
    if isinstance(state_uid, str) and state_uid:
        return AuthenticatedUser(firebase_uid=state_uid, email=None)

    token = authorization[len("Bearer ") :].strip()
    try:
        decoded = await verify_firebase_token(token)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
        )

    uid = decoded.get("uid")
    if not isinstance(uid, str) or not uid:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token missing uid",
        )

    email = decoded.get("email")
    return AuthenticatedUser(firebase_uid=uid, email=email if isinstance(email, str) else None)

