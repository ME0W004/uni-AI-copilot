"""Local Qdrant and rank fusion use deterministic embeddings, without network."""

import pytest

from university_rag.retrieval.hybrid import HybridIndex
from university_rag.retrieval.lexical import LexicalIndex, Passage
from university_rag.storage.qdrant import DenseIndex


class FakeEmbedding:
    dimension = 2

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return [self._vector(t) for t in texts]

    def embed_query(self, text: str) -> list[float]:
        return self._vector(text)

    def _vector(self, text: str) -> list[float]:
        return [1.0, 0.0] if "سیب" in text else [0.0, 1.0]


def test_dense_filters_before_ranking_and_preserves_ids() -> None:
    docs = [Passage("a", "سیب قرمز", "a"), Passage("b", "گلابی", "b")]
    dense = DenseIndex(docs, FakeEmbedding())
    try:
        assert dense.search("سیب", 1)[0].passage.id == "a"
        assert [r.passage.id for r in dense.search("سیب", 5, "b")] == ["b"]
        assert dense.search("سیب", 0) == []
    finally:
        dense.close()


def test_hybrid_fuses_ranks_without_duplicate_results() -> None:
    docs = [Passage("a", "سیب قرمز", "a"), Passage("b", "گلابی", "a")]
    dense = DenseIndex(docs, FakeEmbedding())
    try:
        result = HybridIndex(LexicalIndex(docs), dense).search("سیب", 10)
        assert result[0].passage.id == "a"
        assert len({r.passage.id for r in result}) == len(result)
    finally:
        dense.close()


def test_duplicate_passage_ids_rejected() -> None:
    with pytest.raises(ValueError, match="duplicate"):
        DenseIndex([Passage("x", "سیب", "a"), Passage("x", "گلابی", "b")], FakeEmbedding())


def test_both_retrievers_filter_version_before_ranking() -> None:
    docs = [Passage("a", "سیب", "a", "v1"), Passage("b", "سیب", "a", "v2")]
    dense = DenseIndex(docs, FakeEmbedding())
    try:
        hybrid = HybridIndex(LexicalIndex(docs), dense)
        assert [r.passage.id for r in hybrid.search("سیب", 10, "a", "v2")] == ["b"]
    finally:
        dense.close()


def test_invalid_embeddings_fail_closed() -> None:
    class BrokenEmbedding(FakeEmbedding):
        def embed_documents(self, texts: list[str]) -> list[list[float]]:
            return [[0.0, 0.0] for _ in texts]

    with pytest.raises(ValueError, match="zero"):
        DenseIndex([Passage("a", "سیب", "a")], BrokenEmbedding())
