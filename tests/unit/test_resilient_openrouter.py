"""Unit tests for ResilientOpenRouterProvider multi-model fallback and query rewrite."""

import json

import httpx
import pytest

from university_rag.generation.contract import (
    ChatTurn,
    Evidence,
    ProviderError,
    validate_answer,
)
from university_rag.generation.openrouter import ResilientOpenRouterProvider

EVIDENCE = [Evidence("e1", "شواهد رسمی دانشگاه", "DOC-1", 1)]


def test_validate_answer_strips_markdown_json_fences() -> None:
    fenced = (
        '```json\n{"status": "answered", "claims": [{"text": "پاسخ", "evidence_ids": ["e1"]}]}\n```'
    )
    validated = validate_answer(fenced, EVIDENCE)
    assert validated.status == "answered"
    assert validated.claims[0].text == "پاسخ"


@pytest.mark.asyncio
async def test_fallback_chain_switches_model_on_429_and_bad_json() -> None:
    calls: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content)
        model = body["model"]
        calls.append(model)
        assert body["provider"]["max_price"] == {"prompt": 0, "completion": 0, "request": 0}
        if model == "model-1:free":
            return httpx.Response(429)
        if model == "model-2:free":
            return httpx.Response(
                200,
                json={"choices": [{"finish_reason": "stop", "message": {"content": "not json"}}]},
            )
        answer = {"status": "answered", "claims": [{"text": "موفق", "evidence_ids": ["e1"]}]}
        return httpx.Response(
            200,
            json={
                "choices": [{"finish_reason": "stop", "message": {"content": json.dumps(answer)}}]
            },
        )

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        provider = ResilientOpenRouterProvider(
            api_key="test-key",
            models=["model-1:free", "model-2:free", "model-3:free"],
            client=client,
            max_price=0.0,
            max_retries_per_model=1,
        )
        result = await provider.generate("پرسش", EVIDENCE)

    assert result.model_used == "model-3:free"
    assert result.answer.claims[0].text == "موفق"
    assert calls == ["model-1:free", "model-2:free", "model-3:free"]


@pytest.mark.asyncio
async def test_auth_failure_fails_fast_without_trying_all_models() -> None:
    calls: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(json.loads(request.content)["model"])
        return httpx.Response(401)

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        provider = ResilientOpenRouterProvider(
            api_key="bad-key",
            models=["m1:free", "m2:free"],
            client=client,
        )
        with pytest.raises(ProviderError, match="401"):
            await provider.generate("پرسش", EVIDENCE)

    assert calls == ["m1:free"]


@pytest.mark.asyncio
async def test_rewrite_query_falls_back_cleanly_on_error() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(503)

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        provider = ResilientOpenRouterProvider(
            api_key="test-key",
            models=["m1:free"],
            client=client,
        )
        rewritten = await provider.rewrite_query(
            "برای ارشد چطور؟",
            [ChatTurn(role="user", content="ثبت نام کارشناسی کی هست؟")],
        )
    assert rewritten == "برای ارشد چطور؟"
