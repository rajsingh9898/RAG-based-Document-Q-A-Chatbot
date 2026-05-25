"""
RAG Evaluation Service — automated scoring of retrieval and generation quality.

Metrics computed:
  ┌─────────────────────────────┬──────────────────────────────────────────────┐
  │ Metric                      │ What it measures                             │
  ├─────────────────────────────┼──────────────────────────────────────────────┤
  │ context_relevance           │ Are the retrieved chunks relevant to the Q?  │
  │ faithfulness                │ Is the answer grounded in the chunks?        │
  │ answer_relevance            │ Does the answer actually address the Q?      │
  │ context_recall (optional)   │ Does the context cover the expected answer?  │
  └─────────────────────────────┴──────────────────────────────────────────────┘

Each metric is computed using an LLM judge (GPT-4o-mini) with structured JSON
output for reliability and reproducibility.
"""

from __future__ import annotations

import json
import logging
from dataclasses import asdict, dataclass
from typing import Optional

from openai import AsyncOpenAI

from app.config import settings

logger = logging.getLogger(__name__)
client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY, timeout=60.0)


@dataclass
class EvaluationResult:
    """Scores for a single Q&A turn. All scores are in [0.0, 1.0]."""

    question: str
    answer: str
    context_relevance: float = 0.0
    faithfulness: float = 0.0
    answer_relevance: float = 0.0
    # Optional ground-truth metric (requires a reference answer)
    answer_correctness: Optional[float] = None
    # Raw reasoning returned by the judge model
    reasoning: dict = None  # type: ignore[assignment]

    def __post_init__(self):
        if self.reasoning is None:
            self.reasoning = {}

    def to_dict(self) -> dict:
        return asdict(self)

    @property
    def overall_score(self) -> float:
        """Weighted aggregate score."""
        weights = {"context_relevance": 0.3, "faithfulness": 0.4, "answer_relevance": 0.3}
        return round(
            sum(getattr(self, k) * w for k, w in weights.items()),
            4,
        )


# ─── Individual metric evaluators ─────────────────────────────────────────────

async def _score_context_relevance(question: str, contexts: list[str]) -> tuple[float, str]:
    """Score: how relevant are the retrieved chunks to the question?"""
    context_text = "\n\n---\n\n".join(c[:600] for c in contexts[:5])

    prompt = f"""You are an expert RAG evaluator.

Question: {question}

Retrieved context:
{context_text}

Rate how relevant the retrieved context is to the question on a scale of 0.0 to 1.0.
- 1.0 = all context is directly relevant and useful
- 0.5 = some context is relevant, some is irrelevant
- 0.0 = none of the context is relevant

Respond ONLY with JSON: {{"score": <float>, "reason": "<one sentence>"}}"""

    return await _llm_score(prompt)


async def _score_faithfulness(question: str, answer: str, contexts: list[str]) -> tuple[float, str]:
    """Score: is the answer grounded in the context (no hallucinations)?"""
    context_text = "\n\n---\n\n".join(c[:600] for c in contexts[:5])

    prompt = f"""You are an expert RAG evaluator checking for hallucinations.

Question: {question}
Context: {context_text}
Answer: {answer}

Rate how faithful/grounded the answer is to the context (no hallucinations) on a scale of 0.0 to 1.0.
- 1.0 = every claim in the answer is supported by the context
- 0.5 = most claims are supported; minor unsupported statements present
- 0.0 = answer contradicts or invents information not in the context

Respond ONLY with JSON: {{"score": <float>, "reason": "<one sentence>"}}"""

    return await _llm_score(prompt)


async def _score_answer_relevance(question: str, answer: str) -> tuple[float, str]:
    """Score: does the answer actually address the question?"""
    prompt = f"""You are an expert RAG evaluator.

Question: {question}
Answer: {answer}

Rate how relevant the answer is to the question on a scale of 0.0 to 1.0.
- 1.0 = answer directly and completely addresses the question
- 0.5 = answer is partially on-topic but misses key aspects
- 0.0 = answer is completely off-topic or refuses to answer without reason

Respond ONLY with JSON: {{"score": <float>, "reason": "<one sentence>"}}"""

    return await _llm_score(prompt)


