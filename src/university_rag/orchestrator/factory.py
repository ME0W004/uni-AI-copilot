"""Startup lifecycle builder and resource manager for the production RAG runtime."""

import asyncio
import json
import logging
from dataclasses import dataclass
from typing import Any

import httpx

from university_rag.core.config import Settings
from university_rag.generation.contract import (
    AsyncAnswerProvider,
    ChatTurn,
    Evidence,
    GenerationResult,
)
from university_rag.generation.gemini import GeminiProvider
from university_rag.generation.openrouter import ResilientOpenRouterProvider
from university_rag.orchestrator.service import RAGOrchestrator
from university_rag.retrieval.embeddings import FastEmbedder, OpenAICompatibleEmbedder
from university_rag.retrieval.hybrid import Embedder, ProductionRetriever
from university_rag.retrieval.lexical import LexicalIndex
from university_rag.retrieval.reranker import CrossEncoderReranker, NoOpReranker, Reranker
from university_rag.storage.qdrant import PersistentQdrantStore
from university_rag.storage.sqlite import AppRepository

logger = logging.getLogger(__name__)


class AsyncGeminiAdapter:
    """Async wrapper around the sync GeminiProvider."""

    def __init__(self, api_key: str, model: str) -> None:
        self._api_key = api_key
        self._model = model

    def _call_sync(self, question: str, evidence: list[Evidence]) -> GenerationResult:
        with httpx.Client(trust_env=False) as sync_client:
            answer = GeminiProvider(self._api_key, self._model, sync_client).generate(
                question, evidence
            )
        return GenerationResult(answer=answer, model_used=self._model, attempts=1)

    async def generate(self, question: str, evidence: list[Evidence]) -> GenerationResult:
        return await asyncio.to_thread(self._call_sync, question, evidence)

    async def rewrite_query(self, question: str, history: list[ChatTurn]) -> str:
        return question


@dataclass
class RuntimeContainer:
    """Holds initialized runtime components and cleanly closes resources on shutdown."""

    repository: AppRepository
    orchestrator: RAGOrchestrator
    qdrant_store: PersistentQdrantStore | None
    http_client: httpx.AsyncClient | None
    index_loaded: bool

    async def close(self) -> None:
        if self.qdrant_store is not None:
            self.qdrant_store.close()
        if self.http_client is not None:
            await self.http_client.aclose()


def _build_embedder(settings: Settings) -> Embedder | None:
    if settings.RETRIEVAL_MODE != "hybrid" or settings.EMBEDDING_PROVIDER in {"disabled", "gemini"}:
        return None
    if settings.EMBEDDING_PROVIDER == "fastembed":
        return FastEmbedder(
            model_name=settings.EMBEDDING_MODEL,
            cache_dir=settings.resolved_model_cache_dir,
        )
    if settings.EMBEDDING_PROVIDER == "openai_compatible":
        if not settings.EMBEDDING_API_KEY:
            logger.warning("EMBEDDING_API_KEY missing; falling back to BM25 retrieval")
            return None
        return OpenAICompatibleEmbedder(
            base_url=settings.EMBEDDING_BASE_URL,
            api_key=settings.EMBEDDING_API_KEY,
            model=settings.EMBEDDING_MODEL,
            dimension=settings.EMBEDDING_DIMENSION,
        )
    return None


def _build_llm(
    settings: Settings,
) -> tuple[AsyncAnswerProvider | None, httpx.AsyncClient | None]:
    if not settings.LLM_ENABLED or not (settings.LLM_API_KEY or "").strip():
        return None, None
    if settings.LLM_PROVIDER in {"openrouter", "openai_compatible"}:
        http_client = httpx.AsyncClient(trust_env=False)
        provider = ResilientOpenRouterProvider(
            api_key=settings.LLM_API_KEY or "",
            models=settings.llm_model_list,
            client=http_client,
            base_url=settings.LLM_BASE_URL,
            max_price=settings.LLM_MAX_PRICE,
            timeout_seconds=settings.LLM_TIMEOUT_SECONDS,
            max_retries_per_model=settings.LLM_MAX_RETRIES,
            temperature=settings.LLM_TEMPERATURE,
            max_tokens=settings.LLM_MAX_OUTPUT_TOKENS,
        )
        return provider, http_client
    if settings.LLM_PROVIDER == "gemini" and settings.LLM_FREE_TIER_VERIFIED:
        return AsyncGeminiAdapter(settings.LLM_API_KEY or "", settings.LLM_MODEL), None
    return None, None


def build_runtime(settings: Settings) -> RuntimeContainer:
    """Load persistent SQLite, BM25, Qdrant, Reranker, and LLM provider from Settings."""
    repository = AppRepository(settings.resolved_sqlite_path)
    index_dir = settings.resolved_index_dir
    bm25_path = index_dir / "bm25_index.json"
    meta_path = index_dir / "chunks_meta.json"

    qdrant_store: PersistentQdrantStore | None = None
    index_loaded = False

    if bm25_path.exists() and meta_path.exists():
        lexical = LexicalIndex.load(bm25_path)
        chunks_meta: dict[str, dict[str, Any]] = json.loads(meta_path.read_text(encoding="utf-8"))
        index_loaded = len(lexical.passages) > 0
        embedder = _build_embedder(settings)
        if embedder is not None:
            qdrant_path = settings.resolved_qdrant_path
            if settings.QDRANT_URL or qdrant_path.exists():
                candidate_store = PersistentQdrantStore(
                    embedder=embedder,
                    collection_name=settings.QDRANT_COLLECTION_NAME,
                    path=None if settings.QDRANT_URL else qdrant_path,
                    url=settings.QDRANT_URL,
                    api_key=settings.QDRANT_API_KEY,
                    passages_by_id={p.id: p for p in lexical.passages},
                )
                if candidate_store.count() > 0:
                    qdrant_store = candidate_store
                else:
                    candidate_store.close()
    else:
        lexical = LexicalIndex([])
        chunks_meta = {}
        logger.warning("Pre-built index not found at %s; run scripts/build_index.py", index_dir)

    reranker: Reranker = NoOpReranker()
    if settings.RERANKING_ENABLED and index_loaded:
        reranker = CrossEncoderReranker(
            model_name=settings.RERANKER_MODEL,
            cache_dir=settings.resolved_model_cache_dir,
        )

    retriever = ProductionRetriever(
        lexical=lexical,
        chunks_meta=chunks_meta,
        dense=qdrant_store,
        reranker=reranker,
        candidate_k=settings.RETRIEVAL_CANDIDATE_K,
        lexical_weight=1.35,
        dense_weight=0.75,
    )
    llm, http_client = _build_llm(settings)
    orchestrator = RAGOrchestrator(
        retriever=retriever,
        llm=llm,
        repository=repository,
        settings=settings,
    )
    return RuntimeContainer(
        repository=repository,
        orchestrator=orchestrator,
        qdrant_store=qdrant_store,
        http_client=http_client,
        index_loaded=index_loaded,
    )
