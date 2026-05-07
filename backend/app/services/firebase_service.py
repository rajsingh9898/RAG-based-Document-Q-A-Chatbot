from __future__ import annotations

from typing import Any, Dict, Optional

import firebase_admin
from firebase_admin import auth, credentials

from app.config import settings

# Initialize Firebase
def _initialize_firebase_admin() -> None:
    """Initialize Firebase Admin SDK exactly once.

    In production, provide a service account JSON via `FIREBASE_SERVICE_ACCOUNT_PATH`.
    In local dev, Application Default Credentials may also work (depending on setup).
    """

    if firebase_admin._apps:
        return

    cred: Optional[credentials.Base] = None
    if settings.FIREBASE_SERVICE_ACCOUNT_PATH:
        cred = credentials.Certificate(settings.FIREBASE_SERVICE_ACCOUNT_PATH)

    if cred is not None:
        firebase_admin.initialize_app(cred)
    else:
        firebase_admin.initialize_app()


_initialize_firebase_admin()


async def verify_firebase_token(token: str) -> Dict[str, Any]:
    """Verify Firebase ID token and return decoded token payload.

    Raises:
        ValueError: If token verification fails.
    """

    if not token:
        raise ValueError("Missing token")

    try:
        decoded = auth.verify_id_token(token, check_revoked=True)
        return decoded
    except Exception as exc:  # firebase_admin can raise multiple exception types
        raise ValueError(f"Token verification failed: {exc}") from exc
