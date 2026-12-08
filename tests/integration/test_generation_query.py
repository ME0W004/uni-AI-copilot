"""Integration tests for the production RAG orchestrator and API routes."""

from typing import Any

import pytest
from fastapi.testclient import TestClient

from university_rag.core.config import Settings, get_settings
from university_rag.generation.contract import (
    ChatTurn,
    Evidence,
    GenerationResult,
    ProviderError,
    ValidatedAnswer,
    ValidatedClaim,
)
from university_rag.main import create_application

QUESTION = "تسویه حساب اینترنتی"


def test_disabled_llm_degrades_gracefully_to_evidence(client: TestClient) -> None:
    response = client.post("/api/v1/query", json={"query": QUESTION, "mode": "generate"})
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "degraded_evidence_only"
    assert data["degraded_reason"] == "model_disabled"
    assert data["abstention"] is True
    assert data["citations"]


def test_prepared_example_field_is_rejected_as_extra(client: TestClient) -> None:
    response = client.post("/api/v1/query", json={"query": QUESTION, "prepared_example": True})
    assert response.status_code == 422


def test_no_matches_never_calls_model(client: TestClient, app: Any) -> None:
    runtime = app.dependency_overrides.get(get_settings)
    assert runtime is not None

    class UnexpectedLLM:
        async def generate(self, question: str, evidence: list[Evidence]) -> GenerationResult:
            pytest.fail("No evidence must not invoke LLM")

        async def rewrite_query(self, question: str, history: list[ChatTurn]) -> str:
            return question

    # Force runtime initialization then inject LLM spy
    client.get("/ready")
    app.state.runtime.orchestrator.llm = UnexpectedLLM()

    response = client.post("/api/v1/query", json={"query": "zzzxxyyqq"})
    assert response.status_code == 200
    assert response.json()["status"] == "insufficient_evidence"
    assert response.json()["citations"] == []


def test_generated_answer_uses_server_owned_citations(client: TestClient, app: Any) -> None:
    class FakeLLM:
        async def generate(self, question: str, evidence: list[Evidence]) -> GenerationResult:
            assert evidence
            return GenerationResult(
                answer=ValidatedAnswer(
                    "answered", [ValidatedClaim("تسویه آنلاین است.", [evidence[0]])]
                ),
                model_used="particle-ai/particle-1:free",
                attempts=1,
            )

        async def rewrite_query(self, question: str, history: list[ChatTurn]) -> str:
            return question

    client.get("/ready")
    app.state.runtime.orchestrator.llm = FakeLLM()

    response = client.post("/api/v1/query", json={"query": QUESTION})
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "answered"
    assert data["answer"] == "تسویه آنلاین است. [1]"
    assert data["model_used"] == "particle-ai/particle-1:free"
    assert data["citations"][0]["chunk_id"] == "chunk-clearance-1"
    assert data["citations"][0]["section_heading"] == "مراحل تسویه"


def test_provider_quota_failure_degrades_gracefully_with_evidence(
    client: TestClient, app: Any
) -> None:
    class QuotaLLM:
        async def generate(self, question: str, evidence: list[Evidence]) -> GenerationResult:
            raise ProviderError("Provider HTTP 429")

        async def rewrite_query(self, question: str, history: list[ChatTurn]) -> str:
            return question

    client.get("/ready")
    app.state.runtime.orchestrator.llm = QuotaLLM()

    response = client.post("/api/v1/query", json={"query": QUESTION})
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "degraded_evidence_only"
    assert data["degraded_reason"] == "model_quota"
    assert data["abstention"] is True
    assert len(data["citations"]) >= 1


def test_unknown_citation_degrades_cleanly_without_exposing_hallucination(
    client: TestClient, app: Any
) -> None:
    class HallucinatingLLM:
        async def generate(self, question: str, evidence: list[Evidence]) -> GenerationResult:
            fake = Evidence("fabricated-id", "fake text", "DOC-FAKE", 1)
            return GenerationResult(
                answer=ValidatedAnswer("answered", [ValidatedClaim("جواب جعلی", [fake])]),
                model_used="test-model",
                attempts=1,
            )

        async def rewrite_query(self, question: str, history: list[ChatTurn]) -> str:
            return question

    client.get("/ready")
    app.state.runtime.orchestrator.llm = HallucinatingLLM()

    response = client.post("/api/v1/query", json={"query": QUESTION})
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "degraded_evidence_only"
    assert data["degraded_reason"] == "model_invalid_response"
    assert "جواب جعلی" not in data["answer"]


