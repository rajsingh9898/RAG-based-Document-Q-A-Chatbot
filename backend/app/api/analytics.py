from fastapi import APIRouter, HTTPException, Header, Query
from typing import List, Optional
from datetime import datetime, timedelta

router = APIRouter()


async def get_user_id(authorization: str = Header(...)) -> str:
    """Extract user ID from authorization header"""
    if authorization.startswith("Bearer "):
        return authorization[7:]
    raise HTTPException(status_code=401, detail="Invalid authorization header")


@router.get("/usage")
async def get_usage_analytics(
    user_id: str = Header(...),
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None
):
    """Get usage analytics for a user"""
    try:
        from app.services.chat_service import get_user_conversations, history_store
        from app.services.document_service import get_user_documents
        
        docs = await get_user_documents(user_id)
        convs = await get_user_conversations(user_id)
        
        total_queries = sum(len(history_store.get(c["id"], [])) // 2 for c in convs)
        
        return {
            "user_id": user_id,
            "total_queries": total_queries,
            "total_documents": len(docs),
            "total_tokens_used": total_queries * 150, # mock
            "average_response_time": 1.2, # mock
            "popular_queries": [],
            "start_date": start_date,
            "end_date": end_date
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching analytics: {str(e)}")


@router.get("/admin/users")
async def get_all_users(
    admin_user_id: str = Header(...),
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0)
):
    """Get all users (admin only)"""
    # Placeholder - would verify admin role and fetch from database
    return {
        "users": [],
        "total": 0,
        "limit": limit,
        "offset": offset
    }


@router.get("/admin/dashboard")
async def get_admin_dashboard(
    admin_user_id: str = Header(...)
):
    """Get admin dashboard statistics"""
    # Placeholder - would verify admin role and fetch from database
    return {
        "total_users": 0,
        "total_documents": 0,
        "total_queries_today": 0,
        "active_users_today": 0,
        "storage_used": 0,
        "revenue_this_month": 0
    }
