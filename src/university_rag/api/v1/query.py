"""Production RAG query endpoints (JSON and Server-Sent Events streaming)."""

import json
from collections.abc import AsyncIterator
from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse

from university_rag.api.deps import get_orchestrator
from university_rag.orchestrator.service import (
    OrchestratorRequest,
    OrchestratorResponse,
    RAGOrchestrator,
)

router = APIRouter()


@router.post("/query", response_model=OrchestratorResponse, tags=["Search"])
async def query(
    request: OrchestratorRequest,
    orchestrator: Annotated[RAGOrchestrator, Depends(get_orchestrator)],
) -> OrchestratorResponse:
    """Run the full 5-stage RAG pipeline and return grounded answer with citations."""
    if not request.query.strip():
        raise HTTPException(status_code=422, detail="Query is empty")
    return await orchestrator.answer(request)


@router.post("/query/stream", tags=["Search"])
async def query_stream(
    request: OrchestratorRequest,
    orchestrator: Annotated[RAGOrchestrator, Depends(get_orchestrator)],
) -> StreamingResponse:
    """Stream pipeline stages, verified citations, answer deltas, and final JSON via SSE."""
    if not request.query.strip():
        raise HTTPException(status_code=422, detail="Query is empty")

    async def event_generator() -> AsyncIterator[str]:
        async for event in orchestrator.stream_answer(request):
            name = str(event["event"])
            payload: dict[str, Any] = event["data"]
            yield f"event: {name}\ndata: {json.dumps(payload, ensure_ascii=False)}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
