from __future__ import annotations

from fastapi import APIRouter, HTTPException, Depends, Request
from app.models.schemas import TokenVerification, TokenResponse, User
from app.services.firebase_service import verify_firebase_token
from app.security.auth import AuthenticatedUser, get_current_user
from app.middleware.rate_limit import limiter

router = APIRouter()


@router.post("/verify", response_model=TokenResponse)
@limiter.limit("60/minute")
async def verify_token(request: Request, body: TokenVerification):
    """Verify Firebase token and return user info"""
    try:
        user_data = await verify_firebase_token(body.token)
        return TokenResponse(
            valid=True,
            user_id=user_data.get("uid"),
            email=user_data.get("email")
        )
    except Exception as e:
        return TokenResponse(
            valid=False,
            user_id=None,
            email=None
        )


@router.get("/me", response_model=User)
@limiter.limit("60/minute")
async def me(request: Request, user: AuthenticatedUser = Depends(get_current_user)):
    """Get current user information"""
    try:
        return User(
            id=user.firebase_uid,
            email=user.email,
            display_name=None,
            role="user"
        )
    except Exception as e:
        raise HTTPException(status_code=401, detail="Invalid token")
