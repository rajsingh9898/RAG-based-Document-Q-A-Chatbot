from fastapi import APIRouter, HTTPException, Header, Depends
from typing import Optional
from datetime import datetime

router = APIRouter()


async def get_user_id(authorization: str = Header(...)) -> str:
    """Extract user ID from authorization header"""
    if authorization.startswith("Bearer "):
        return authorization[7:]
    raise HTTPException(status_code=401, detail="Invalid authorization header")


@router.get("/subscription")
async def get_subscription(user_id: str = Depends(get_user_id)):
    """Get user subscription details"""
    # Placeholder - would fetch from Stripe
    return {
        "user_id": user_id,
        "plan": "free",
        "status": "active",
        "queries_used": 0,
        "queries_limit": 100,
        "documents_used": 0,
        "documents_limit": 10,
        "renewal_date": None
    }


@router.post("/create-checkout-session")
async def create_checkout_session(
    plan: str,
    user_id: str = Depends(get_user_id)
):
    """Create Stripe checkout session for subscription"""
    # Placeholder - would integrate with Stripe
    return {
        "checkout_url": "https://checkout.stripe.com/example",
        "session_id": "cs_example"
    }


@router.post("/cancel-subscription")
async def cancel_subscription(user_id: str = Depends(get_user_id)):
    """Cancel user subscription"""
    # Placeholder - would cancel in Stripe
    return {"message": "Subscription cancelled successfully"}


@router.get("/usage")
async def get_billing_usage(user_id: str = Depends(get_user_id)):
    """Get usage for billing purposes"""
    # Placeholder - would fetch usage data
    return {
        "user_id": user_id,
        "current_period_start": datetime.now().isoformat(),
        "current_period_end": datetime.now().isoformat(),
        "queries": 0,
        "documents": 0,
        "storage_bytes": 0
    }
