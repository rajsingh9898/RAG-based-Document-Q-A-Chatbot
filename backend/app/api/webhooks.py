from fastapi import APIRouter, HTTPException, Header, Request, Depends
from typing import List, Optional
from datetime import datetime
import httpx

router = APIRouter()


async def get_user_id(authorization: str = Header(...)) -> str:
    """Extract user ID from authorization header"""
    if authorization.startswith("Bearer "):
        return authorization[7:]
    raise HTTPException(status_code=401, detail="Invalid authorization header")


@router.post("/register")
async def register_webhook(
    url: str,
    events: List[str],
    user_id: str = Depends(get_user_id)
):
    """Register a webhook URL for specific events"""
    # Placeholder - would store in database
    return {
        "webhook_id": "wh_" + str(hash(url)),
        "url": url,
        "events": events,
        "status": "active",
        "created_at": datetime.now().isoformat()
    }


@router.get("")
async def list_webhooks(user_id: str = Depends(get_user_id)):
    """List all registered webhooks for a user"""
    # Placeholder - would fetch from database
    return {"webhooks": []}


@router.delete("/{webhook_id}")
async def delete_webhook(
    webhook_id: str,
    user_id: str = Depends(get_user_id)
):
    """Delete a webhook"""
    # Placeholder - would delete from database
    return {"message": "Webhook deleted successfully"}


async def trigger_webhook(event_type: str, data: dict, webhook_url: str):
    """Trigger a webhook with event data"""
    try:
        async with httpx.AsyncClient() as client:
            response = await client.post(
                webhook_url,
                json={
                    "event": event_type,
                    "data": data,
                    "timestamp": datetime.now().isoformat()
                },
                timeout=10.0
            )
            return response.status_code == 200
    except Exception as e:
        print(f"Webhook trigger failed: {str(e)}")
        return False


async def notify_document_uploaded(user_id: str, document_id: str, filename: str):
    """Notify webhooks about document upload"""
    # Placeholder - would fetch user's webhooks and trigger them
    webhooks = []
    for webhook in webhooks:
        if "document.uploaded" in webhook["events"]:
            await trigger_webhook(
                "document.uploaded",
                {"document_id": document_id, "filename": filename},
                webhook["url"]
            )
