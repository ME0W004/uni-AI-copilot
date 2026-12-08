"""Qdrant vector-search adapters (in-memory for tests and persistent disk/remote for production)."""

import math
import uuid
from collections.abc import Sequence
from pathlib import Path
from typing import Any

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


class PersistentQdrantStore:
    """Persistent Qdrant vector store supporting local disk path or remote Qdrant URL."""

    def __init__(
        self,
        *,
        embedder: Embedder,
        collection_name: str = "university_documents",
        path: Path | None = None,
        url: str | None = None,
        api_key: str | None = None,
        passages_by_id: dict[str, Passage] | None = None,
    ) -> None:
        self.embedder = embedder
        self.collection_name = collection_name
        self.passages_by_id: dict[str, Passage] = dict(passages_by_id or {})
        if url:
            self.client = QdrantClient(url=url, api_key=api_key, timeout=15)
        elif path is not None:
            path.mkdir(parents=True, exist_ok=True)
            self.client = QdrantClient(path=str(path))
        else:
            self.client = QdrantClient(":memory:")

    def ensure_collection(self, *, recreate: bool = False) -> None:
        """Create or recreate the collection matching embedder dimension."""
        exists = self.client.collection_exists(self.collection_name)
        if exists and recreate:
            self.client.delete_collection(self.collection_name)
            exists = False
        if not exists:
            self.client.create_collection(
                collection_name=self.collection_name,
                vectors_config=models.VectorParams(
                    size=self.embedder.dimension, distance=models.Distance.COSINE
                ),
            )

    def upsert_passages(
        self,
        passages: Sequence[Passage],
        metadata_by_id: dict[str, dict[str, Any]] | None = None,
        *,
        batch_size: int = 64,
        recreate: bool = False,
    ) -> int:
        """Embed and upsert passages in deterministic batches."""
        if len({p.id for p in passages}) != len(passages):
            raise ValueError("duplicate passage IDs")
        self.ensure_collection(recreate=recreate)
        if recreate:
            self.passages_by_id.clear()
        total = 0
        meta = metadata_by_id or {}
        for idx in range(0, len(passages), batch_size):
            batch = list(passages[idx : idx + batch_size])
            vectors = self.embedder.embed_documents([p.text for p in batch])
            if len(vectors) != len(batch):
                raise ValueError("embedding count mismatch")
            points: list[models.PointStruct] = []
            for p, vector in zip(batch, vectors, strict=True):
                _validate(vector, self.embedder.dimension)
                self.passages_by_id[p.id] = p
                info = meta.get(p.id, {})
                points.append(
                    models.PointStruct(
                        id=str(uuid.uuid5(uuid.NAMESPACE_URL, p.id)),
                        vector=vector,
                        payload={
                            "passage_id": p.id,
                            "document_id": info.get("document_id"),
                            "category": p.category,
                            "version": p.version,
                            "access_level": info.get("access_level", "public"),
                            "quality_tier": info.get("quality_tier", "native"),
                            "page_number": info.get("page"),
                            "section_heading": info.get("section_heading"),
                        },
                    )
                )
            if points:
                self.client.upsert(collection_name=self.collection_name, points=points, wait=True)
                total += len(points)
        return total

    def search(
        self, query: str, top_k: int, category: str | None = None, version: str | None = None
    ) -> list[Match]:
        """Search persistent Qdrant with pre-retrieval metadata filters."""
        if not query.strip() or top_k < 1:
            return []
        if not self.client.collection_exists(self.collection_name):
            return []
        vector = self.embedder.embed_query(query)
        _validate(vector, self.embedder.dimension)
        filters: list[models.Condition] = [
            models.FieldCondition(key="access_level", match=models.MatchValue(value="public"))
        ]
        if category is not None:
            filters.append(
                models.FieldCondition(key="category", match=models.MatchValue(value=category))
            )
        if version is not None:
            filters.append(
                models.FieldCondition(key="version", match=models.MatchValue(value=version))
            )
        result = self.client.query_points(
            collection_name=self.collection_name,
            query=vector,
            query_filter=models.Filter(must=filters),
            limit=top_k,
            with_payload=True,
        )
        matches: list[Match] = []
        for point in result.points:
            payload = point.payload or {}
            passage_id = payload.get("passage_id")
            if not isinstance(passage_id, str):
                continue
            passage = self.passages_by_id.get(passage_id)
            if passage is None:
                passage = Passage(
                    id=passage_id,
                    text="",
                    category=str(payload.get("category") or ""),
                    version=payload.get("version")
                    if isinstance(payload.get("version"), str)
                    else None,
                )
            matches.append(Match(passage, float(point.score)))
        return matches

    def count(self) -> int:
        """Return stored point count in the collection."""
        if not self.client.collection_exists(self.collection_name):
            return 0
        info = self.client.get_collection(self.collection_name)
        return int(info.points_count or 0)

    def is_healthy(self) -> bool:
        """Return True if collection exists and responds cleanly."""
        try:
            return bool(self.client.collection_exists(self.collection_name))
        except Exception:
            return False

    def close(self) -> None:
        self.client.close()
