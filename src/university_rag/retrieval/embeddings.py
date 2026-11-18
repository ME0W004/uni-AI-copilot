"""Local multilingual ONNX embedding adapter; weights download on first use."""

from collections.abc import Iterable
from typing import Any, cast

from fastembed import TextEmbedding


class LocalEmbedding:
    """Run the multilingual MiniLM model locally on CPU."""

    model_name = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
    dimension = 384

    def __init__(self) -> None:
        self.model = TextEmbedding(model_name=self.model_name, threads=4)

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return [vector.tolist() for vector in self.model.embed(texts, batch_size=32)]

    def embed_query(self, text: str) -> list[float]:
        vectors = cast(Iterable[Any], self.model.query_embed(text))
        return [float(value) for value in next(iter(vectors))]
