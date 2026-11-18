"""The optional model route must fail closed and use real server-owned evidence."""

import json
from typing import Any

import httpx
import pytest
from fastapi.testclient import TestClient

from university_rag.core.config import Settings
from university_rag.generation.contract import Evidence, ValidatedAnswer, ValidatedClaim

QUESTION = "تسویه حساب اینترنتی"


def test_generation_disabled_by_default(client: TestClient) -> None:
    response = client.post("/api/v1/query", json={"query": QUESTION, "mode": "generate"})
    assert response.status_code == 503
    assert response.json()["detail"] == "model_disabled"


def test_unapproved_question_never_reaches_provider(
    client: TestClient, test_settings: Settings
) -> None:
    test_settings.LLM_ENABLED = True
    test_settings.LLM_FREE_TIER_VERIFIED = True
    response = client.post(
        "/api/v1/query", json={"query": "پرسش حاوی اطلاعات خصوصی", "mode": "generate"}
    )
    assert response.status_code == 422


def test_generated_answer_uses_retrieved_citation(
    client: TestClient, test_settings: Settings, monkeypatch: pytest.MonkeyPatch
) -> None:
    from university_rag.api.v1 import query

    class FakeProvider:
        def generate(self, question: str, evidence: list[Evidence]) -> ValidatedAnswer:
            assert question == QUESTION
            assert evidence
            return ValidatedAnswer("answered", [ValidatedClaim("آزمون", [evidence[0]])])

    test_settings.LLM_ENABLED = True
    test_settings.LLM_FREE_TIER_VERIFIED = True
    test_settings.LLM_API_KEY = "test-key"
    monkeypatch.setattr(query, "build_provider", lambda settings: FakeProvider())
    response = client.post("/api/v1/query", json={"query": QUESTION, "mode": "generate"})
    assert response.status_code == 200
    data: dict[str, Any] = response.json()
    assert data["status"] == "answered"
    assert data["answer"] == "آزمون [1]"
    assert data["citations"][0]["chunk_id"]
    assert data["citations"][0]["page_number"]
    assert data["provisional"] is True


def test_provider_failure_is_not_reported_as_success(
    client: TestClient, test_settings: Settings, monkeypatch: pytest.MonkeyPatch
) -> None:
    from university_rag.api.v1 import query
    from university_rag.generation.contract import ProviderError

    class FailingProvider:
        def generate(self, question: str, evidence: list[Evidence]) -> ValidatedAnswer:
            raise ProviderError("Provider HTTP 429")

    test_settings.LLM_ENABLED = True
    test_settings.LLM_FREE_TIER_VERIFIED = True
    test_settings.LLM_API_KEY = "test-key"
    monkeypatch.setattr(query, "build_provider", lambda settings: FailingProvider())
    response = client.post("/api/v1/query", json={"query": QUESTION, "mode": "generate"})
    assert response.status_code == 503
    assert response.json()["detail"] == "model_quota"


def test_free_tier_gate_blocks_enabled_model(client: TestClient, test_settings: Settings) -> None:
    test_settings.LLM_ENABLED = True
    test_settings.LLM_FREE_TIER_VERIFIED = False
    response = client.post("/api/v1/query", json={"query": QUESTION, "mode": "generate"})
    assert response.status_code == 503


def test_openrouter_missing_key_is_reported_before_generation(
    client: TestClient, test_settings: Settings
) -> None:
    test_settings.LLM_ENABLED = True
    test_settings.LLM_PROVIDER = "openrouter"
    test_settings.LLM_API_KEY = None
    response = client.post("/api/v1/query", json={"query": QUESTION, "mode": "generate"})
    assert response.status_code == 503
    assert response.json()["detail"] == "model_config"


def test_unknown_citation_is_rejected(
    client: TestClient, test_settings: Settings, monkeypatch: pytest.MonkeyPatch
) -> None:
    from university_rag.api.v1 import query

    class FakeProvider:
        def generate(self, question: str, evidence: list[Evidence]) -> ValidatedAnswer:
            fabricated = Evidence("unknown", "fabricated", "doc", 1)
            return ValidatedAnswer("answered", [ValidatedClaim("ادعا", [fabricated])])

    test_settings.LLM_ENABLED = True
    test_settings.LLM_FREE_TIER_VERIFIED = True
    test_settings.LLM_API_KEY = "test-key"
    monkeypatch.setattr(query, "build_provider", lambda settings: FakeProvider())
    response = client.post("/api/v1/query", json={"query": QUESTION, "mode": "generate"})
    assert response.status_code == 503


def test_full_route_with_simulated_gemini_response(
    client: TestClient, test_settings: Settings, monkeypatch: pytest.MonkeyPatch
) -> None:
    from university_rag.api.v1 import query
    from university_rag.generation.gemini import GeminiProvider

    def handler(request: httpx.Request) -> httpx.Response:
        payload = json.loads(request.content)
        supplied = json.loads(payload["contents"][0]["parts"][0]["text"])
        answer = {
            "status": "answered",
            "claims": [{"text": "آزمایش", "evidence_ids": [supplied["evidence"][0]["id"]]}],
        }
        return httpx.Response(
            200,
            json={
                "candidates": [
                    {"finishReason": "STOP", "content": {"parts": [{"text": json.dumps(answer)}]}}
                ]
            },
        )

    test_settings.LLM_ENABLED = True
    test_settings.LLM_FREE_TIER_VERIFIED = True
    test_settings.LLM_API_KEY = "test-key"
    with httpx.Client(transport=httpx.MockTransport(handler)) as model_client:
        monkeypatch.setattr(
            query, "build_provider", lambda settings: GeminiProvider("test", "model", model_client)
        )
        response = client.post("/api/v1/query", json={"query": QUESTION, "mode": "generate"})
    assert response.status_code == 200
    assert response.json()["answer"] == "آزمایش [1]"
    assert response.json()["citations"][0]["chunk_id"]


def test_full_route_with_simulated_openrouter(
    client: TestClient, test_settings: Settings, monkeypatch: pytest.MonkeyPatch
) -> None:
    from university_rag.api.v1 import query
    from university_rag.generation.openrouter import FREE_MODEL, OpenRouterProvider

    def handler(request: httpx.Request) -> httpx.Response:
        payload = json.loads(request.content)
        supplied = json.loads(payload["messages"][1]["content"])
        answer = {
            "status": "answered",
            "claims": [{"text": "آزمایش", "evidence_ids": [supplied["evidence"][0]["id"]]}],
        }
        return httpx.Response(
            200,
            json={
                "choices": [{"finish_reason": "stop", "message": {"content": json.dumps(answer)}}]
            },
        )

    test_settings.LLM_ENABLED = True
    test_settings.LLM_PROVIDER = "openrouter"
    test_settings.LLM_FREE_TIER_VERIFIED = False
    test_settings.LLM_MODEL = FREE_MODEL
    test_settings.LLM_API_KEY = "test-key"
    with httpx.Client(transport=httpx.MockTransport(handler)) as model_client:
        monkeypatch.setattr(
            query,
            "build_provider",
            lambda settings: OpenRouterProvider("test", FREE_MODEL, model_client),
        )
        response = client.post("/api/v1/query", json={"query": QUESTION, "mode": "generate"})
    assert response.status_code == 200
    assert response.json()["answer"] == "آزمایش [1]"
    assert response.json()["citations"][0]["chunk_id"]
