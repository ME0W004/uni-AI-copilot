"""Evidence-only real search endpoint with honest service status."""

import logging
from pathlib import Path
from typing import Annotated, Any, Literal
from uuid import uuid4

import httpx
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field

from university_rag.core.config import Settings, get_settings
from university_rag.generation.contract import (
    AnswerProvider,
    Evidence,
    InvalidModelOutputError,
    ProviderError,
    ValidatedAnswer,
)
from university_rag.generation.gemini import GeminiProvider
from university_rag.generation.openrouter import FREE_MODEL, OpenRouterProvider
from university_rag.retrieval.corpus import load_corpus
from university_rag.retrieval.lexical import LexicalIndex

router = APIRouter()
logger = logging.getLogger(__name__)

PUBLIC_DEMO_QUESTIONS = frozenset(
    {
        "تسویه حساب اینترنتی",
        "حذف و اضافه نیمسال اول در چه روزهایی اعلام شده است؟",
        "آخرین مهلت ارائه درخواست مرخصی در ابتدای سال چه تاریخی است؟",
        "کلاس‌های نیمسال اول چه روزی شروع می‌شود؟",
    }
)


class ManagedGemini:
    """Open and close the HTTP client around a single authorized request."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def generate(self, question: str, evidence: list[Evidence]) -> ValidatedAnswer:
        with httpx.Client(trust_env=False) as client:
            return GeminiProvider(
                self.settings.LLM_API_KEY or "", self.settings.LLM_MODEL, client
            ).generate(question, evidence)


class ManagedOpenRouter:
    """Open and close the HTTP client for one explicitly free-model request."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def generate(self, question: str, evidence: list[Evidence]) -> ValidatedAnswer:
        with httpx.Client(trust_env=False) as client:
            return OpenRouterProvider(
                self.settings.LLM_API_KEY or "", self.settings.LLM_MODEL, client
            ).generate(question, evidence)


def build_provider(settings: Settings) -> AnswerProvider:
    """Create the configured provider only after all request gates pass."""
    if not settings.LLM_API_KEY:
        raise ValueError("Model configuration unavailable")
    if settings.LLM_PROVIDER == "gemini":
        return ManagedGemini(settings)
    if settings.LLM_PROVIDER == "openrouter" and settings.LLM_MODEL == FREE_MODEL:
        return ManagedOpenRouter(settings)
    raise ValueError("Model configuration unavailable")


class Request(BaseModel):
    model_config = ConfigDict(extra="forbid")
    query: str = Field(min_length=2, max_length=1000)
    category_filter: str | None = None
    top_k: int = Field(default=3, ge=1, le=10)
    mode: Literal["evidence", "generate"] = "evidence"


@router.post("/query", tags=["Search"])
def query(request: Request, settings: Annotated[Settings, Depends(get_settings)]) -> dict[str, Any]:
    """Return real excerpts or an explicitly enabled answer for fixed public questions."""
    if not request.query.strip():
        raise HTTPException(status_code=422, detail="Query is empty")
    if request.mode == "generate":
        if request.query not in PUBLIC_DEMO_QUESTIONS:
            raise HTTPException(
                status_code=422, detail="Only approved public demo questions allowed"
            )
        if not settings.LLM_ENABLED or (
            settings.LLM_PROVIDER != "openrouter" and not settings.LLM_FREE_TIER_VERIFIED
        ):
            raise HTTPException(status_code=503, detail="model_disabled")
        if not settings.LLM_API_KEY or (
            settings.LLM_PROVIDER == "openrouter" and settings.LLM_MODEL != FREE_MODEL
        ):
            raise HTTPException(status_code=503, detail="model_config")
    try:
        corpus, metadata = load_corpus(Path(__file__).resolve().parents[4])
        matches = LexicalIndex(corpus).search(request.query, request.top_k, request.category_filter)
    except (OSError, ValueError, KeyError) as exc:
        logger.error("Corpus unavailable: %s", type(exc).__name__)
        raise HTTPException(status_code=503, detail="Corpus unavailable") from exc
    citations = []
    for match in matches:
        info = metadata[match.passage.id]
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
            }
        )
    if request.mode == "generate" and citations:
        evidence = [
            Evidence(
                id=str(citation["chunk_id"]),
                text=str(citation["relevant_excerpt"]),
                document_id=str(citation["document_id"]),
                page=int(str(citation["page_number"])),
            )
            for citation in citations
        ]
        try:
            generated = build_provider(settings).generate(request.query, evidence)
            by_id = {str(item["chunk_id"]): item for item in citations}
            chosen = []
            for claim in generated.claims:
                if not claim.citations or any(item.id not in by_id for item in claim.citations):
                    raise InvalidModelOutputError("Unrecognized evidence")
                for item in claim.citations:
                    if by_id[item.id] not in chosen:
                        chosen.append(by_id[item.id])
            if generated.status == "answered" and generated.claims:
                answer = "\n".join(
                    claim.text
                    + " "
                    + "".join(f"[{chosen.index(by_id[item.id]) + 1}]" for item in claim.citations)
                    for claim in generated.claims
                )
                return {
                    "request_id": str(uuid4()),
                    "query": request.query,
                    "status": "answered",
                    "answer": answer,
                    "citations": chosen,
                    "abstention": False,
                    "confidence": None,
                    "provisional": True,
                }
            if generated.claims or generated.status not in {
                "insufficient_evidence",
                "ambiguous",
                "conflict",
            }:
                raise InvalidModelOutputError("Invalid response status")
            return {
                "request_id": str(uuid4()),
                "query": request.query,
                "status": generated.status,
                "answer": {
                    "insufficient_evidence": "شواهد موجود برای پاسخ کافی نیست.",
                    "ambiguous": "پرسش مبهم است و به توضیح نیاز دارد.",
                    "conflict": "در شواهد تعارض وجود دارد و نیاز به بررسی است.",
                }[generated.status],
                "citations": [],
                "abstention": True,
                "confidence": None,
                "provisional": True,
            }
        except ProviderError as exc:
            logger.warning("Model request failed: %s", type(exc).__name__)
            message = str(exc)
            if message == "Provider HTTP 429":
                detail = "model_quota"
            elif message in {"Provider HTTP 401", "Provider HTTP 403"}:
                detail = "model_auth"
            elif message == "Provider timeout":
                detail = "model_timeout"
            else:
                detail = "model_unavailable"
            raise HTTPException(status_code=503, detail=detail) from exc
        except (InvalidModelOutputError, ValueError) as exc:
            logger.warning("Model request failed: %s", type(exc).__name__)
            raise HTTPException(status_code=503, detail="model_invalid_response") from exc
    return {
        "request_id": str(uuid4()),
        "query": request.query,
        "status": "evidence_only" if citations else "no_evidence",
        "answer": (
            "قطعه‌های زیر با واژه‌های پرسش مطابقت دارند؛ پاسخ تولید نشده است "
            "و ارتباط آنها باید بررسی شود."
            if citations
            else "قطعه‌ای با واژه‌های پرسش یافت نشد؛ این نتیجه به معنی نبود سند نیست."
        ),
        "citations": citations,
        "abstention": True,
        "confidence": None,
        "provisional": True,
    }
