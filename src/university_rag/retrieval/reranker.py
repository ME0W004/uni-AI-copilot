"""Cross-encoder reranking with sigmoid calibration for Persian retrieval & abstention."""

import math
from pathlib import Path
from typing import Protocol

from fastembed.rerank.cross_encoder import TextCrossEncoder

from university_rag.retrieval.lexical import Match


def _sigmoid(logit: float) -> float:
    clamped = max(-50.0, min(50.0, logit))
    return 1.0 / (1.0 + math.exp(-clamped))


class Reranker(Protocol):
    """Interface for scoring candidate passages against a query."""

    @property
    def active(self) -> bool: ...

    def rerank(self, query: str, candidates: list[Match], top_k: int) -> list[Match]: ...


class NoOpReranker:
    """Pass-through reranker used when reranking is disabled."""

    active = False

    def rerank(self, query: str, candidates: list[Match], top_k: int) -> list[Match]:
        if top_k < 1:
            return []
        return list(candidates[:top_k])


class CrossEncoderReranker:
    """Multilingual cross-encoder reranker backed by FastEmbed ONNX."""

    active = True

    def __init__(
        self,
        model_name: str = "BAAI/bge-reranker-v2-m3-int8",
        *,
        cache_dir: Path | None = None,
        threads: int = 4,
    ) -> None:
        self.model_name = model_name
        if cache_dir is not None:
            cache_dir.mkdir(parents=True, exist_ok=True)
        self._model = TextCrossEncoder(
            model_name=model_name,
            cache_dir=str(cache_dir) if cache_dir is not None else None,
            threads=threads,
        )

    def rerank(self, query: str, candidates: list[Match], top_k: int) -> list[Match]:
        """Score candidates with the cross-encoder and calibrate logits via sigmoid."""
        if not query.strip() or not candidates or top_k < 1:
            return []
        # Bound document snippet length and batch size to avoid padding overhead on CPU.
        documents = [match.passage.text[:700] for match in candidates]
        raw_scores = list(self._model.rerank(query, documents, batch_size=4))
        if len(raw_scores) != len(candidates):
            raise ValueError("Reranker score count mismatch")
        rescored = [
            Match(match.passage, _sigmoid(float(score)))
            for match, score in zip(candidates, raw_scores, strict=True)
        ]
        return sorted(rescored, key=lambda item: (-item.score, item.passage.id))[:top_k]
