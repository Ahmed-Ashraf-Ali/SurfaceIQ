"""Retrieval evaluation metrics (MRR, nDCG, keyword coverage) for SurfaceIQ RAG.

Adapted from AI_Reference/RagSystem/evaluation/eval.py.
"""

import math
from dataclasses import dataclass

from pydantic import BaseModel, Field

from backend.app.services.sop_rag import retrieve_sop_passages


@dataclass(frozen=True)
class SopEvalCase:
    question: str
    language: str
    keywords: list[str]


class RetrievalEval(BaseModel):
    mrr: float = Field(description="Mean Reciprocal Rank across keywords")
    ndcg: float = Field(description="Normalized Discounted Cumulative Gain")
    keywords_found: int
    total_keywords: int
    keyword_coverage: float


def calculate_mrr(keyword: str, retrieved_chunks: list) -> float:
    keyword_lower = keyword.lower()
    for rank, chunk in enumerate(retrieved_chunks, start=1):
        if keyword_lower in chunk.page_content.lower():
            return 1.0 / rank
    return 0.0


def calculate_dcg(relevances: list[int], k: int) -> float:
    dcg = 0.0
    for index in range(min(k, len(relevances))):
        dcg += relevances[index] / math.log2(index + 2)
    return dcg


def calculate_ndcg(
    keyword: str,
    retrieved_chunks: list,
    k: int = 4,
) -> float:
    keyword_lower = keyword.lower()
    relevances = [
        1 if keyword_lower in chunk.page_content.lower() else 0
        for chunk in retrieved_chunks[:k]
    ]
    dcg = calculate_dcg(relevances, k)
    ideal = sorted(relevances, reverse=True)
    idcg = calculate_dcg(ideal, k)
    return dcg / idcg if idcg > 0 else 0.0


def evaluate_retrieval(
    case: SopEvalCase,
    k: int = 4,
    api_key: str | None = None,
) -> RetrievalEval:
    hits = retrieve_sop_passages(
        query_text=case.question,
        language=case.language,
        top_k=k,
        api_key=api_key,
    )
    chunks = [chunk for chunk, _ in hits]

    mrr_scores = [calculate_mrr(kw, chunks) for kw in case.keywords]
    avg_mrr = sum(mrr_scores) / len(mrr_scores) if mrr_scores else 0.0

    ndcg_scores = [calculate_ndcg(kw, chunks, k=k) for kw in case.keywords]
    avg_ndcg = sum(ndcg_scores) / len(ndcg_scores) if ndcg_scores else 0.0

    found = sum(1 for score in mrr_scores if score > 0)
    total = len(case.keywords)
    coverage = (found / total * 100.0) if total > 0 else 0.0

    return RetrievalEval(
        mrr=avg_mrr,
        ndcg=avg_ndcg,
        keywords_found=found,
        total_keywords=total,
        keyword_coverage=coverage,
    )
