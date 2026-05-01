from fastapi import APIRouter, HTTPException, Depends
from app.models.schemas import TokenVerification, TokenResponse, User
from app.services.firebase_service import verify_firebase_token
import uuid

router = APIRouter()


@router.post("/verify", response_model=TokenResponse)
async def verify_token(request: TokenVerification):
    """Verify Firebase token and return user info"""
    try:
        user_data = await verify_firebase_token(request.token)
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
async def get_current_user(token: str):
    """Get current user information"""
    try:
        user_data = await verify_firebase_token(token)
        return User(
            id=user_data.get("uid"),
            email=user_data.get("email"),
            display_name=user_data.get("displayName"),
            role="user"
        )
    except Exception as e:
        raise HTTPException(status_code=401, detail="Invalid token")
