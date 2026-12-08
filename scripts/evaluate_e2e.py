"""Evaluate production retrieval modes (BM25, Hybrid, Reranker) and optional live LLM E2E."""

import argparse
import asyncio
import json
from pathlib import Path
from typing import Any

from university_rag.core.config import get_settings
from university_rag.evaluation.runner import evaluate_retriever_v2, load_benchmark_cases
from university_rag.orchestrator.factory import build_runtime
from university_rag.orchestrator.service import OrchestratorRequest
from university_rag.retrieval.embeddings import FastEmbedder
from university_rag.retrieval.hybrid import ProductionRetriever
from university_rag.retrieval.lexical import LexicalIndex
from university_rag.retrieval.reranker import CrossEncoderReranker, NoOpReranker
from university_rag.storage.qdrant import PersistentQdrantStore


def _run_retrieval_eval(root: Path, *, with_dense: bool, with_rerank: bool) -> dict[str, Any]:
    settings = get_settings()
    index_dir = settings.resolved_index_dir
    lexical = LexicalIndex.load(index_dir / "bm25_index.json")
    chunks_meta: dict[str, dict[str, Any]] = json.loads(
        (index_dir / "chunks_meta.json").read_text(encoding="utf-8")
    )

    qdrant_store = None
    if with_dense:
        embedder = FastEmbedder(
            model_name=settings.EMBEDDING_MODEL,
            cache_dir=settings.resolved_model_cache_dir,
        )
        qdrant_store = PersistentQdrantStore(
            embedder=embedder,
            collection_name=settings.QDRANT_COLLECTION_NAME,
            path=None if settings.QDRANT_URL else settings.resolved_qdrant_path,
            url=settings.QDRANT_URL,
            api_key=settings.QDRANT_API_KEY,
            passages_by_id={p.id: p for p in lexical.passages},
        )

    reranker = (
        CrossEncoderReranker(
            model_name=settings.RERANKER_MODEL,
            cache_dir=settings.resolved_model_cache_dir,
        )
        if with_rerank
        else NoOpReranker()
    )

    try:
        retriever = ProductionRetriever(
            lexical=lexical,
            chunks_meta=chunks_meta,
            dense=qdrant_store,
            reranker=reranker,
            candidate_k=settings.RETRIEVAL_CANDIDATE_K,
        )
        cases = load_benchmark_cases(root / "knowledge_base/manifests/evaluation_benchmark_v1.json")
        modes: dict[str, Any] = {}
        modes["bm25"] = evaluate_retriever_v2(
            ProductionRetriever(lexical=lexical, chunks_meta=chunks_meta, reranker=NoOpReranker()),
            cases,
        )
        if with_rerank:
            modes["bm25_rerank"] = evaluate_retriever_v2(
                ProductionRetriever(lexical=lexical, chunks_meta=chunks_meta, reranker=reranker),
                cases,
            )
        if with_dense and qdrant_store is not None:
            modes["hybrid_no_rerank"] = evaluate_retriever_v2(
                ProductionRetriever(
                    lexical=lexical,
                    chunks_meta=chunks_meta,
                    dense=qdrant_store,
                    reranker=NoOpReranker(),
                    candidate_k=settings.RETRIEVAL_CANDIDATE_K,
                ),
                cases,
            )
            if with_rerank:
                modes["hybrid_rerank"] = evaluate_retriever_v2(retriever, cases)
        return modes
    finally:
        if qdrant_store is not None:
            qdrant_store.close()


async def _run_live_sample() -> list[dict[str, Any]]:
    settings = get_settings()
    runtime = build_runtime(settings)
    sample_queries = [
        ("حذف و اضافه نیمسال اول در چه روزهایی اعلام شده است؟", True),
        ("تسویه حساب اینترنتی دانشجویان چگونه انجام می‌شود؟", True),
        ("شرایط آزمون بسندگی زبان انگلیسی دکتری چیست؟", True),
        ("تخلفات انضباطی دانشجویان در کجا بررسی می‌شود؟", True),
        ("شرایط دریافت وام خرید خودرو برای دانشجویان چیست؟", False),
        ("قیمت امروز بیت‌کوین چقدر است؟", False),
    ]
    results: list[dict[str, Any]] = []
    try:
        for query, expected_answerable in sample_queries:
            resp = await runtime.orchestrator.answer(OrchestratorRequest(query=query, top_k=5))
            results.append(
                {
                    "query": query,
                    "expected_answerable": expected_answerable,
                    "status": resp.status,
                    "abstention": resp.abstention,
                    "model_used": resp.model_used,
                    "citation_count": len(resp.citations),
                    "degraded_reason": resp.degraded_reason,
                }
            )
    finally:
        await runtime.close()
    return results


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--retrieval-only", action="store_true", help="Skip live LLM sample")
    parser.add_argument("--skip-dense", action="store_true", help="Skip Qdrant hybrid evaluation")
    parser.add_argument("--skip-rerank", action="store_true", help="Skip cross-encoder reranker")
    parser.add_argument("--live-sample", action="store_true", help="Run live LLM sample check")
    args = parser.parse_args()

    root = Path(__file__).resolve().parent.parent
    retrieval_modes = _run_retrieval_eval(
        root,
        with_dense=not args.skip_dense,
        with_rerank=not args.skip_rerank,
    )
    compact = {
        name: {k: v for k, v in metrics.items() if k != "details"}
        for name, metrics in retrieval_modes.items()
    }
    output: dict[str, Any] = {"retrieval_modes": compact}

    if args.live_sample and not args.retrieval_only:
        output["live_sample"] = asyncio.run(_run_live_sample())

    out_path = root / "knowledge_base/manifests/production_eval_v2.json"
    out_path.write_text(json.dumps(output, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(output, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
