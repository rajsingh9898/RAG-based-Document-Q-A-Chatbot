from fastapi import APIRouter, HTTPException, Header, Depends
from app.models.schemas import FeedbackRequest, Feedback
import uuid

router = APIRouter()


async def get_user_id(authorization: str = Header(...)) -> str:
    """Extract user ID from authorization header"""
    if authorization.startswith("Bearer "):
        return authorization[7:]
    raise HTTPException(status_code=401, detail="Invalid authorization header")


@router.post("")
async def submit_feedback(
    request: FeedbackRequest,
    user_id: str = Depends(get_user_id)
):
    """Submit feedback on a chat response"""
    try:
        feedback_id = str(uuid.uuid4())
        # In a real implementation, this would save to a database
        _feedback = Feedback(
            id=feedback_id,
            message_id=request.message_id,
            user_id=user_id,
            feedback_type=request.feedback_type,
            comment=request.comment
        )
        return {"message": "Feedback submitted successfully", "feedback_id": feedback_id}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error submitting feedback: {str(e)}")
