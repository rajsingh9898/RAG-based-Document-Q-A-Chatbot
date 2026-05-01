import sys
import json
import logging
from typing import Optional, Dict

logger = logging.getLogger(__name__)

# Fallback in-memory cache if Redis is unavailable
_in_memory_cache: Dict[str, str] = {}
_redis_client = None

try:
    import redis
    # Attempt to connect to a local Redis instance
    _redis_client = redis.Redis(host='localhost', port=6379, db=0, decode_responses=True)
    _redis_client.ping()  # test connection
    logger.info("Connected to Redis for semantic caching.")
except (ImportError, Exception) as e:
    logger.warning(f"Failed to connect to Redis ({e}). Falling back to in-memory cache.")
    _redis_client = None


async def get_cached_response(query_text: str) -> Optional[dict]:
    """
    Retrieve exactly matched query response. 
    (For true semantic cache, we would use vector search over cached embeddings. 
    Here we use exact string matches as a lightweight simulation).
    """
    cache_key = f"cache:{query_text.lower().strip()}"
    
    if _redis_client:
        try:
            cached_data = _redis_client.get(cache_key)
            if cached_data:
                return json.loads(cached_data)
        except Exception:
            pass
            
    # Fallback checking
    if cache_key in _in_memory_cache:
        return json.loads(_in_memory_cache[cache_key])
        
    return None


async def cache_response(query_text: str, response_data: dict, ttl_seconds: int = 3600):
    """
    Store the response for the given query.
    """
    cache_key = f"cache:{query_text.lower().strip()}"
    data_str = json.dumps(response_data)
    
    if _redis_client:
        try:
            _redis_client.setex(cache_key, ttl_seconds, data_str)
            return
        except Exception:
            pass
            
    # Fallback to in-memory
    _in_memory_cache[cache_key] = data_str
