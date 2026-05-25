from __future__ import annotations

from typing import List

from fastapi import APIRouter, Depends, File, HTTPException, Query, Request, UploadFile
from app.models.schemas import Document
from app.services.document_service import process_document, get_user_documents, delete_document
from app.security.auth import AuthenticatedUser, get_current_user
from app.middleware.rate_limiter import limiter, ingest_limit
from app.middleware.input_validator import validate_uploaded_file

router = APIRouter()


@router.post("/upload", response_model=Document)
@ingest_limit()
async def upload_document(
    request: Request,
    file: UploadFile = File(...),
    user: AuthenticatedUser = Depends(get_current_user),
):
    """Upload and process a document"""
    try:
        await validate_uploaded_file(file)
        document = await process_document(file, user.firebase_uid)
        return document
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing document: {str(e)}")


@router.get("", response_model=List[Document])
@limiter.limit("60/minute")
async def list_documents(request: Request, user: AuthenticatedUser = Depends(get_current_user)):
    """List all documents for a user"""
    try:
        documents = await get_user_documents(user.firebase_uid)
        return documents
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching documents: {str(e)}")


@router.get("/search")
@limiter.limit("30/minute")
async def search_documents(
    request: Request,
    query: str = Query(..., description="Search query"),
    user: AuthenticatedUser = Depends(get_current_user),
):
    """Search within user documents"""
    try:
        # This would implement full-text search
        # For now, return a placeholder
        return {
            "query": query,
            "results": [],
            "total": 0
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error searching documents: {str(e)}")


@router.delete("/{document_id}")
@limiter.limit("20/minute")
async def delete_document_endpoint(
    request: Request,
    document_id: str,
    user: AuthenticatedUser = Depends(get_current_user),
):
    """Delete a document"""
    try:
        await delete_document(document_id, user.firebase_uid)
        return {"message": "Document deleted successfully"}
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error deleting document: {str(e)}")


@router.get("/{document_id}/versions")
async def get_document_versions(
    document_id: str,
    user: AuthenticatedUser = Depends(get_current_user),
):
    """Get all versions of a document"""
    try:
        return {
            "document_id": document_id,
            "versions": []
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching versions: {str(e)}")
