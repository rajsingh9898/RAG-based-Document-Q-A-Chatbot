from openai import AsyncOpenAI
from app.config import settings
import tiktoken

client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)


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


def count_tokens(text: str) -> int:
    """Count tokens in text using tiktoken"""
    encoding = tiktoken.encoding_for_model(settings.OPENAI_CHAT_MODEL)
    return len(encoding.encode(text))