def test_follow_up_history_triggers_query_rewrite(client: TestClient, app: Any) -> None:
    seen_queries: list[str] = []

    class RewritingLLM:
        async def rewrite_query(self, question: str, history: list[ChatTurn]) -> str:
            assert len(history) == 2
            return "حذف و اضافه نیمسال اول"

        async def generate(self, question: str, evidence: list[Evidence]) -> GenerationResult:
            seen_queries.append(question)
            return GenerationResult(
                answer=ValidatedAnswer("answered", [ValidatedClaim("۴ و ۵ مهر.", [evidence[0]])]),
                model_used="test-model",
                attempts=1,
            )

    client.get("/ready")
    app.state.runtime.orchestrator.llm = RewritingLLM()

    response = client.post(
        "/api/v1/query",
        json={
            "query": "زمانش کی هست؟",
            "history": [
                {"role": "user", "content": "حذف و اضافه چطور انجام میشه؟"},
                {"role": "assistant", "content": "بصورت اینترنتی انجام می‌شود."},
            ],
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert data["effective_query"] == "حذف و اضافه نیمسال اول"
    assert seen_queries == ["حذف و اضافه نیمسال اول"]
    assert data["citations"][0]["document_id"] == "DOC-EDU-001"


def test_sse_stream_endpoint_emits_stages_citations_deltas_and_done(
    client: TestClient, app: Any
) -> None:
    class StreamLLM:
        async def rewrite_query(self, question: str, history: list[ChatTurn]) -> str:
            return question

        async def generate(self, question: str, evidence: list[Evidence]) -> GenerationResult:
            return GenerationResult(
                answer=ValidatedAnswer("answered", [ValidatedClaim("پاسخ تستی", [evidence[0]])]),
                model_used="test-model",
                attempts=1,
            )

    client.get("/ready")
    app.state.runtime.orchestrator.llm = StreamLLM()

    response = client.post("/api/v1/query/stream", json={"query": QUESTION})
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/event-stream")
    body = response.text
    assert "event: stage" in body
    assert "event: citations" in body
    assert "event: delta" in body
    assert "event: done" in body
    assert "پاسخ تستی [1]" in body


def test_documents_feedback_and_readiness_endpoints(client: TestClient) -> None:
    ready = client.get("/ready")
    assert ready.status_code == 200
    assert ready.json()["status"] == "ready"
    assert ready.json()["bm25_chunks"] == 4

    docs = client.get("/api/v1/documents?category=regulations")
    assert docs.status_code == 200
    assert docs.json()["total"] == 4
    assert docs.json()["filtered_count"] == 1
    assert docs.json()["documents"][0]["document_id"] == "DOC-REG-001"

    query_res = client.post("/api/v1/query", json={"query": QUESTION})
    req_id = query_res.json()["request_id"]
    fb = client.post(
        "/api/v1/feedback",
        json={"request_id": req_id, "rating": "helpful", "comment": "دقیق بود"},
    )
    assert fb.status_code == 201
    assert fb.json()["rating"] == "helpful"


def test_rate_limiter_blocks_excessive_requests(seeded_settings: Settings) -> None:
    limited_settings = seeded_settings.model_copy(update={"RATE_LIMIT_PER_MINUTE": 2})
    limited_app = create_application(limited_settings)
    limited_app.dependency_overrides[get_settings] = lambda: limited_settings
    limited_client = TestClient(limited_app)

    assert limited_client.post("/api/v1/query", json={"query": QUESTION}).status_code == 200
    assert limited_client.post("/api/v1/query", json={"query": QUESTION}).status_code == 200
    third = limited_client.post("/api/v1/query", json={"query": QUESTION})
    assert third.status_code == 429
    assert third.json()["detail"] == "rate_limit_exceeded"
