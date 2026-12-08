"""System liveness and operational readiness endpoints."""

from datetime import UTC, datetime
from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, status

from university_rag.api.deps import get_runtime
from university_rag.core.config import Settings, get_settings
from university_rag.domain.schemas import HealthResponse
from university_rag.orchestrator.factory import RuntimeContainer

router = APIRouter(tags=["Health"])


@router.get(
    "/health",
    response_model=HealthResponse,
    status_code=status.HTTP_200_OK,
    summary="Check system liveness",
    description="Returns service availability, version, and running environment.",
)
async def check_health(
    settings: Annotated[Settings, Depends(get_settings)],
) -> HealthResponse:
    """Return liveness status of the application."""
    return HealthResponse(
        status="healthy",
        app_name=settings.APP_NAME,
        version=settings.APP_VERSION,
        environment=settings.ENVIRONMENT,
        timestamp=datetime.now(UTC),
    )


@router.get(
    "/ready",
    status_code=status.HTTP_200_OK,
    summary="Check operational readiness",
    description="Verifies pre-built BM25 index, SQLite repository, and Qdrant readiness.",
)
async def check_readiness(
    runtime: Annotated[RuntimeContainer, Depends(get_runtime)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> dict[str, Any]:
    """Return detailed component readiness; returns 503 if index is not built."""
    sqlite_ok = runtime.repository.is_healthy()
    stats = runtime.repository.get_stats() if sqlite_ok else {}
    qdrant_ok = (
        runtime.qdrant_store.is_healthy()
        if runtime.qdrant_store is not None
        else settings.RETRIEVAL_MODE == "bm25"
    )
    bm25_chunks = len(runtime.orchestrator.retriever.lexical.passages)  # type: ignore[attr-defined]
    ready = sqlite_ok and runtime.index_loaded and bm25_chunks > 0
    payload = {
        "status": "ready" if ready else "not_ready",
        "sqlite_ok": sqlite_ok,
        "index_loaded": runtime.index_loaded,
        "bm25_chunks": bm25_chunks,
        "qdrant_active": runtime.qdrant_store is not None,
        "qdrant_ok": qdrant_ok,
        "reranking_enabled": runtime.orchestrator.retriever.reranker.active,
        "llm_configured": runtime.orchestrator.llm is not None,
        "stats": stats,
    }
    if not ready:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=payload)
    return payload
