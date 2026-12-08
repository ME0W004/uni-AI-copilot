"""Local dense retrieval, weighted reciprocal-rank fusion, and production retriever."""

from dataclasses import dataclass, field
from typing import Any, Protocol

from university_rag.retrieval.lexical import Match, Passage
from university_rag.retrieval.reranker import NoOpReranker, Reranker


class Embedder(Protocol):
    """External embedding implementation boundary."""

    dimension: int

    def embed_documents(self, texts: list[str]) -> list[list[float]]: ...
    def embed_query(self, text: str) -> list[float]: ...


class Searcher(Protocol):
    """Ranked retrieval interface used by fusion and evaluation."""

    def search(
        self, query: str, top_k: int, category: str | None = None, version: str | None = None
    ) -> list[Match]: ...


class HybridIndex:
    """Fuse ranks with configurable RRF weights; never mix incompatible raw scores."""

    def __init__(
        self,
        lexical: Searcher,
        dense: Searcher,
        candidate_k: int = 20,
        rrf_k: int = 60,
        lexical_weight: float = 1.0,
        dense_weight: float = 1.0,
    ) -> None:
        if candidate_k < 1 or rrf_k < 1:
            raise ValueError("invalid fusion configuration")
        self.lexical, self.dense = lexical, dense
        self.candidate_k, self.rrf_k = candidate_k, rrf_k
        self.lexical_weight = lexical_weight
        self.dense_weight = dense_weight

    def search(
        self, query: str, top_k: int, category: str | None = None, version: str | None = None
    ) -> list[Match]:
        if not query.strip() or top_k < 1:
            return []
        scores: dict[str, float] = {}
        passages: dict[str, Passage] = {}
        limit = max(self.candidate_k, top_k)
        for index, weight in ((self.lexical, self.lexical_weight), (self.dense, self.dense_weight)):
            if weight <= 0:
                continue
            seen: set[str] = set()
            for rank, match in enumerate(index.search(query, limit, category, version), 1):
                passage = match.passage
                if passage.id in seen:
                    raise ValueError("duplicate passage in ranked list")
                if passage.id in passages and passages[passage.id] != passage:
                    if passages[passage.id].text and not passage.text:
                        passage = passages[passage.id]
                    elif passage.text and not passages[passage.id].text:
                        passages[passage.id] = passage
                    else:
                        raise ValueError("conflicting passage identity")
                seen.add(passage.id)
                passages[passage.id] = passage
                scores[passage.id] = scores.get(passage.id, 0.0) + weight / (self.rrf_k + rank)
        return sorted(
            [Match(passages[key], score) for key, score in scores.items()],
            key=lambda item: (-item.score, item.passage.id),
        )[:top_k]


@dataclass(frozen=True)
class RetrievalResult:
    """Structured output of the production retrieval + optional reranking pipeline."""

    matches: list[Match]
    metadata_by_id: dict[str, dict[str, Any]]
    candidate_count: int
    top_score: float | None
    reranked: bool
    details: dict[str, Any] = field(default_factory=dict)


class ProductionRetriever:
    """Startup-backed retriever combining pre-computed BM25, optional Qdrant, and Reranker."""

    def __init__(
        self,
        *,
        lexical: Searcher,
        chunks_meta: dict[str, dict[str, Any]],
        dense: Searcher | None = None,
        reranker: Reranker | None = None,
        candidate_k: int = 20,
        lexical_weight: float = 1.0,
        dense_weight: float = 1.0,
    ) -> None:
        self.lexical = lexical
        self.dense = dense
        self.chunks_meta = chunks_meta
        self.reranker: Reranker = reranker if reranker is not None else NoOpReranker()
        self.candidate_k = candidate_k
        self._searcher: Searcher = (
            HybridIndex(
                lexical,
                dense,
                candidate_k=candidate_k,
                lexical_weight=lexical_weight,
                dense_weight=dense_weight,
            )
            if dense is not None
            else lexical
        )

    def retrieve(
        self,
        query: str,
        *,
        top_k: int = 5,
        category: str | None = None,
        version: str | None = None,
    ) -> RetrievalResult:
        """Retrieve candidates, optionally rerank with cross-encoder, and attach metadata."""
        if not query.strip() or top_k < 1:
            return RetrievalResult([], {}, 0, None, self.reranker.active)

        fetch_k = max(self.candidate_k, top_k) if self.reranker.active else top_k
        candidates = self._searcher.search(query, fetch_k, category, version)
        if not candidates:
            return RetrievalResult([], {}, 0, None, self.reranker.active)

        ranked = (
            self.reranker.rerank(query, candidates, top_k)
            if self.reranker.active
            else candidates[:top_k]
        )
        top_score = ranked[0].score if ranked else None
        meta_slice = {
            match.passage.id: self.chunks_meta[match.passage.id]
            for match in ranked
            if match.passage.id in self.chunks_meta
        }
        return RetrievalResult(
            matches=ranked,
            metadata_by_id=meta_slice,
            candidate_count=len(candidates),
            top_score=top_score,
            reranked=self.reranker.active,
            details={
                "mode": "hybrid" if self.dense is not None else "bm25",
                "candidates": len(candidates),
                "returned": len(ranked),
                "reranked": self.reranker.active,
                "top_score": round(top_score, 4) if top_score is not None else None,
            },
        )
