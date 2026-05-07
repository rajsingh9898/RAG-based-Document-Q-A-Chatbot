from __future__ import annotations

from typing import List

import pybreaker
from pinecone import Pinecone, ServerlessSpec

from app.config import settings

# Initialize Pinecone
pc = Pinecone(api_key=settings.PINECONE_API_KEY)

# Get or create index
index_name = settings.PINECONE_INDEX_NAME

try:
    existing_indexes = pc.list_indexes()
    index_names = [idx['name'] for idx in existing_indexes]
    if index_name not in index_names:
        pc.create_index(
            name=index_name,
            dimension=1536,  # OpenAI embedding dimension
            metric="cosine",
            spec=ServerlessSpec(
                cloud="aws",
                region=settings.PINECONE_ENVIRONMENT
            )
        )
        print(f"Created Pinecone index: {index_name}")
    else:
        print(f"Pinecone index already exists: {index_name}")
except Exception as e:
    print(f"Pinecone index creation warning: {e}")

index = pc.Index(index_name)

_pinecone_breaker = pybreaker.CircuitBreaker(fail_max=5, reset_timeout=60)


async def store_embeddings(
    document_id: str,
    user_id: str,
    chunks: List[str],
    embeddings: List[List[float]]
) -> None:
    """Store document chunks and embeddings in Pinecone"""
    vectors = []
    for i, (chunk, embedding) in enumerate(zip(chunks, embeddings)):
        vector_id = f"{document_id}_{i}"
        vectors.append({
            "id": vector_id,
            "values": embedding,
            "metadata": {
                "document_id": document_id,
                "chunk_index": i,
                "text": chunk
            }
        })
    
    # Upsert vectors in batches
    batch_size = 100
    for i in range(0, len(vectors), batch_size):
        batch = vectors[i:i + batch_size]
        # Security: namespace == firebase_uid isolates user vectors at the index level.
        _pinecone_breaker.call(index.upsert, vectors=batch, namespace=user_id)


async def search_similar(
    query_embedding: List[float],
    user_id: str,
    top_k: int = 5,
    document_ids: List[str] = None
) -> List[dict]:
    """Search for similar chunks in Pinecone"""
    filter_dict: dict = {}
    if document_ids:
        filter_dict["document_id"] = {"$in": document_ids}
    
    try:
        results = _pinecone_breaker.call(
            index.query,
            vector=query_embedding,
            top_k=top_k,
            include_metadata=True,
            namespace=user_id,
            filter=filter_dict if filter_dict else None,
        )
    except pybreaker.CircuitBreakerError:
        # Fail open (retrieve nothing) with a clear upstream error message.
        return []
    except Exception:
        return []
    
    return [
        {
            "text": match.metadata["text"],
            "document_id": match.metadata["document_id"],
            "chunk_index": match.metadata["chunk_index"],
            "score": match.score
        }
        for match in results.matches
    ]


async def delete_document_embeddings(document_id: str, user_id: str) -> None:
    """Delete all embeddings for a document"""
    # Get all vectors for the document
    # This requires listing vectors, which may need a different approach
    # For now, we'll delete by prefix if supported
    try:
        _pinecone_breaker.call(index.delete, filter={"document_id": document_id}, namespace=user_id)
    except Exception as e:
        print(f"Error deleting embeddings: {e}")