async def _score_answer_correctness(
    question: str, answer: str, ground_truth: str
) -> tuple[float, str]:
    """Score: how correct is the answer compared to a reference? (optional)"""
    prompt = f"""You are an expert RAG evaluator with access to the ground truth.

Question: {question}
Ground truth answer: {ground_truth}
Model answer: {answer}

Rate the correctness of the model answer relative to the ground truth on 0.0 to 1.0.
- 1.0 = factually identical or semantically equivalent
- 0.5 = partially correct with some missing or inaccurate details
- 0.0 = factually wrong or completely different

Respond ONLY with JSON: {{"score": <float>, "reason": "<one sentence>"}}"""

    return await _llm_score(prompt)


async def _llm_score(prompt: str) -> tuple[float, str]:
    """Helper: call the LLM judge and extract a (score, reason) pair."""
    try:
        resp = await client.chat.completions.create(
            model="gpt-4o-mini",  # cheaper judge model is fine
            messages=[{"role": "user", "content": prompt}],
            temperature=0,
            max_tokens=80,
            response_format={"type": "json_object"},
        )
        data = json.loads(resp.choices[0].message.content or "{}")
        score = float(data.get("score", 0.5))
        score = max(0.0, min(1.0, score))  # clamp to [0, 1]
        reason = str(data.get("reason", ""))
        return score, reason
    except Exception as exc:
        logger.warning("LLM judge call failed: %s", exc)
        return 0.5, "evaluation unavailable"


# ─── Main evaluation entry point ──────────────────────────────────────────────

async def evaluate_rag_response(
    question: str,
    answer: str,
    retrieved_contexts: list[str],
    ground_truth: Optional[str] = None,
) -> EvaluationResult:
    """
    Run all evaluation metrics for a single Q&A turn.

    Args:
        question: The user's question.
        answer: The LLM-generated answer.
        retrieved_contexts: List of text strings from retrieved chunks.
        ground_truth: Optional reference answer for correctness scoring.

    Returns:
        EvaluationResult with all metric scores.
    """
    ctx_rel_score, ctx_rel_reason = await _score_context_relevance(question, retrieved_contexts)
    faith_score, faith_reason = await _score_faithfulness(question, answer, retrieved_contexts)
    ans_rel_score, ans_rel_reason = await _score_answer_relevance(question, answer)

    result = EvaluationResult(
        question=question,
        answer=answer,
        context_relevance=ctx_rel_score,
        faithfulness=faith_score,
        answer_relevance=ans_rel_score,
        reasoning={
            "context_relevance": ctx_rel_reason,
            "faithfulness": faith_reason,
            "answer_relevance": ans_rel_reason,
        },
    )

    if ground_truth:
        corr_score, corr_reason = await _score_answer_correctness(question, answer, ground_truth)
        result.answer_correctness = corr_score
        result.reasoning["answer_correctness"] = corr_reason

    logger.info(
        "RAG evaluation complete",
        extra={
            "question_preview": question[:80],
            "overall_score": result.overall_score,
            "context_relevance": ctx_rel_score,
            "faithfulness": faith_score,
            "answer_relevance": ans_rel_score,
        },
    )

    return result


async def batch_evaluate(test_cases: list[dict]) -> list[dict]:
    """
    Run evaluation over a list of test cases.

    Each test case dict should have:
        - question (str)
        - answer (str)
        - contexts (list[str])
        - ground_truth (str, optional)

    Returns a list of result dicts with scores.
    """
    results = []
    for case in test_cases:
        result = await evaluate_rag_response(
            question=case["question"],
            answer=case["answer"],
            retrieved_contexts=case.get("contexts", []),
            ground_truth=case.get("ground_truth"),
        )
        results.append(result.to_dict())
    return results
