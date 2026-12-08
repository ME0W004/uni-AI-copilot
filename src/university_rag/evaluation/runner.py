"""Production retrieval, reranking calibration, and end-to-end RAG evaluation."""

import json
import re
from pathlib import Path
from typing import Any

from university_rag.ingestion.pipeline import normalize_digits_ascii
from university_rag.retrieval.hybrid import ProductionRetriever


def _token_set(text: str) -> set[str]:
    cleaned = normalize_digits_ascii(text).replace("\u200c", " ").lower()
    return set(re.findall(r"[^\W_]+", cleaned))


def _matches_gold(
    chunk_id: str,
    meta: dict[str, Any],
    gold_items: list[dict[str, Any]],
) -> bool:
    retrieved_norm = normalize_digits_ascii(str(meta.get("excerpt", "")))
    retrieved_tokens = _token_set(retrieved_norm)
    for gold in gold_items:
        if gold.get("chunk_id") and chunk_id == gold["chunk_id"]:
            return True
        if meta.get("document_id") != gold.get("document_id"):
            continue
        gold_page = gold.get("page")
        if gold_page is not None and meta.get("page") != gold_page:
            continue
        gold_excerpt = str(gold.get("excerpt") or "")
        if not gold_excerpt:
            return True
        gold_norm = normalize_digits_ascii(gold_excerpt)
        if gold_norm in retrieved_norm or retrieved_norm in gold_norm:
            return True
        gold_tokens = _token_set(gold_norm)
        if gold_tokens and retrieved_tokens:
            overlap = len(gold_tokens & retrieved_tokens) / min(
                len(gold_tokens), len(retrieved_tokens)
            )
            if overlap >= 0.55:
                return True
    return False


def evaluate_retriever_v2(
    retriever: ProductionRetriever,
    cases: list[dict[str, Any]],
    *,
    thresholds: tuple[float, ...] = (0.15, 0.25, 0.35, 0.45),
) -> dict[str, Any]:
    """Measure Hit@3/5/10, MRR@10, and threshold-based out-of-scope rejection."""
    ranks: list[int | None] = []
    answerable_top_scores: list[float] = []
    oos_top_scores: list[float] = []
    details: list[dict[str, Any]] = []

    for case in cases:
        result = retriever.retrieve(str(case["question"]), top_k=10)
        gold = list(case.get("gold_evidence") or [])
        top_score = float(result.top_score) if result.top_score is not None else 0.0
        rank = None
        if gold:
            for idx, match in enumerate(result.matches, 1):
                meta = result.metadata_by_id.get(match.passage.id, {})
                if _matches_gold(match.passage.id, meta, gold):
                    rank = idx
                    break
            ranks.append(rank)
            answerable_top_scores.append(top_score)
        else:
            oos_top_scores.append(top_score)
        details.append(
            {
                "id": case["id"],
                "answerable": bool(gold),
                "gold_rank": rank,
                "top_score": round(top_score, 4),
                "returned": len(result.matches),
            }
        )

    ans_count = len(ranks)
    oos_count = len(oos_top_scores)
    summary: dict[str, Any] = {
        "answerable_count": ans_count,
        "out_of_scope_count": oos_count,
        "reranked": retriever.reranker.active,
        "mrr_at_10": (
            round(sum(1.0 / r for r in ranks if r is not None) / ans_count, 4)
            if ans_count
            else None
        ),
        "hit_rate_at_3": (
            round(sum(r is not None and r <= 3 for r in ranks) / ans_count, 4)
            if ans_count
            else None
        ),
        "hit_rate_at_5": (
            round(sum(r is not None and r <= 5 for r in ranks) / ans_count, 4)
            if ans_count
            else None
        ),
        "hit_rate_at_10": (
            round(sum(r is not None and r <= 10 for r in ranks) / ans_count, 4)
            if ans_count
            else None
        ),
        "threshold_sweep": {},
        "details": details,
    }

    if retriever.reranker.active:
        sweep: dict[str, dict[str, float]] = {}
        for threshold in thresholds:
            retained = (
                sum(score >= threshold for score in answerable_top_scores) / ans_count
                if ans_count
                else 0.0
            )
            rejected = (
                sum(score < threshold for score in oos_top_scores) / oos_count if oos_count else 0.0
            )
            sweep[str(threshold)] = {
                "answerable_retained": round(retained, 4),
                "oos_rejected": round(rejected, 4),
            }
        summary["threshold_sweep"] = sweep
    return summary


def load_benchmark_cases(path: Path) -> list[dict[str, Any]]:
    """Load questions list from a benchmark JSON manifest."""
    data = json.loads(path.read_text(encoding="utf-8"))
    return list(data["questions"])
