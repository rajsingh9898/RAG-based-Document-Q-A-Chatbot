from __future__ import annotations

from openai import AsyncOpenAI
from tenacity import retry, stop_after_attempt, wait_exponential_jitter

from app.config import settings
from app.services import cache_service as _cache_service
import tiktoken

client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY, timeout=30.0)


@retry(wait=wait_exponential_jitter(initial=1, max=10), stop=stop_after_attempt(3), reraise=True)
async def create_embeddings(texts: list[str]) -> list[list[float]]:
    """Create embeddings for a list of texts using OpenAI"""
    try:
        response = await client.embeddings.create(
            model=settings.OPENAI_EMBEDDING_MODEL,
            input=texts
        )
        return [item.embedding for item in response.data]
    except Exception as e:
        raise Exception(f"Error creating embeddings: {str(e)}")


async def create_single_embedding(text: str) -> list[float]:
    """Create embedding for a single text"""
    embeddings = await create_embeddings([text])
    return embeddings[0]


async def create_single_embedding_cached(
    firebase_uid: str,
    text: str,
    document_ids: list[str] | None,
    *,
    ttl_seconds: int = 3600,
) -> list[float]:
    """Create a single query embedding; cache in Redis (1h TTL) by stable query hash."""

    payload = _cache_service.build_query_embedding_cache_payload(
        firebase_uid=firebase_uid,
        message=text,
        document_ids=document_ids,
    )
    cached = await _cache_service.get_cached_query_embedding(payload)
    if cached is not None:
        return cached

    vector = await create_single_embedding(text)
    await _cache_service.cache_query_embedding(payload, vector, ttl_seconds=ttl_seconds)
    return vector


def count_tokens(text: str) -> int:
    """Count tokens in text using tiktoken"""
    encoding = tiktoken.encoding_for_model(settings.OPENAI_CHAT_MODEL)
    return len(encoding.encode(text))
