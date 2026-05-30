from __future__ import annotations

import json
from datetime import datetime
from typing import Iterator

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import Response, StreamingResponse
from app.models.schemas import ChatResponse
from app.middleware.input_validator import SafeChatRequest
from app.services.chat_service import (
    conversations_store,
    get_history,
    get_user_conversations,
    process_chat_message,
)
from app.security.auth import AuthenticatedUser, get_current_user
from app.middleware.rate_limiter import query_limit, limiter

router = APIRouter()


def _chunk_text(text: str, chunk_size: int = 32) -> Iterator[str]:
    """Yield fixed-size chunks for SSE efficiency over per-character events."""

    if chunk_size <= 0:
        yield text
        return
    for i in range(0, len(text), chunk_size):
        yield text[i:i + chunk_size]


@router.post("", response_model=ChatResponse)
@query_limit()
async def chat(
    request: Request,
    body: SafeChatRequest,
    user: AuthenticatedUser = Depends(get_current_user),
):
    """Process a chat message and return response"""
    try:
        response = await process_chat_message(
            message=body.message,
            user_id=user.firebase_uid,
            conversation_id=body.conversation_id,
            document_ids=body.document_ids,
            custom_prompt=body.custom_prompt,
            model=body.model,
        )
        return response
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing chat: {str(e)}")


@router.post("/stream")
@query_limit()
async def chat_stream(
    request: Request,
    body: SafeChatRequest,
    user: AuthenticatedUser = Depends(get_current_user),
):
    """Process chat message with streaming response"""
    async def generate():
        try:
            # Get response with sources
            response = await process_chat_message(
                message=body.message,
                user_id=user.firebase_uid,
                conversation_id=body.conversation_id,
                document_ids=body.document_ids,
                custom_prompt=body.custom_prompt,
                model=body.model,
            )

            # Stream the response text in coarse chunks to reduce SSE overhead.
            for chunk in _chunk_text(response.response, chunk_size=48):
                yield f"data: {json.dumps({'type': 'content', 'content': chunk})}\n\n"

            # Send sources at the end
            yield f"data: {json.dumps({'type': 'sources', 'sources': response.sources})}\n\n"
            if response.follow_up_suggestions:
                yield f"data: {json.dumps({'type': 'follow_up_suggestions', 'suggestions': response.follow_up_suggestions})}\n\n"
            yield f"data: {json.dumps({'type': 'done', 'conversation_id': response.conversation_id, 'message_id': response.message_id})}\n\n"
        except Exception as e:
            yield f"data: {json.dumps({'type': 'error', 'error': str(e)})}\n\n"

    return StreamingResponse(generate(), media_type="text/event-stream")


@router.get("/conversations")
@limiter.limit("60/minute")
async def list_conversations(
    request: Request,
    user: AuthenticatedUser = Depends(get_current_user),
):
    """List user conversations"""
    return await get_user_conversations(user.firebase_uid)

@router.get("/history/{conversation_id}")
@limiter.limit("60/minute")
async def get_chat_history(
    request: Request,
    conversation_id: str,
    user: AuthenticatedUser = Depends(get_current_user),
):
    """Get chat history for a conversation"""
    meta = conversations_store.get(conversation_id)
    if meta is None or meta.get("user_id") != user.firebase_uid:
        raise HTTPException(status_code=404, detail="Conversation not found")
    history = await get_history(conversation_id)
    return {"messages": history, "conversation_id": conversation_id}


@router.get("/export/{conversation_id}")
async def export_conversation(
    conversation_id: str,
    format: str = "text",
    user: AuthenticatedUser = Depends(get_current_user),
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
