"""Metrics distinguish relevance from negative-query abstention."""

from typing import Any

from university_rag.evaluation.retrieval import evaluate
from university_rag.retrieval.lexical import LexicalIndex, Passage


def test_hit_rate_mrr_and_negative_results() -> None:
    index = LexicalIndex(
        [
            Passage(id="a", text="سیب سرخ", category="x"),
            Passage(id="b", text="گلابی سبز", category="x"),
        ]
    )
    cases: list[dict[str, Any]] = [
        {"id": "1", "question": "سیب", "gold_evidence": [{"chunk_id": "a"}]},
        {"id": "2", "question": "ناشناخته", "gold_evidence": []},
        {"id": "3", "question": "سیب", "gold_evidence": []},
    ]
    result = evaluate(index, cases)
    assert result["answerable_count"] == 1
    assert result["hit_rate_at_5"] == 1.0
    assert result["mrr"] == 1.0
    assert result["out_of_scope_with_results"] == 1
    assert result["out_of_scope_count"] == 2
