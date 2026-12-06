"""Validate generated claims against server-owned evidence identities.

Identity validation establishes traceability, not whether the evidence entails a claim.
"""

from dataclasses import dataclass
from typing import Literal, Protocol

from pydantic import BaseModel, ConfigDict, Field, ValidationError


@dataclass(frozen=True)
class Evidence:
    """An evidence passage supplied by the application, never by the model."""

    id: str
    text: str
    document_id: str
    page: int | None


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


class InvalidModelOutputError(ValueError):
    """The provider returned an invalid or untraceable answer."""


class ProviderError(RuntimeError):
    """Provider failure without exposing request data or credentials."""


class AnswerProvider(Protocol):
    """Interface for generating a response from explicitly selected evidence."""

    def generate(self, question: str, evidence: list[Evidence]) -> ValidatedAnswer:
        """Return a validated response or raise an error."""
        ...


def validate_answer(raw: str, evidence: list[Evidence]) -> ValidatedAnswer:
    """Reject fabricated identities, missing citations, and malformed outputs."""
    try:
        answer = _ModelAnswer.model_validate_json(raw)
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
