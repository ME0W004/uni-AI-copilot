"""Validate generated claims against server-owned evidence identities.

Identity validation establishes traceability, not whether the evidence entails a claim.
"""

import re
from dataclasses import dataclass
from typing import Literal, Protocol

from pydantic import BaseModel, ConfigDict, Field, ValidationError

_FENCE_RE = re.compile(r"^\s*```(?:json)?\s*\n?(.*?)\n?\s*```\s*$", re.DOTALL | re.IGNORECASE)


@dataclass(frozen=True)
class Evidence:
    """An evidence passage supplied by the application, never by the model."""

    id: str
    text: str
    document_id: str
    page: int | None


class ChatTurn(BaseModel):
    """A single prior conversation turn used only for follow-up query rewriting."""

    model_config = ConfigDict(extra="forbid")

    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=2000)


class _Claim(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    text: str = Field(min_length=1, max_length=4000)
    evidence_ids: list[str] = Field(min_length=1, max_length=10)


class _ModelAnswer(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    status: Literal["answered", "insufficient_evidence", "ambiguous", "conflict"]
    claims: list[_Claim] = Field(max_length=20)


@dataclass(frozen=True)
class ValidatedClaim:
    """Claim linked to evidence objects controlled by the application."""

    text: str
    citations: list[Evidence]


@dataclass(frozen=True)
class ValidatedAnswer:
    """Structurally validated answer; semantic correctness remains unverified."""

    status: str
    claims: list[ValidatedClaim]


@dataclass(frozen=True)
class GenerationResult:
    """Validated answer along with routing metadata from the provider."""

    answer: ValidatedAnswer
    model_used: str
    attempts: int


class InvalidModelOutputError(ValueError):
    """The provider returned an invalid or untraceable answer."""


class ProviderError(RuntimeError):
    """Provider failure without exposing request data or credentials."""


class AnswerProvider(Protocol):
    """Synchronous interface for generating a response from explicitly selected evidence."""

    def generate(self, question: str, evidence: list[Evidence]) -> ValidatedAnswer:
        """Return a validated response or raise an error."""
        ...


class AsyncAnswerProvider(Protocol):
    """Asynchronous provider interface with multi-turn query rewriting support."""

    async def generate(self, question: str, evidence: list[Evidence]) -> GenerationResult:
        """Return a validated generation result or raise ProviderError/InvalidModelOutputError."""
        ...

    async def rewrite_query(self, question: str, history: list[ChatTurn]) -> str:
        """Rewrite a follow-up question into a standalone query; fall back cleanly on failure."""
        ...


def _strip_json_fences(raw: str) -> str:
    match = _FENCE_RE.match(raw)
    if match:
        return match.group(1).strip()
    return raw.strip()


def validate_answer(raw: str, evidence: list[Evidence]) -> ValidatedAnswer:
    """Reject fabricated identities, missing citations, and malformed outputs."""
    cleaned = _strip_json_fences(raw)
    try:
        answer = _ModelAnswer.model_validate_json(cleaned)
    except ValidationError as exc:
        raise InvalidModelOutputError("Invalid answer structure") from exc
    index = {item.id: item for item in evidence}
    if len(index) != len(evidence):
        raise InvalidModelOutputError("Duplicate evidence identifiers")
    if (answer.status == "answered") != bool(answer.claims):
        raise InvalidModelOutputError("Invalid claims for answer status")
    claims = []
    for claim in answer.claims:
        if not claim.text.strip() or any(key not in index for key in claim.evidence_ids):
            raise InvalidModelOutputError("Invalid claim or evidence identifier")
        claims.append(ValidatedClaim(claim.text, [index[key] for key in claim.evidence_ids]))
    return ValidatedAnswer(answer.status, claims)
