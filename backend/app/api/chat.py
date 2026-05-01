from fastapi import APIRouter, HTTPException, Header, Depends
from fastapi.responses import Response, StreamingResponse
from app.models.schemas import ChatRequest, ChatResponse
from app.services.chat_service import process_chat_message, get_user_conversations, get_history
import uuid
from datetime import datetime
import json

router = APIRouter()


async def get_user_id(authorization: str = Header(...)) -> str:
    """Extract user ID from authorization header"""
    if authorization.startswith("Bearer "):
        return authorization[7:]
    raise HTTPException(status_code=401, detail="Invalid authorization header")


@router.post("", response_model=ChatResponse)
async def chat(
    request: ChatRequest,
    user_id: str = Depends(get_user_id)
):
    """Process a chat message and return response"""
    try:
        response = await process_chat_message(
            message=request.message,
            user_id=user_id,
            conversation_id=request.conversation_id,
            document_ids=request.document_ids
        )
        return response
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing chat: {str(e)}")


@router.post("/stream")
async def chat_stream(
    request: ChatRequest,
    user_id: str = Depends(get_user_id)
):
    """Process chat message with streaming response"""
    async def generate():
        try:
            # Get response with sources
            response = await process_chat_message(
                message=request.message,
                user_id=user_id,
                conversation_id=request.conversation_id,
                document_ids=request.document_ids
            )

            # Stream the response text
            for char in response.response:
                yield f"data: {json.dumps({'type': 'content', 'content': char})}\n\n"

            # Send sources at the end
            yield f"data: {json.dumps({'type': 'sources', 'sources': response.sources})}\n\n"
            yield f"data: {json.dumps({'type': 'done'})}\n\n"
        except Exception as e:
            yield f"data: {json.dumps({'type': 'error', 'error': str(e)})}\n\n"

    return StreamingResponse(generate(), media_type="text/event-stream")


@router.get("/conversations")
async def list_conversations(
    user_id: str = Depends(get_user_id)
):
    """List user conversations"""
    return await get_user_conversations(user_id)

@router.get("/history/{conversation_id}")
async def get_chat_history(
    conversation_id: str,
    user_id: str = Depends(get_user_id)
):
    """Get chat history for a conversation"""
    history = await get_history(conversation_id)
    return {"messages": history, "conversation_id": conversation_id}


@router.get("/export/{conversation_id}")
async def export_conversation(
    conversation_id: str,
    format: str = "text",
    user_id: str = Depends(get_user_id)
):
    """Export conversation history as text or PDF"""
    try:
        # This would fetch from database
        conversation_data = {
            "conversation_id": conversation_id,
            "messages": [],
            "exported_at": datetime.now().isoformat()
        }

        if format == "text":
            # Create text export
            text_content = f"Conversation Export - {conversation_id}\n"
            text_content += f"Exported: {conversation_data['exported_at']}\n\n"
            for msg in conversation_data["messages"]:
                text_content += f"{msg['role'].upper()}: {msg['content']}\n\n"

            return Response(
                content=text_content,
                media_type="text/plain",
                headers={"Content-Disposition": f"attachment; filename=conversation_{conversation_id}.txt"}
            )
        elif format == "pdf":
            # PDF export would require additional library
            return Response(
                content="PDF export requires additional setup",
                media_type="application/pdf",
                headers={"Content-Disposition": f"attachment; filename=conversation_{conversation_id}.pdf"}
            )
        else:
            raise HTTPException(status_code=400, detail="Invalid format. Use 'text' or 'pdf'")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error exporting conversation: {str(e)}")
