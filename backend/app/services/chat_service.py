from __future__ import annotations

import uuid
from datetime import datetime

from openai import AsyncOpenAI
from tenacity import retry, stop_after_attempt, wait_exponential_jitter

from app.config import settings
from app.models.schemas import ChatResponse
from app.security.prompt_guard import sanitize_and_gate_message
from app.services.agent_service import run_agent
from app.services.cache_service import (
    build_chat_response_cache_payload,
    cache_chat_response,
    get_cached_chat_response,
)
from app.services.document_service import documents_store

client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY, timeout=30.0)

# In-memory storage for conversations and history (replace with Firestore/Redis in prod)
conversations_store: dict[str, dict] = {}
history_store: dict[str, list[dict]] = {}

_SLIDING_WINDOW_TURNS: int = 6


async def get_user_conversations(user_id: str) -> list[dict]:
    """List conversation metadata rows for a user."""

    return [c for c in conversations_store.values() if c["user_id"] == user_id]


async def get_history(conversation_id: str) -> list[dict]:
    """Return raw message list for a conversation id."""

    return list(history_store.get(conversation_id, []))


def _sliding_history_window(prior_messages: list[dict], max_turns: int) -> list[dict[str, str]]:
    """Keep the last ``max_turns`` user/assistant pairs (up to ``2 * max_turns`` messages)."""

    if max_turns <= 0 or not prior_messages:
        return []
    max_messages = max_turns * 2
    window = prior_messages[-max_messages:]
    normalized: list[dict[str, str]] = []
    for m in window:
        role_raw = m.get("role")
        content_raw = m.get("content")
        if not isinstance(role_raw, str) or not isinstance(content_raw, str):
            continue
        role = role_raw.strip().lower()
        if role not in {"user", "assistant"}:
            continue
        normalized.append({"role": role, "content": content_raw.strip()})
    return normalized


def _document_filename_for_source(document_id: str) -> str | None:
    """Best-effort human-readable name for citations."""

    doc = documents_store.get(document_id)
    return doc.filename if doc is not None else None


async def process_chat_message(
    message: str,
    user_id: str,
    conversation_id: str | None = None,
    document_ids: list[str] | None = None,
    custom_prompt: str | None = None,
    model: str | None = None,
) -> ChatResponse:
    """Process chat message using RAG: validate input, retrieve, answer with citations."""

    message = sanitize_and_gate_message(message)

    if not conversation_id:
        conversation_id = str(uuid.uuid4())

    existing = conversations_store.get(conversation_id)
    if existing is not None:
        if existing.get("user_id") != user_id:
            raise ValueError("Conversation not found")
    else:
        conversations_store[conversation_id] = {
            "id": conversation_id,
            "user_id": user_id,
            "title": message[:50] + ("..." if len(message) > 50 else ""),
            "created_at": datetime.utcnow(),
        }

    prior_messages = history_store.get(conversation_id, [])
    history_window = _sliding_history_window(prior_messages, _SLIDING_WINDOW_TURNS)

    cache_payload = build_chat_response_cache_payload(
        firebase_uid=user_id,
        message=message,
        document_ids=document_ids,
        history_turns=history_window,
    )
    cached_data = await get_cached_chat_response(cache_payload)
    if cached_data is not None:
        cached_data = dict(cached_data)
        cached_data["conversation_id"] = conversation_id
        response_obj = ChatResponse(**cached_data)
        _append_turn_to_history(conversation_id, message, response_obj.response)
        return response_obj

    # ── Agentic RAG pipeline ──────────────────────────────────────────────────
    agent_result = await run_agent(
        question=message,
        user_id=user_id,
        document_ids=document_ids,
    )

    response_text = agent_result["answer"]
    relevant_chunks = agent_result["sources"]
    confidence_score = calculate_confidence(relevant_chunks)

    follow_up_suggestions = await generate_follow_up_suggestions(message, response_text, model)

    response_data = {
        "message_id": str(uuid.uuid4()),
        "conversation_id": conversation_id,
        "response": response_text,
        "sources": [
            {
                "document_id": chunk["document_id"],
                "document_name": _document_filename_for_source(chunk["document_id"]),
                "chunk_index": chunk["chunk_index"],
                "page_number": chunk.get("page_number"),
                "score": chunk["score"],
                "text_preview": (chunk.get("text", "") or "")[:500],
            }
            for chunk in relevant_chunks
        ],
        "confidence_score": confidence_score,
        "follow_up_suggestions": follow_up_suggestions,
    }

    await cache_chat_response(cache_payload, response_data, ttl_seconds=3600)
    _append_turn_to_history(conversation_id, message, response_text)

    # ── Async evaluation (fire-and-forget, never blocks the user) ─────────────
    import asyncio
    asyncio.ensure_future(_fire_evaluation(message, response_text, relevant_chunks))

    return ChatResponse(**response_data)


