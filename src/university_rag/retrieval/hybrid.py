"""Local dense retrieval and deterministic reciprocal-rank fusion."""

from typing import Protocol

from university_rag.retrieval.lexical import Match, Passage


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
    """Fuse ranks with equal weights; never mix incompatible raw scores."""

    def __init__(
        self, lexical: Searcher, dense: Searcher, candidate_k: int = 20, rrf_k: int = 60
    ) -> None:
        if candidate_k < 1 or rrf_k < 1:
            raise ValueError("invalid fusion configuration")
        self.lexical, self.dense = lexical, dense
        self.candidate_k, self.rrf_k = candidate_k, rrf_k

    def search(
        self, query: str, top_k: int, category: str | None = None, version: str | None = None
    ) -> list[Match]:
        if not query.strip() or top_k < 1:
            return []
        scores: dict[str, float] = {}
        passages: dict[str, Passage] = {}
        for index in (self.lexical, self.dense):
            seen: set[str] = set()
            for rank, match in enumerate(
                index.search(query, max(self.candidate_k, top_k), category, version), 1
            ):
                passage = match.passage
                if passage.id in seen:
                    raise ValueError("duplicate passage in ranked list")
                if passage.id in passages and passages[passage.id] != passage:
                    raise ValueError("conflicting passage identity")
                seen.add(passage.id)
                passages[passage.id] = passage
                scores[passage.id] = scores.get(passage.id, 0.0) + 1 / (self.rrf_k + rank)
        return sorted(
            [Match(passages[key], score) for key, score in scores.items()],
            key=lambda item: (-item.score, item.passage.id),
        )[:top_k]
