"""Unit tests for v2 retrieval & threshold-calibration evaluation runner."""

from typing import Any

from university_rag.evaluation.runner import evaluate_retriever_v2
from university_rag.retrieval.hybrid import ProductionRetriever
from university_rag.retrieval.lexical import LexicalIndex, Match, Passage


def test_evaluate_retriever_v2_matches_by_document_page_and_sweeps_thresholds() -> None:
    passages = [
        Passage("c1", "مهلت حذف و اضافه اینترنتی نیمسال اول ۴ و ۵ مهر", "education"),
        Passage("c2", "آیین نامه انضباطی دانشجویان و تخلفات", "regulations"),
    ]
    meta = {
        "c1": {
            "document_id": "DOC-EDU-001",
            "page": 1,
            "excerpt": "مهلت حذف و اضافه اینترنتی نیمسال اول ۴ و ۵ مهر ۱۴۰۵",
        },
        "c2": {
            "document_id": "DOC-REG-001",
            "page": 2,
            "excerpt": "آیین نامه انضباطی دانشجویان و رسیدگی به تخلفات",
        },
    }

    class FakeReranker:
        active = True

        def rerank(self, query: str, candidates: list[Match], top_k: int) -> list[Match]:
            return [
                Match(m.passage, 0.85 if "حذف و اضافه" in query else 0.12)
                for m in candidates[:top_k]
            ]

    retriever = ProductionRetriever(
        lexical=LexicalIndex(passages),
        chunks_meta=meta,
        reranker=FakeReranker(),
    )
    cases: list[dict[str, Any]] = [
        {
            "id": "Q1",
            "question": "حذف و اضافه نیمسال اول",
            "gold_evidence": [
                {
                    "document_id": "DOC-EDU-001",
                    "page": 1,
                    "chunk_id": "old-v1-id",
                    "excerpt": "حذف و اضافه اینترنتی نیمسال اول",
                }
            ],
        },
        {
            "id": "NEG-1",
            "question": "تخلفات خودرو چیست؟",
            "gold_evidence": [],
        },
    ]

    result = evaluate_retriever_v2(retriever, cases, thresholds=(0.2, 0.5))
    assert result["hit_rate_at_5"] == 1.0
    assert result["mrr_at_10"] == 1.0
    assert result["threshold_sweep"]["0.5"]["answerable_retained"] == 1.0
    assert result["threshold_sweep"]["0.5"]["oos_rejected"] == 1.0
