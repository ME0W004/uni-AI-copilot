"""Embedded Qdrant vector-search adapter."""

import math
import uuid

from qdrant_client import QdrantClient, models

from university_rag.retrieval.hybrid import Embedder
from university_rag.retrieval.lexical import Match, Passage


def _validate(vector: list[float], dimension: int) -> None:
    if len(vector) != dimension or not all(math.isfinite(value) for value in vector):
        raise ValueError("invalid embedding vector")
    if not any(vector):
        raise ValueError("zero embedding vector")


class DenseIndex:
    """Embedded in-memory Qdrant instance, isolated to this index lifecycle."""

    def __init__(self, passages: list[Passage], embedder: Embedder) -> None:
        if len({p.id for p in passages}) != len(passages):
            raise ValueError("duplicate passage IDs")
        self.embedder = embedder
        self.passages = {p.id: p for p in passages}
        vectors = embedder.embed_documents([p.text for p in passages]) if passages else []
        if len(vectors) != len(passages):
            raise ValueError("embedding count mismatch")
        for vector in vectors:
            _validate(vector, embedder.dimension)
        self.client = QdrantClient(":memory:")
        self.collection = "provisional_passages"
        try:
            self.client.create_collection(
                collection_name=self.collection,
                vectors_config=models.VectorParams(
                    size=embedder.dimension, distance=models.Distance.COSINE
                ),
            )
            points = [
                models.PointStruct(
                    id=str(uuid.uuid5(uuid.NAMESPACE_URL, p.id)),
                    vector=vector,
                    payload={"passage_id": p.id, "category": p.category, "version": p.version},
                )
                for p, vector in zip(passages, vectors, strict=True)
            ]
            if points:
                self.client.upsert(collection_name=self.collection, points=points, wait=True)
        except Exception:
            self.client.close()
            raise

    def search(
        self, query: str, top_k: int, category: str | None = None, version: str | None = None
    ) -> list[Match]:
        """Search the filtered collection. Scores are similarities, not probabilities."""
        if not query.strip() or top_k < 1 or not self.passages:
            return []
        vector = self.embedder.embed_query(query)
        _validate(vector, self.embedder.dimension)
        filters: list[models.Condition] = []
        if category is not None:
            filters.append(
                models.FieldCondition(key="category", match=models.MatchValue(value=category))
            )
        if version is not None:
            filters.append(
                models.FieldCondition(key="version", match=models.MatchValue(value=version))
            )
        query_filter = models.Filter(must=filters) if filters else None
        result = self.client.query_points(
            collection_name=self.collection,
            query=vector,
            query_filter=query_filter,
            limit=top_k,
            with_payload=True,
        )
        matches = []
        for point in result.points:
            passage_id = (point.payload or {}).get("passage_id")
            if not isinstance(passage_id, str) or passage_id not in self.passages:
                raise ValueError("Qdrant returned an unknown passage")
            matches.append(Match(self.passages[passage_id], point.score))
        return matches

    def close(self) -> None:
        self.client.close()
