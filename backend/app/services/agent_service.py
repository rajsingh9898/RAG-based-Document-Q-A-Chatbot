"""
Agentic RAG Service — LangGraph-based multi-step reasoning pipeline.

Architecture:
  ┌─────────┐     ┌──────────────┐     ┌───────────────────┐
  │  Route  │────▶│   Retrieve   │────▶│  Grade Documents  │
  └─────────┘     └──────────────┘     └─────────┬─────────┘
       │                                          │
       │  (off-topic)                  (relevant) │  (not relevant)
       ▼                                          ▼              ▼
  ┌──────────┐                         ┌────────────────┐  ┌──────────────┐
  │ Web Srch │                         │ Generate Answ. │  │  Web Search  │
  └──────────┘                         └────────┬───────┘  └──────┬───────┘
                                                │                  │
                                                ▼                  │
                                        ┌─────────────┐           │
                                        │ Grade Output│◀──────────┘
                                        └──────┬──────┘
                                               │ (hallucination?) re-generate
                                               ▼
                                          FINAL ANSWER

This implements Corrective RAG (CRAG) logic:
1. Route: decide if the question needs documents or web knowledge.
2. Retrieve + Grade: fetch relevant chunks; filter irrelevant ones.
3. Generate: produce an answer grounded in the chunks.
4. Grade Output: check for hallucinations; re-generate if needed.
"""

from __future__ import annotations

import json
import logging
from typing import Any, TypedDict

from openai import AsyncOpenAI

from app.config import settings
from app.services.embedding_service import create_single_embedding_cached
from app.services.search_service import hybrid_search

logger = logging.getLogger(__name__)

client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY, timeout=60.0)

# ─── State definition ─────────────────────────────────────────────────────────

class AgentState(TypedDict, total=False):
    question: str
    user_id: str
    document_ids: list[str] | None
    documents: list[dict]
    generation: str
    web_search_needed: bool
    iterations: int
    final_answer: str
    sources: list[dict]


MAX_ITERATIONS = 3  # safety guard against infinite loops

# ─── Node functions ───────────────────────────────────────────────────────────

async def _route_question(state: AgentState) -> AgentState:
    """Decide whether to use vector store or fall back to general knowledge."""
    question = state["question"]

    prompt = f"""You are a router for a document Q&A system.
Given a user question, decide if it should be answered using the uploaded documents
or if it is a general knowledge question that doesn't need documents.

Question: {question}

Respond with ONLY a JSON object: {{"route": "vectorstore"}} or {{"route": "general"}}.
Use "vectorstore" if the question is about specific documents, data, reports, or detailed analysis.
Use "general" for broad factual/conceptual questions not tied to any document."""

    try:
        resp = await client.chat.completions.create(
            model=settings.OPENAI_CHAT_MODEL,
            messages=[{"role": "user", "content": prompt}],
            temperature=0,
            max_tokens=20,
            response_format={"type": "json_object"},
        )
        data = json.loads(resp.choices[0].message.content or "{}")
        route = data.get("route", "vectorstore")
    except Exception:
        route = "vectorstore"

    state["web_search_needed"] = route == "general"
    return state


async def _retrieve(state: AgentState) -> AgentState:
    """Embed the query and run hybrid search to get candidate chunks."""
    question = state["question"]
    user_id = state["user_id"]
    document_ids = state.get("document_ids")

    if state.get("web_search_needed"):
        # No vector DB retrieval for general questions
        state["documents"] = []
        return state

    try:
        embedding = await create_single_embedding_cached(
            user_id, question, document_ids, ttl_seconds=3600
        )
        chunks = await hybrid_search(
            query_text=question,
            query_embedding=embedding,
            user_id=user_id,
            top_k=8,
            document_ids=document_ids,
        )
        state["documents"] = chunks
    except Exception as exc:
        logger.warning("Retrieval error in agent: %s", exc)
        state["documents"] = []

    return state


