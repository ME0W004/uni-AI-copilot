"""Deterministic retrieval metrics for evidence-labelled questions."""

from typing import Any, Protocol

from university_rag.retrieval.lexical import Match


class RankedSearch(Protocol):
    """Any retrieval strategy with the shared ranking contract."""

    def search(self, query: str, top_k: int, category: str | None = None) -> list[Match]: ...


def evaluate(index: RankedSearch, cases: list[dict[str, Any]]) -> dict[str, Any]:
    """Measure first gold chunk rank; do not confuse nonempty results with answers."""
    ranks: list[int | None] = []
    out_with_results = 0
    negatives = 0
    details = []
    for case in cases:
        matches = index.search(case["question"], 10)
        found = [match.passage.id for match in matches]
        gold = {item["chunk_id"] for item in case["gold_evidence"]}
        rank = next((i for i, chunk_id in enumerate(found, 1) if chunk_id in gold), None)
        if gold:
            ranks.append(rank)
        else:
            negatives += 1
            out_with_results += bool(found)
        details.append({"id": case["id"], "gold_rank": rank, "retrieved_chunk_ids": found})
    count = len(ranks)
    result: dict[str, Any] = {
        "answerable_count": count,
        "out_of_scope_count": negatives,
        "out_of_scope_with_results": out_with_results,
        "mrr": sum(1 / rank for rank in ranks if rank is not None) / count if count else None,
        "details": details,
    }
    for k in (3, 5, 10):
        result[f"hit_rate_at_{k}"] = (
            sum(rank is not None and rank <= k for rank in ranks) / count if count else None
        )
    return result
