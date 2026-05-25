from __future__ import annotations

from datetime import datetime
import uuid

from fastapi import UploadFile

from app.config import settings
from app.models.schemas import Document
from app.security.input_sanitizer import InputSanitizer
from app.services.embedding_service import create_embeddings
from app.services.vector_service import store_embeddings
from app.utils.magic_bytes import UnsupportedFileTypeError, verify_magic_bytes


_ALLOWED_MIME_TYPES_BY_EXT: dict[str, set[str]] = {
    "pdf": {"application/pdf"},
    "docx": {
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        "application/octet-stream",  # some browsers report docx as octet-stream
    },
    "txt": {"text/plain", "application/octet-stream"},
    "png": {"image/png", "application/octet-stream"},
    "jpg": {"image/jpeg", "application/octet-stream"},
    "jpeg": {"image/jpeg", "application/octet-stream"},
}


# In-memory storage for development (replace with database in production)
documents_store = {}


async def process_document(file: UploadFile, user_id: str) -> Document:
    """Process uploaded document: validate, extract text, create embeddings, store in vector DB."""

    # ── 1. Sanitize filename ───────────────────────────────────────────────────
    safe_filename = InputSanitizer.sanitize_filename(file.filename or "upload")
    file_extension = safe_filename.rsplit(".", 1)[-1].lower()
    if file_extension not in settings.ALLOWED_FILE_TYPES:
        raise ValueError(f"File type .{file_extension} not allowed")

    # ── 2. Validate MIME type (browser-reported — not trusted alone) ───────────
    content_type = (file.content_type or "").lower()
    allowed_mimes = _ALLOWED_MIME_TYPES_BY_EXT.get(file_extension, set())
    if allowed_mimes and content_type and content_type not in allowed_mimes:
        raise ValueError(f"Invalid MIME type '{content_type}' for .{file_extension}")

    # ── 3. Read content + enforce size limit ──────────────────────────────────
    content = await file.read()
    if len(content) > settings.MAX_FILE_SIZE:
        raise ValueError(f"File size exceeds maximum of {settings.MAX_FILE_SIZE} bytes")

    # ── 4. Verify magic bytes (defense against extension spoofing) ────────────
    try:
        verify_magic_bytes(content, file_extension)
    except UnsupportedFileTypeError as exc:
        raise ValueError(str(exc)) from exc
    
    # Extract text based on file type
    text = await extract_text(content, file_extension)
    
    # Create document record
    document_id = str(uuid.uuid4())
    document = Document(
        id=document_id,
        user_id=user_id,
        filename=file.filename,
        file_type=file_extension,
        file_size=len(content),
        chunk_count=0,
        uploaded_at=datetime.utcnow()
    )
    
    # Chunk text
    chunks = chunk_text(text, settings.CHUNK_SIZE, settings.CHUNK_OVERLAP)
    document.chunk_count = len(chunks)
    
    # Create embeddings for each chunk
    embeddings = await create_embeddings(chunks)
    
    # Store in vector database
    await store_embeddings(document_id, user_id, chunks, embeddings)
    
    # Store document metadata (in-memory for development)
    documents_store[document_id] = document
    
    return document


async def extract_text(content: bytes, file_type: str) -> str:
    """Extract text from document based on file type.

    PDFs are routed through the Multimodal service which uses GPT-4o Vision to
    describe charts, diagrams, and image-only pages, producing richer embeddings.
    PNG/JPG images are described entirely via Vision.
    """
    if file_type == "txt":
        return content.decode("utf-8", errors="replace")

    elif file_type == "pdf":
        # Use Vision-augmented extraction (falls back to PyPDF2 if pdf2image unavailable)
        from app.services.multimodal_service import extract_text_with_vision
        return await extract_text_with_vision(content)

    elif file_type == "docx":
        import io
        from docx import Document
        docx_file = io.BytesIO(content)
        doc = Document(docx_file)
        return "\n".join(p.text for p in doc.paragraphs)

    elif file_type in {"png", "jpg", "jpeg"}:
        # Images: generate a text description via Vision API for embedding
        from app.services.multimodal_service import analyze_standalone_image
        description = await analyze_standalone_image(content)
        return description or "[Image content — no text could be extracted]"

    else:
        raise ValueError(f"Unsupported file type: {file_type}")


def chunk_text(text: str, chunk_size: int, overlap: int) -> list[str]:
    """Split text into chunks using semantic chunking.

    Uses LangChain `SemanticChunker` when available; falls back to a robust
    recursive splitter in minimal environments.
    """

    try:
        from langchain_experimental.text_splitter import SemanticChunker
        from langchain_openai import OpenAIEmbeddings

        embeddings = OpenAIEmbeddings(model=settings.OPENAI_EMBEDDING_MODEL, api_key=settings.OPENAI_API_KEY)
        splitter = SemanticChunker(embeddings)
        docs = splitter.create_documents([text])
        return [d.page_content for d in docs if d.page_content]
    except Exception:
        from langchain_text_splitters import RecursiveCharacterTextSplitter

        splitter = RecursiveCharacterTextSplitter(
            chunk_size=chunk_size,
            chunk_overlap=overlap,
            length_function=len,
            is_separator_regex=False,
        )
        return splitter.split_text(text)


async def get_user_documents(user_id: str) -> list[Document]:
    """Get all documents for a user"""
    return [doc for doc in documents_store.values() if doc.user_id == user_id]


async def delete_document(document_id: str, user_id: str) -> None:
    """Delete a document and its embeddings"""
    if document_id not in documents_store:
        raise ValueError("Document not found")
    
    document = documents_store[document_id]
    if document.user_id != user_id:
        raise ValueError("Unauthorized")
    
    # Delete from vector database
    # await delete_embeddings_from_vector_db(document_id)
    
    # Remove from store
    del documents_store[document_id]