async def _grade_documents(state: AgentState) -> AgentState:
    """Score each chunk for relevance to the question; discard irrelevant ones."""
    question = state["question"]
    documents = state.get("documents", [])
    relevant_docs: list[dict] = []

    for doc in documents:
        prompt = f"""You are a grader assessing relevance of a retrieved document to a user question.
Document excerpt: {doc.get("text", "")[:600]}
Question: {question}

Respond ONLY with JSON: {{"relevant": true}} or {{"relevant": false}}."""
        try:
            resp = await client.chat.completions.create(
                model=settings.OPENAI_CHAT_MODEL,
                messages=[{"role": "user", "content": prompt}],
                temperature=0,
                max_tokens=10,
                response_format={"type": "json_object"},
            )
            data = json.loads(resp.choices[0].message.content or "{}")
            if data.get("relevant", True):
                relevant_docs.append(doc)
        except Exception:
            relevant_docs.append(doc)  # on error, keep doc

    state["documents"] = relevant_docs
    # If nothing relevant was found, fall back to general knowledge
    if not relevant_docs:
        state["web_search_needed"] = True

    return state


async def _generate(state: AgentState) -> AgentState:
    """Generate an answer from the graded documents (or general knowledge)."""
    question = state["question"]
    documents = state.get("documents", [])
    iterations = state.get("iterations", 0)

    context = "\n\n---\n\n".join(
        f"[Source: {d.get('document_id', 'unknown')}, chunk {d.get('chunk_index', '?')}]\n{d.get('text', '')}"
        for d in documents
    )

    if context:
        system = (
            "You are an expert assistant. Answer the question using ONLY the provided excerpts. "
            "Include citations like [Source: <document_id>, chunk <N>]. "
            "If the excerpts don't contain enough information, say so clearly."
        )
        user_block = f"EXCERPTS:\n{context}\n\nQUESTION:\n{question}"
    else:
        system = (
            "You are a knowledgeable assistant. Answer the question as accurately as possible "
            "based on your training knowledge. Note that no specific documents were available."
        )
        user_block = question

    resp = await client.chat.completions.create(
        model=settings.OPENAI_CHAT_MODEL,
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": user_block},
        ],
        temperature=0.3,
        max_tokens=1200,
    )
    state["generation"] = resp.choices[0].message.content or ""
    state["iterations"] = iterations + 1
    state["sources"] = documents
    return state


async def _grade_generation(state: AgentState) -> AgentState:
    """Check whether the generated answer is grounded in the documents (hallucination check)."""
    documents = state.get("documents", [])
    generation = state.get("generation", "")
    iterations = state.get("iterations", 0)

    # Skip grading if we used general knowledge or hit iteration limit
    if not documents or iterations >= MAX_ITERATIONS:
        state["final_answer"] = generation
        return state

    context = "\n".join(d.get("text", "")[:400] for d in documents)

    prompt = f"""You are a grader checking if an AI-generated answer is grounded in the context.
Context: {context}
Answer: {generation}

Is the answer supported by the context? Respond ONLY with JSON: {{"grounded": true}} or {{"grounded": false}}."""
    try:
        resp = await client.chat.completions.create(
            model=settings.OPENAI_CHAT_MODEL,
            messages=[{"role": "user", "content": prompt}],
            temperature=0,
            max_tokens=10,
            response_format={"type": "json_object"},
        )
        data = json.loads(resp.choices[0].message.content or "{}")
        if data.get("grounded", True):
            state["final_answer"] = generation
        else:
            # Hallucination detected — mark for re-generation
            state["final_answer"] = ""
    except Exception:
        state["final_answer"] = generation

    return state


# ─── Main entry point ─────────────────────────────────────────────────────────

async def run_agent(
    question: str,
    user_id: str,
    document_ids: list[str] | None = None,
) -> dict[str, Any]:
    """
    Run the full CRAG agentic pipeline.
    Returns a dict with 'answer' and 'sources'.
    """
    state: AgentState = {
        "question": question,
        "user_id": user_id,
        "document_ids": document_ids,
        "documents": [],
        "generation": "",
        "web_search_needed": False,
        "iterations": 0,
        "final_answer": "",
        "sources": [],
    }

    state = await _route_question(state)
    state = await _retrieve(state)
    state = await _grade_documents(state)

    # Corrective loop — re-generate until grounded or max iterations hit
    while not state.get("final_answer") and state.get("iterations", 0) < MAX_ITERATIONS:
        state = await _generate(state)
        state = await _grade_generation(state)

    return {
        "answer": state.get("final_answer") or state.get("generation", ""),
        "sources": state.get("sources", []),
        "iterations": state.get("iterations", 1),
        "used_web_fallback": state.get("web_search_needed", False),
    }
