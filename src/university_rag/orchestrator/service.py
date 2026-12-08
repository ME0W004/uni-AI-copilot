"""Async 5-stage RAG orchestrator: rewrite, retrieve, rerank/abstain, generate, verify."""

import asyncio
import logging
import time
from collections.abc import AsyncIterator
from typing import Any, Literal
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field

from university_rag.core.config import Settings
from university_rag.domain.schemas import PipelineStepTrace
from university_rag.generation.contract import (
    AsyncAnswerProvider,
    ChatTurn,
    Evidence,
    InvalidModelOutputError,
    ProviderError,
)
from university_rag.ingestion.pipeline import normalize
from university_rag.retrieval.hybrid import ProductionRetriever, RetrievalResult
from university_rag.storage.sqlite import AppRepository

logger = logging.getLogger(__name__)

ResponseStatus = Literal[
    "answered",
    "insufficient_evidence",
    "ambiguous",
    "conflict",
    "evidence_only",
    "degraded_evidence_only",
]


class OrchestratorRequest(BaseModel):
    """Normalized request contract consumed by the RAG orchestrator."""

    model_config = ConfigDict(extra="forbid")

    query: str = Field(min_length=2, max_length=1000)
    history: list[ChatTurn] = Field(default_factory=list, max_length=10)
    category_filter: str | None = None
    top_k: int = Field(default=5, ge=1, le=10)
    mode: Literal["generate", "evidence"] = "generate"


class OrchestratorResponse(BaseModel):
    """Canonical API response returned for both sync JSON and SSE final `done` events."""

    model_config = ConfigDict(extra="forbid")

    request_id: str
    query: str
    normalized_query: str
    effective_query: str
    status: ResponseStatus
    answer: str
    citations: list[dict[str, Any]]
    abstention: bool
    confidence: float | None = None
    model_used: str | None = None
    degraded_reason: str | None = None
    pipeline_trace: list[PipelineStepTrace] = Field(default_factory=list)


def _map_provider_failure(exc: Exception) -> str:
    if isinstance(exc, InvalidModelOutputError):
        return "model_invalid_response"
    message = str(exc)
    if message == "Provider HTTP 429":
        return "model_quota"
    if message in {"Provider HTTP 401", "Provider HTTP 403"}:
        return "model_auth"
    if message == "Provider timeout":
        return "model_timeout"
    return "model_unavailable"


def _build_citations(result: RetrievalResult) -> list[dict[str, Any]]:
    citations: list[dict[str, Any]] = []
    for match in result.matches:
        info = result.metadata_by_id.get(match.passage.id)
        if not info:
            continue
        citations.append(
            {
                "chunk_id": match.passage.id,
                "document_id": info["document_id"],
                "document_title": info["title"],
                "source_url": info["source_url"],
                "page_number": info["page"],
                "document_version": info["document_version"],
                "relevant_excerpt": info["excerpt"],
                "extraction_method": info["method"],
                "section_heading": info.get("section_heading"),
                "quality_tier": info.get("quality_tier", "native"),
                "relevance_score": round(float(match.score), 4),
            }
        )
    return citations


def _chunk_text_for_stream(text: str, chunk_size: int = 24) -> list[str]:
    if not text:
        return []
    return [text[i : i + chunk_size] for i in range(0, len(text), chunk_size)]


