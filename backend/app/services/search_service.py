from rank_bm25 import BM25Okapi
from app.services.vector_service import search_similar
from typing import List, Dict, Any
import logging

logger = logging.getLogger(__name__)

async def hybrid_search(
    query_text: str,
    query_embedding: List[float],
    user_id: str,
    top_k: int = 5,
    document_ids: List[str] = None
) -> List[Dict[str, Any]]:
    """
    Perform hybrid search using Dense vector similarity + Sparse BM25 reranking.
    """
    # 1. Dense retrieval using existing vector service
    # We fetch a larger pool (e.g., top_k * 3) to allow for effective reranking
    dense_results = await search_similar(
        query_embedding=query_embedding,
        user_id=user_id,
        top_k=top_k * 3,
        document_ids=document_ids
    )

    if not dense_results:
        return []

    # 2. Extract texts for BM25 reranking
    corpus = [result["text"] for result in dense_results]
    tokenized_corpus = [doc.lower().split(" ") for doc in corpus]
    
    # 3. Apply BM25 Sparse grading
    bm25 = BM25Okapi(tokenized_corpus)
    tokenized_query = query_text.lower().split(" ")
    bm25_scores = bm25.get_scores(tokenized_query)
    
    # Normalize BM25 scores to [0, 1] range to combine with cosine similarity reliably
    max_bm25 = max(bm25_scores) if max(bm25_scores) > 0 else 1
    normalized_bm25 = [score / max_bm25 for score in bm25_scores]
    
    # 4. Rerank using combined score (alpha * dense_score + (1 - alpha) * sparse_score)
    alpha = 0.6 # Weight of dense vs sparse
    reranked_results = []
    
    for i, result in enumerate(dense_results):
        combined_score = (alpha * result["score"]) + ((1 - alpha) * normalized_bm25[i])
        
        reranked_results.append({
            "document_id": result["document_id"],
            "chunk_index": result["chunk_index"],
            "text": result["text"],
            "score": round(combined_score, 4), # Overwrite with combined
            "dense_score": round(result["score"], 4),
            "sparse_score": round(normalized_bm25[i], 4)
        })
        
    # Sort by new combined score descending
    reranked_results.sort(key=lambda x: x["score"], reverse=True)
    
    # Return Top K
    return reranked_results[:top_k]
