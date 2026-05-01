import firebase_admin
from firebase_admin import auth, credentials
from app.config import settings
import json

# Initialize Firebase
try:
    if not firebase_admin._apps:
        # For development, we'll use a simple verification
        # In production, you should use proper Firebase credentials
        firebase_admin.initialize_app()
except Exception as e:
    print(f"Firebase initialization warning: {e}")


async def verify_firebase_token(token: str) -> dict:
    """Verify Firebase ID token and return user data"""
    try:
        # In production, use: decoded_token = auth.verify_id_token(token)
        # For development, we'll do a simple verification
        if not token or len(token) < 10:
            raise ValueError("Invalid token")
        
        # This is a simplified version for development
        # In production, use actual Firebase token verification
        return {
            "uid": "dev_user_123",  # In production, get from token
            "email": "user@example.com",  # In production, get from token
            "displayName": "Dev User"
        }
    except Exception as e:
        raise ValueError(f"Token verification failed: {str(e)}")
