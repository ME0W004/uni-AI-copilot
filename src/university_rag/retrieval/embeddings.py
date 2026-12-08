"""Pluggable embedding adapters (local FastEmbed ONNX and OpenAI-compatible API)."""

from collections.abc import Iterable
from pathlib import Path
from typing import Any, cast

import httpx
from fastembed import TextEmbedding

_MODEL_DIMENSIONS: dict[str, int] = {
    model["model"]: int(model["dim"])
    for model in TextEmbedding.list_supported_models()
    if model.get("dim") is not None
}


class LocalEmbedding:
    """Run the multilingual MiniLM model locally on CPU (kept for backward compatibility)."""

    model_name = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
    dimension = 384

    def __init__(self, cache_dir: Path | None = None) -> None:
        self.model = TextEmbedding(
            model_name=self.model_name,
            cache_dir=str(cache_dir) if cache_dir is not None else None,
            threads=4,
        )

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return [vector.tolist() for vector in self.model.embed(texts, batch_size=32)]

    def embed_query(self, text: str) -> list[float]:
        vectors = cast(Iterable[Any], self.model.query_embed(text))
        return [float(value) for value in next(iter(vectors))]


class FastEmbedder:
    """Configurable local FastEmbed ONNX embedder supporting multilingual models."""

    def __init__(
        self,
        model_name: str = "minishlab/potion-multilingual-128M",
        *,
        cache_dir: Path | None = None,
        threads: int = 4,
    ) -> None:
        if model_name not in _MODEL_DIMENSIONS:
            raise ValueError(f"Unsupported FastEmbed model: {model_name}")
        self.model_name = model_name
        self.dimension = _MODEL_DIMENSIONS[model_name]
        self._is_e5 = "e5" in model_name.lower()
        if cache_dir is not None:
            cache_dir.mkdir(parents=True, exist_ok=True)
        self.model = TextEmbedding(
            model_name=model_name,
            cache_dir=str(cache_dir) if cache_dir is not None else None,
            threads=threads,
        )

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        prepared = [f"passage: {t}" for t in texts] if self._is_e5 else texts
        return [vector.tolist() for vector in self.model.embed(prepared, batch_size=32)]

    def embed_query(self, text: str) -> list[float]:
        prepared = f"query: {text}" if self._is_e5 else text
        vectors = cast(Iterable[Any], self.model.query_embed(prepared))
        return [float(value) for value in next(iter(vectors))]


class OpenAICompatibleEmbedder:
    """HTTP embedding adapter for OpenAI-compatible endpoints (lightweight container option)."""

    def __init__(
        self,
        *,
        base_url: str,
        api_key: str,
        model: str,
        dimension: int,
        timeout: float = 20.0,
    ) -> None:
        if not api_key.strip():
            raise ValueError("Embedding API key is required for openai_compatible provider")
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.model = model
        self.dimension = dimension
        self.timeout = timeout

    def _request(self, inputs: list[str]) -> list[list[float]]:
        with httpx.Client(trust_env=False, timeout=self.timeout) as client:
            response = client.post(
                f"{self.base_url}/embeddings",
                headers={"Authorization": f"Bearer {self.api_key}"},
                json={"model": self.model, "input": inputs},
            )
        if response.status_code != 200:
            raise RuntimeError(f"Embedding HTTP {response.status_code}")
        data = response.json()["data"]
        ordered = sorted(data, key=lambda item: int(item["index"]))
        return [[float(x) for x in item["embedding"]] for item in ordered]

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        vectors: list[list[float]] = []
        for idx in range(0, len(texts), 32):
            vectors.extend(self._request(texts[idx : idx + 32]))
        return vectors

    def embed_query(self, text: str) -> list[float]:
        return self._request([text])[0]
