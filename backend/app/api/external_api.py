from fastapi import APIRouter, HTTPException, Header, Depends, Security
from fastapi.security import APIKeyHeader
from typing import List, Optional
from app.models.schemas import ChatRequest, ChatResponse, Document
from app.services.chat_service import process_chat_message
import uuid

router = APIRouter()

api_key_header = APIKeyHeader(name="X-API-Key")


async def verify_api_key(api_key: str = Security(api_key_header)) -> str:
    """Verify API key for external access"""
    # Placeholder - would verify against database
    valid_keys = ["test-api-key-123", "prod-api-key-456"]
    if api_key not in valid_keys:
        raise HTTPException(status_code=403, detail="Invalid API key")
    return api_key


@router.post("/v1/chat", response_model=ChatResponse)
async def external_chat(
    request: ChatRequest,
    api_key: str = Depends(verify_api_key)
):
    """External API for chat functionality"""
    try:
        # For external API, use a generic user ID based on API key
        user_id = f"api_{api_key[:8]}"
        response = await process_chat_message(
            message=request.message,
            user_id=user_id,
            conversation_id=request.conversation_id,
            document_ids=request.document_ids,
            custom_prompt=request.custom_prompt,
            model=request.model
        )
        return response
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing chat: {str(e)}")


@router.get("/v1/documents", response_model=List[Document])
async def external_list_documents(
    api_key: str = Depends(verify_api_key)
):
    """External API to list documents"""
    # Placeholder - would fetch from database
    return []


@router.post("/v1/documents/upload")
async def external_upload_document(
    api_key: str = Depends(verify_api_key)
):
    """External API to upload documents"""
    # Placeholder - would implement file upload
    return {"message": "Document upload via external API"}
