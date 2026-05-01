from openai import AsyncOpenAI
from app.config import settings
from app.models.schemas import ChatResponse
from app.services.embedding_service import create_single_embedding
from app.services.vector_service import search_similar
from app.services.search_service import hybrid_search
from app.services.cache_service import get_cached_response, cache_response
import json
from datetime import datetime
from app.models.schemas import Conversation

client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)

# In-memory storage for conversations and history
conversations_store = {}
history_store = {}

async def get_user_conversations(user_id: str) -> list[dict]:
    return [c for c in conversations_store.values() if c["user_id"] == user_id]

async def get_history(conversation_id: str) -> list[dict]:
    return history_store.get(conversation_id, [])


async def process_chat_message(
    message: str,
    user_id: str,
    conversation_id: str = None,
    document_ids: list[str] = None,
    custom_prompt: str = None,
    model: str = None
) -> ChatResponse:
    """Process chat message using RAG approach"""

    # Generate conversation ID if not provided
    if not conversation_id:
        conversation_id = str(uuid.uuid4())

    # Check semantic cache first
    cached_data = await get_cached_response(message)
    if cached_data:
        # Just wrap the string back into a full response
        # Ensure conversation ID matches current context
        cached_data["conversation_id"] = conversation_id
        return ChatResponse(**cached_data)

    # Create embedding for the query
    query_embedding = await create_single_embedding(message)

    # Search for relevant document chunks using hybrid search
    relevant_chunks = await hybrid_search(
        query_text=message,
        query_embedding=query_embedding,
        user_id=user_id,
        top_k=5,
        document_ids=document_ids
    )

    # Calculate confidence score based on chunk scores
    confidence_score = calculate_confidence(relevant_chunks)

    # Build context from relevant chunks
    context = "\n\n".join([chunk["text"] for chunk in relevant_chunks])

    # Generate response using specified model
    response_text = await generate_response(message, context, custom_prompt, model)

    # Generate follow_up_suggestions
    follow_up_suggestions = await generate_follow_up_suggestions(message, context, model)

    # Create response
    response_data = {
        "message_id": str(uuid.uuid4()),
        "conversation_id": conversation_id,
        "response": response_text,
        "sources": [
            {
                "document_id": chunk["document_id"],
                "chunk_index": chunk["chunk_index"],
                "score": chunk["score"],
                "text": chunk.get("text", "")
            }
            for chunk in relevant_chunks
        ],
        "confidence_score": confidence_score,
        "follow_up_suggestions": follow_up_suggestions
    }
    
    # Store in semantic cache
    await cache_response(message, response_data)
    
    # Store conversation and history locally
    if conversation_id not in conversations_store:
        conversations_store[conversation_id] = {
            "id": conversation_id,
            "user_id": user_id,
            "title": message[:50] + "...",
            "created_at": datetime.utcnow()
        }
    
    if conversation_id not in history_store:
        history_store[conversation_id] = []
        
    history_store[conversation_id].append({
        "role": "user",
        "content": message,
        "timestamp": datetime.utcnow().isoformat()
    })
    history_store[conversation_id].append({
        "role": "assistant",
        "content": response_text,
        "timestamp": datetime.utcnow().isoformat()
    })

    return ChatResponse(**response_data)


def calculate_confidence(chunks: list) -> float:
    """Calculate confidence score based on chunk similarity scores"""
    if not chunks:
        return 0.0
    avg_score = sum(chunk["score"] for chunk in chunks) / len(chunks)
    return round(avg_score * 100, 2)


async def generate_follow_up_suggestions(question: str, context: str, model: str = None) -> list[str]:
    """Generate follow-up question suggestions"""
    prompt = f"""Based on this context and question, suggest 3 follow-up questions:

Context: {context[:500]}
Question: {question}

Suggest 3 relevant follow-up questions as a JSON array of strings."""

    try:
        selected_model = model if model else settings.OPENAI_CHAT_MODEL
        response = await client.chat.completions.create(
            model=selected_model,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.7,
            max_tokens=200
        )
        # Parse response to extract questions
        # For now, return placeholder
        return ["What more can you tell me about this?", "How does this relate to other topics?", "Can you provide examples?"]
    except Exception:
        return []


async def generate_response(query: str, context: str, custom_prompt: str = None, model: str = None) -> str:
    """Generate response using LLM with context from documents"""
    default_system_prompt = """You are a helpful assistant that answers questions based on the provided document context.
If the answer is not in the context, say so clearly. Always cite the source of your information by mentioning [Source: Document Name, Chunk X]."""

    system_prompt = custom_prompt if custom_prompt else default_system_prompt

    user_prompt = f"""Context from documents:
{context}

User question: {query}

Please provide a helpful answer based on the context above. Include citations to the source documents and chunk numbers in your response."""

    try:
        selected_model = model if model else settings.OPENAI_CHAT_MODEL
        response = await client.chat.completions.create(
            model=selected_model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            temperature=0.7,
            max_tokens=1000
        )

        return response.choices[0].message.content
    except Exception as e:
        raise Exception(f"Error generating response: {str(e)}")