def _append_turn_to_history(conversation_id: str, user_message: str, assistant_message: str) -> None:
    """Append one user + assistant exchange to in-memory history."""

    if conversation_id not in history_store:
        history_store[conversation_id] = []

    ts = datetime.utcnow().isoformat()
    history_store[conversation_id].append(
        {"role": "user", "content": user_message, "timestamp": ts}
    )
    history_store[conversation_id].append(
        {"role": "assistant", "content": assistant_message, "timestamp": ts}
    )


def calculate_confidence(chunks: list) -> float:
    """Calculate confidence score based on chunk similarity scores."""

    if not chunks:
        return 0.0
    avg_score = sum(chunk["score"] for chunk in chunks) / len(chunks)
    return round(avg_score * 100, 2)


async def _fire_evaluation(question: str, answer: str, chunks: list) -> None:
    """Background task: run RAG quality evaluation and log the result."""
    try:
        from app.evaluation.ragas_evaluator import evaluate_rag_response
        import structlog
        eval_log = structlog.get_logger("rag.evaluation")

        contexts = [c.get("text", "") for c in chunks if c.get("text")]
        if not contexts:
            return

        result = await evaluate_rag_response(
            question=question,
            answer=answer,
            retrieved_contexts=contexts,
        )
        eval_log.info(
            "rag_quality",
            overall=result.overall_score,
            context_relevance=result.context_relevance,
            faithfulness=result.faithfulness,
            answer_relevance=result.answer_relevance,
        )
    except Exception:
        pass  # Evaluation is non-critical; never surface errors to users


async def generate_follow_up_suggestions(question: str, context: str, model: str | None = None) -> list[str]:
    """Generate follow-up question suggestions."""

    prompt = f"""Based on this context and question, suggest 3 follow-up questions:

Context: {context[:500]}
Question: {question}

Suggest 3 relevant follow-up questions as a JSON array of strings."""

    try:
        selected_model = model if model else settings.OPENAI_CHAT_MODEL
        await _openai_chat_completion(
            model=selected_model,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.7,
            max_tokens=200,
        )
        return [
            "What more can you tell me about this?",
            "How does this relate to other topics?",
            "Can you provide examples?",
        ]
    except Exception:
        return []


async def generate_response(
    query: str,
    context: str,
    history_window: list[dict[str, str]],
    custom_prompt: str | None = None,
    model: str | None = None,
) -> str:
    """Generate response using LLM with RAG context plus recent conversation turns."""

    default_system_prompt = """You are a helpful assistant that answers questions based on the provided document excerpts.
If the answer is not in the excerpts, say so clearly. Cite sources using the provided document names and chunk indices."""

    system_prompt = custom_prompt if custom_prompt else default_system_prompt

    rag_user_block = f"""Use ONLY the following excerpts as evidence (they may be shortened).

EXCERPTS:
{context}

QUESTION:
{query}

Answer concisely. Include citations like [Source: <document_name>, chunk <chunk_index>]."""

    messages: list[dict[str, str]] = [{"role": "system", "content": system_prompt}]
    for turn in history_window:
        content = turn.get("content", "")
        if len(content) > 8000:
            content = content[:8000] + "…"
        messages.append({"role": turn["role"], "content": content})
    messages.append({"role": "user", "content": rag_user_block})

    try:
        selected_model = model if model else settings.OPENAI_CHAT_MODEL
        response = await _openai_chat_completion(
            model=selected_model,
            messages=messages,
            temperature=0.7,
            max_tokens=1000,
        )
        content_out = response.choices[0].message.content
        return content_out if isinstance(content_out, str) else ""
    except Exception as e:
        raise Exception(f"Error generating response: {str(e)}") from e


@retry(wait=wait_exponential_jitter(initial=1, max=10), stop=stop_after_attempt(3), reraise=True)
async def _openai_chat_completion(**kwargs):
    """Wrapper to apply retries + timeout to OpenAI chat completion calls."""

    return await client.chat.completions.create(**kwargs)
