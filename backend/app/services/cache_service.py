from __future__ import annotations

import hashlib
import json
import logging
from typing import Any, Mapping, Optional, Sequence

from app.config import settings

logger = logging.getLogger(__name__)

# Fallback in-memory cache if Redis is unavailable
_in_memory_cache: dict[str, str] = {}
_redis_client: Any = None

try:
    import redis

    _redis_client = redis.Redis.from_url(settings.REDIS_URL, decode_responses=True)
    _redis_client.ping()  # test connection
    logger.info("Connected to Redis for caching.")
except (ImportError, Exception) as e:
    logger.warning("Failed to connect to Redis (%s). Falling back to in-memory cache.", e)
    _redis_client = None


CACHE_KEY_PREFIX_CHAT_RESP: str = "rag:v1:chat_resp"
CACHE_KEY_PREFIX_QUERY_EMB: str = "rag:v1:query_emb"


def build_chat_response_cache_payload(
    *,
    firebase_uid: str,
    message: str,
    document_ids: Optional[Sequence[str]],
    history_turns: Sequence[Mapping[str, str]],
) -> dict[str, Any]:
    """Canonical payload hashed for retrieval cache lookups (response cache)."""

    doc_ids_normalized = sorted([d for d in (document_ids or []) if isinstance(d, str) and d])
    turns_normalized: list[dict[str, str]] = []
    for item in history_turns:
        role = str(item.get("role", "") or "").strip().lower()
        content = str(item.get("content", "") or "").strip()
        turns_normalized.append({"role": role, "content": content})

    return {
        "uid": firebase_uid,
        "message": message,
        "documents": doc_ids_normalized,
        "history": turns_normalized,
    }


def rag_response_cache_key(payload: Mapping[str, Any]) -> str:
    """Stable SHA256 key for hashed cache entries (TTL applied at set-time)."""

    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
    digest = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
    return f"{CACHE_KEY_PREFIX_CHAT_RESP}:{digest}"


async def get_cached_chat_response(payload: Mapping[str, Any]) -> Optional[dict[str, Any]]:
    """Load cached ChatResponse-compatible dict keyed by hashed payload."""

    redis_key = rag_response_cache_key(payload)

    if _redis_client:
        try:
            cached_data = _redis_client.get(redis_key)
            if cached_data:
                return json.loads(cached_data)
        except Exception:
            pass

    if redis_key in _in_memory_cache:
        return json.loads(_in_memory_cache[redis_key])

    return None


async def cache_chat_response(
    payload: Mapping[str, Any],
    response_data: dict[str, Any],
    ttl_seconds: int = 3600,
) -> None:
    """Store response under deterministic hash key with TTL (default 1 hour)."""

    redis_key = rag_response_cache_key(payload)
    data_str = json.dumps(response_data)

    if _redis_client:
        try:
            _redis_client.setex(redis_key, ttl_seconds, data_str)
            return
        except Exception:
            pass

    _in_memory_cache[redis_key] = data_str


def build_query_embedding_cache_payload(
    *,
    firebase_uid: str,
    message: str,
    document_ids: Optional[Sequence[str]],
) -> dict[str, Any]:
    doc_ids_normalized = sorted([d for d in (document_ids or []) if isinstance(d, str) and d])
    return {
        "uid": firebase_uid,
        "message": message,
        "documents": doc_ids_normalized,
        "embedding_model_version": settings.OPENAI_EMBEDDING_MODEL,
    }


def query_embedding_cache_key(payload: Mapping[str, Any]) -> str:
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
    digest = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
    return f"{CACHE_KEY_PREFIX_QUERY_EMB}:{digest}"


async def get_cached_query_embedding(payload: Mapping[str, Any]) -> Optional[list[float]]:
    redis_key = query_embedding_cache_key(payload)

    if _redis_client:
        try:
            raw = _redis_client.get(redis_key)
            if raw:
                data = json.loads(raw)
                if isinstance(data, list) and data and isinstance(data[0], (float, int)):
                    return [float(x) for x in data]
        except Exception:
            pass

    if redis_key in _in_memory_cache:
        data = json.loads(_in_memory_cache[redis_key])
        if isinstance(data, list) and data:
            return [float(x) for x in data]

    return None


async def cache_query_embedding(
    payload: Mapping[str, Any],
    vector: Sequence[float],
    ttl_seconds: int = 3600,
) -> None:
    redis_key = query_embedding_cache_key(payload)
    data_str = json.dumps(list(vector))

    if _redis_client:
        try:
            _redis_client.setex(redis_key, ttl_seconds, data_str)
            return
        except Exception:
            pass

    _in_memory_cache[redis_key] = data_str