class RAGOrchestrator:
    """Coordinates query normalization, hybrid+rerank retrieval, grounded LLM, and logging."""

    def __init__(
        self,
        *,
        retriever: ProductionRetriever,
        llm: AsyncAnswerProvider | None,
        repository: AppRepository,
        settings: Settings,
    ) -> None:
        self.retriever = retriever
        self.llm = llm
        self.repository = repository
        self.settings = settings

    async def _prepare_and_retrieve(
        self, request: OrchestratorRequest
    ) -> tuple[str, str, RetrievalResult, list[PipelineStepTrace]]:
        traces: list[PipelineStepTrace] = []
        raw_query = request.query.strip()
        norm_query = normalize(raw_query)
        effective_query = raw_query

        if request.history and self.llm is not None and request.mode == "generate":
            t0 = time.perf_counter()
            effective_query = await self.llm.rewrite_query(raw_query, request.history)
            traces.append(
                PipelineStepTrace(
                    step_name="query_rewrite",
                    duration_ms=round((time.perf_counter() - t0) * 1000, 2),
                    details={"rewritten": effective_query != raw_query},
                )
            )

        t1 = time.perf_counter()
        retrieval = await asyncio.to_thread(
            self.retriever.retrieve,
            effective_query,
            top_k=request.top_k,
            category=request.category_filter,
        )
        traces.append(
            PipelineStepTrace(
                step_name="retrieval",
                duration_ms=round((time.perf_counter() - t1) * 1000, 2),
                details=retrieval.details,
            )
        )
        return norm_query, effective_query, retrieval, traces

    def _finalize_and_log(
        self,
        *,
        request_id: str,
        start_time: float,
        retrieval: RetrievalResult,
        response: OrchestratorResponse,
        category_filter: str | None = None,
    ) -> OrchestratorResponse:
        total_ms = (time.perf_counter() - start_time) * 1000
        try:
            self.repository.log_query(
                request_id=request_id,
                status=response.status,
                category_filter=category_filter,
                model_used=response.model_used,
                retrieval_mode=str(retrieval.details.get("mode", self.settings.RETRIEVAL_MODE)),
                candidate_count=retrieval.candidate_count,
                citation_count=len(response.citations),
                top_rerank_score=retrieval.top_score if retrieval.reranked else None,
                latency_ms=total_ms,
                pipeline_trace=[trace.model_dump() for trace in response.pipeline_trace],
            )
        except Exception as exc:
            logger.warning("Failed to persist query telemetry: %s", type(exc).__name__)
        return response

    async def answer(self, request: OrchestratorRequest) -> OrchestratorResponse:
        """Execute the full RAG pipeline and return a verified, structured response."""
        request_id = str(uuid4())
        start_time = time.perf_counter()
        raw_query = request.query.strip()
        norm_query, effective_query, retrieval, traces = await self._prepare_and_retrieve(request)
        citations = _build_citations(retrieval)

        # Gate 1: No retrieval matches OR below calibrated reranker abstention threshold.
        below_threshold = (
            retrieval.reranked
            and retrieval.top_score is not None
            and retrieval.top_score < self.settings.MIN_RELEVANCE_SCORE
        )
        if not citations or below_threshold:
            resp = OrchestratorResponse(
                request_id=request_id,
                query=raw_query,
                normalized_query=norm_query,
                effective_query=effective_query,
                status="insufficient_evidence",
                answer=("در اسناد رسمی موجود، شواهد کافی و مرتبطی برای پاسخ به این پرسش یافت نشد."),
                citations=[],
                abstention=True,
                pipeline_trace=traces,
            )
            return self._finalize_and_log(
                request_id=request_id, start_time=start_time, retrieval=retrieval, response=resp
            )

        # Gate 2: Explicit lexical/evidence-only mode.
        if request.mode == "evidence":
            resp = OrchestratorResponse(
                request_id=request_id,
                query=raw_query,
                normalized_query=norm_query,
                effective_query=effective_query,
                status="evidence_only",
                answer=(
                    "بخش‌های مرتبط زیر از اسناد دانشگاهی بازیابی شدند؛ "
                    "می‌توانید متن دقیق هر منبع را بررسی کنید."
                ),
                citations=citations,
                abstention=True,
                pipeline_trace=traces,
            )
            return self._finalize_and_log(
                request_id=request_id, start_time=start_time, retrieval=retrieval, response=resp
            )

        # Gate 3: LLM unconfigured / disabled -> degrade gracefully to retrieved evidence.
        if self.llm is None:
            resp = OrchestratorResponse(
                request_id=request_id,
                query=raw_query,
                normalized_query=norm_query,
                effective_query=effective_query,
                status="degraded_evidence_only",
                answer=(
                    "سرویس مدل زبانی در حال حاضر پیکربندی یا فعال نشده است؛ "
                    "اما اسناد مرتبط زیر برای بررسی مستقیم شما بازیابی شدند."
                ),
                citations=citations,
                abstention=True,
                degraded_reason="model_disabled",
                pipeline_trace=traces,
            )
            return self._finalize_and_log(
                request_id=request_id, start_time=start_time, retrieval=retrieval, response=resp
            )

        # Gate 4: Grounded LLM generation with fallback chain and strict citation verification.
        evidence = [
            Evidence(
                id=str(item["chunk_id"]),
                text=str(item["relevant_excerpt"]),
                document_id=str(item["document_id"]),
                page=int(item["page_number"]) if item["page_number"] is not None else None,
            )
            for item in citations
        ]
        gen_start = time.perf_counter()
        try:
            result = await self.llm.generate(effective_query, evidence)
            traces.append(
                PipelineStepTrace(
                    step_name="generation",
                    duration_ms=round((time.perf_counter() - gen_start) * 1000, 2),
                    details={"model_used": result.model_used, "attempts": result.attempts},
                )
            )
            by_id = {str(item["chunk_id"]): item for item in citations}
            chosen: list[dict[str, Any]] = []
            for claim in result.answer.claims:
                if not claim.citations or any(c.id not in by_id for c in claim.citations):
                    raise InvalidModelOutputError("Unrecognized evidence ID")
                for cited in claim.citations:
                    if by_id[cited.id] not in chosen:
                        chosen.append(by_id[cited.id])

            if result.answer.status == "answered" and result.answer.claims:
                answer_text = "\n".join(
                    claim.text
                    + " "
                    + "".join(f"[{chosen.index(by_id[c.id]) + 1}]" for c in claim.citations)
                    for claim in result.answer.claims
                )
                resp = OrchestratorResponse(
                    request_id=request_id,
                    query=raw_query,
                    normalized_query=norm_query,
                    effective_query=effective_query,
                    status="answered",
                    answer=answer_text,
                    citations=chosen,
                    abstention=False,
                    model_used=result.model_used,
                    pipeline_trace=traces,
                )
                return self._finalize_and_log(
                    request_id=request_id,
                    start_time=start_time,
                    retrieval=retrieval,
                    response=resp,
                )

            if result.answer.claims or result.answer.status not in {
                "insufficient_evidence",
                "ambiguous",
                "conflict",
            }:
                raise InvalidModelOutputError("Invalid status/claims combination")

            status_typed: Literal["insufficient_evidence", "ambiguous", "conflict"] = (
                "ambiguous"
                if result.answer.status == "ambiguous"
                else "conflict"
                if result.answer.status == "conflict"
                else "insufficient_evidence"
            )
            abstention_messages = {
                "insufficient_evidence": "شواهد موجود برای پاسخ دقیق به این پرسش کافی نیست.",
                "ambiguous": (
                    "پرسش شما نیازمند مشخص‌کردن جزئیات بیشتر "
                    "(مانند مقطع تحصیلی، نیمسال یا نوع دوره) است."
                ),
                "conflict": (
                    "در بخش‌های بازیابی‌شده تعارض یا ابهام وجود دارد و نیازمند بررسی منبع است."
                ),
            }
            resp = OrchestratorResponse(
                request_id=request_id,
                query=raw_query,
                normalized_query=norm_query,
                effective_query=effective_query,
                status=status_typed,
                answer=abstention_messages[status_typed],
                citations=citations if status_typed in {"ambiguous", "conflict"} else [],
                abstention=True,
                model_used=result.model_used,
                pipeline_trace=traces,
            )
            return self._finalize_and_log(
                request_id=request_id, start_time=start_time, retrieval=retrieval, response=resp
            )
        except (ProviderError, InvalidModelOutputError) as exc:
            reason = _map_provider_failure(exc)
            logger.warning("Generation degraded to evidence-only (%s): %s", reason, exc)
            traces.append(
                PipelineStepTrace(
                    step_name="generation",
                    duration_ms=round((time.perf_counter() - gen_start) * 1000, 2),
                    details={"degraded_reason": reason},
                )
            )
            resp = OrchestratorResponse(
                request_id=request_id,
                query=raw_query,
                normalized_query=norm_query,
                effective_query=effective_query,
                status="degraded_evidence_only",
                answer=(
                    "مدل هوش مصنوعی موقتاً در دسترس نبود یا با محدودیت سهمیه مواجه شد؛ "
                    "اما اسناد مرتبط زیر مستقیماً برای مطالعهٔ شما بازیابی شدند."
                ),
                citations=citations,
                abstention=True,
                degraded_reason=reason,
                pipeline_trace=traces,
            )
            return self._finalize_and_log(
                request_id=request_id, start_time=start_time, retrieval=retrieval, response=resp
            )

    async def stream_answer(self, request: OrchestratorRequest) -> AsyncIterator[dict[str, Any]]:
        """Stream pipeline stages, verified citations, answer chunks, and final payload as SSE."""
        yield {"event": "stage", "data": {"stage": "retrieving"}}
        response = await self.answer(request)
        if response.citations:
            yield {"event": "citations", "data": {"citations": response.citations}}
        yield {"event": "stage", "data": {"stage": "verifying"}}
        for piece in _chunk_text_for_stream(response.answer):
            yield {"event": "delta", "data": {"text": piece}}
            await asyncio.sleep(0.01)
        yield {"event": "done", "data": response.model_dump(mode="json")}
