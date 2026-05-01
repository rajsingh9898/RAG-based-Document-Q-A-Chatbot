from fastapi import APIRouter, HTTPException, UploadFile, File, Depends, Header, Query
from typing import List
from app.models.schemas import Document
from app.services.document_service import process_document, get_user_documents, delete_document
import uuid

router = APIRouter()


async def get_user_id(authorization: str = Header(...)) -> str:
    """Extract user ID from authorization header"""
    if authorization.startswith("Bearer "):
        return authorization[7:]
    raise HTTPException(status_code=401, detail="Invalid authorization header")


@router.post("/upload", response_model=Document)
async def upload_document(
    file: UploadFile = File(...),
    user_id: str = Depends(get_user_id)
):
    """Upload and process a document"""
    try:
        document = await process_document(file, user_id)
        return document
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing document: {str(e)}")


@router.get("", response_model=List[Document])
async def list_documents(user_id: str = Depends(get_user_id)):
    """List all documents for a user"""
    try:
        documents = await get_user_documents(user_id)
        return documents
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching documents: {str(e)}")


@router.get("/search")
async def search_documents(
    query: str = Query(..., description="Search query"),
    user_id: str = Depends(get_user_id)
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
async def delete_document_endpoint(
    document_id: str,
    user_id: str = Depends(get_user_id)
):
    """Delete a document"""
    try:
        await delete_document(document_id, user_id)
        return {"message": "Document deleted successfully"}
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error deleting document: {str(e)}")


@router.get("/{document_id}/versions")
async def get_document_versions(
    document_id: str,
    user_id: str = Depends(get_user_id)
):
    """Get all versions of a document"""
    try:
        return {
            "document_id": document_id,
            "versions": []
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching versions: {str(e)}")
