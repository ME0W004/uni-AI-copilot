"""OpenRouter adapter is free-only and validates the model response locally."""

import json

import httpx
import pytest

from university_rag.generation.contract import Evidence, InvalidModelOutputError, ProviderError
from university_rag.generation.openrouter import OpenRouterProvider

MODEL = "particle-ai/particle-1:free"
EVIDENCE = [Evidence("p1", "public excerpt", "doc", 1)]


def test_free_model_request_and_citation_validation() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content)
        assert request.headers["authorization"] == "Bearer test-key"
        assert body["model"] == MODEL
        assert body["response_format"] == {"type": "json_object"}
        assert body["provider"]["max_price"] == {"prompt": 0, "completion": 0, "request": 0}
        assert body["provider"]["require_parameters"] is True
        assert "public excerpt" in body["messages"][1]["content"]
        response = {"status": "answered", "claims": [{"text": "جواب", "evidence_ids": ["p1"]}]}
        return httpx.Response(
            200,
            json={
                "choices": [{"finish_reason": "stop", "message": {"content": json.dumps(response)}}]
            },
        )

    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        result = OpenRouterProvider("test-key", MODEL, client).generate("پرسش", EVIDENCE)
    assert result.claims[0].citations[0] == EVIDENCE[0]


@pytest.mark.parametrize("model", ["google/gemma-4-31b-it", "openrouter/auto", "openrouter/free"])
def test_rejects_paid_and_unverified_routes(model: str) -> None:
    with httpx.Client() as client, pytest.raises(ValueError):
        OpenRouterProvider("test-key", model, client)


def test_fabricated_citations_are_rejected() -> None:
    response = {"status": "answered", "claims": [{"text": "جواب", "evidence_ids": ["fake"]}]}
    payload = {"choices": [{"finish_reason": "stop", "message": {"content": json.dumps(response)}}]}
    with (
        httpx.Client(
            transport=httpx.MockTransport(lambda _: httpx.Response(200, json=payload))
        ) as client,
        pytest.raises(InvalidModelOutputError),
    ):
        OpenRouterProvider("test-key", MODEL, client).generate("پرسش", EVIDENCE)


@pytest.mark.parametrize("status", [401, 403, 429, 500])
def test_upstream_failure_is_not_a_success(status: int) -> None:
    with (
        httpx.Client(transport=httpx.MockTransport(lambda _: httpx.Response(status))) as client,
        pytest.raises(ProviderError),
    ):
        OpenRouterProvider("test-key", MODEL, client).generate("پرسش", EVIDENCE)


def test_timeout_and_incomplete_output_fail_closed() -> None:
    def timeout(request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("timeout", request=request)

    with (
        httpx.Client(transport=httpx.MockTransport(timeout)) as client,
        pytest.raises(ProviderError, match="timeout"),
    ):
        OpenRouterProvider("test-key", MODEL, client).generate("پرسش", EVIDENCE)
    payload = {"choices": [{"finish_reason": "length", "message": {"content": "{}"}}]}
    with (
        httpx.Client(
            transport=httpx.MockTransport(lambda _: httpx.Response(200, json=payload))
        ) as client,
        pytest.raises(ProviderError, match="incomplete"),
    ):
        OpenRouterProvider("test-key", MODEL, client).generate("پرسش", EVIDENCE)
