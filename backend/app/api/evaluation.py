"""
Evaluation API — exposes RAG quality scoring to authenticated users.

Endpoints:
  POST /api/evaluation/score   — score a single Q&A turn
  POST /api/evaluation/batch   — score a list of Q&A turns
"""

from __future__ import annotations

from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from app.evaluation.ragas_evaluator import EvaluationResult, batch_evaluate, evaluate_rag_response
from app.security.auth import AuthenticatedUser, get_current_user

router = APIRouter()


# ─── Request / Response schemas ───────────────────────────────────────────────

class SingleEvalRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=2000)
    answer: str = Field(..., min_length=1, max_length=8000)
    contexts: List[str] = Field(..., min_length=1, max_items=20)
    ground_truth: Optional[str] = Field(None, max_length=4000)


class BatchEvalRequest(BaseModel):
    test_cases: List[SingleEvalRequest] = Field(..., min_length=1, max_items=50)


class EvalResponse(BaseModel):
    question: str
    answer: str
    context_relevance: float
    faithfulness: float
    answer_relevance: float
    answer_correctness: Optional[float]
    overall_score: float
    reasoning: dict


# ─── Routes ───────────────────────────────────────────────────────────────────

@router.post("/score", response_model=EvalResponse, summary="Score a single RAG response")
async def score_single(
    body: SingleEvalRequest,
    user=Depends(get_current_user),
):
    """
    Runs the LLM-judge evaluation pipeline on a single Q&A turn.
    Returns context relevance, faithfulness, answer relevance, and an overall score.
    """
    try:
        result: EvaluationResult = await evaluate_rag_response(
            question=body.question,
            answer=body.answer,
            retrieved_contexts=body.contexts,
            ground_truth=body.ground_truth,
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Evaluation failed: {exc}") from exc

    return EvalResponse(
        question=result.question,
        answer=result.answer,
        context_relevance=result.context_relevance,
        faithfulness=result.faithfulness,
        answer_relevance=result.answer_relevance,
        answer_correctness=result.answer_correctness,
        overall_score=result.overall_score,
        reasoning=result.reasoning or {},
    )


@router.post("/batch", response_model=List[EvalResponse], summary="Batch evaluate multiple Q&A turns")
async def score_batch(
    body: BatchEvalRequest,
    user=Depends(get_current_user),
):
    """
    Evaluates a list of Q&A test cases.
    Useful for regression testing your RAG pipeline after changes.
    """
    cases = [
        {
            "question": tc.question,
            "answer": tc.answer,
            "contexts": tc.contexts,
            "ground_truth": tc.ground_truth,
        }
        for tc in body.test_cases
    ]
    try:
        results = await batch_evaluate(cases)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Batch evaluation failed: {exc}") from exc

    return [
        EvalResponse(
            question=r["question"],
            answer=r["answer"],
            context_relevance=r["context_relevance"],
            faithfulness=r["faithfulness"],
            answer_relevance=r["answer_relevance"],
            answer_correctness=r.get("answer_correctness"),
            overall_score=r.get("overall_score", 0.0),
            reasoning=r.get("reasoning", {}),
        )
        for r in results
    ]
