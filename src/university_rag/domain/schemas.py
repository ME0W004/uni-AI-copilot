"""Domain entities and contract schemas for University Knowledge Assistant."""

from datetime import UTC, datetime
from enum import StrEnum
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class HealthResponse(BaseModel):
    """Structured health endpoint response model."""

    status: str = Field(default="healthy", description="Application operational status")
    app_name: str = Field(..., description="Name of the running application")
    version: str = Field(..., description="Application semantic version")
    environment: str = Field(..., description="Current running environment")
    timestamp: datetime = Field(
        default_factory=lambda: datetime.now(UTC), description="UTC response timestamp"
    )


class AccessLevel(StrEnum):
    """Institutional access classifications for knowledge documents."""

    PUBLIC = "public"
    INTERNAL = "internal"
    RESTRICTED = "restricted"


class AcquisitionStatus(StrEnum):
    """Status tracking for raw document acquisition during research phase."""

    ACQUIRED = "acquired"
    PENDING = "pending"
    INACCESSIBLE = "inaccessible"
    LOGIN_REQUIRED = "login_required"
    EXTRACTION_FAILED = "extraction_failed"


class SourceRecord(BaseModel):
    """Contract for raw document sources acquired from university digital assets.

    Distinguishes verified factual attributes from optional unknown metadata.
    """

    model_config = ConfigDict(extra="forbid")

    source_id: str = Field(..., description="Stable unique source identifier (e.g. SRC-EDU-001)")
    document_id: str = Field(..., description="Associated document record identifier")
    title: str = Field(..., description="Official title of the acquired document")
    category: str = Field(..., description="University domain taxonomy category")
    source_type: str = Field(..., description="Source format type (e.g. pdf, html, docx)")
    source_url: str = Field(..., description="Authoritative origin URL or locator")
    local_path: str = Field(..., description="Relative storage path within knowledge_base/raw/")
    language: str = Field(default="fa", description="Primary content language code (ISO 639-1)")
    mime_type: str = Field(..., description="Standard MIME type (e.g. application/pdf)")
    retrieved_at: datetime = Field(..., description="Timestamp of document acquisition")
    published_at: datetime | None = Field(
        default=None, description="Official publication timestamp if known"
    )
    effective_date: str | None = Field(
        default=None, description="Institutional effective date or term"
    )
    version: str | None = Field(default=None, description="Document revision or circular number")
    access_level: AccessLevel = Field(
        default=AccessLevel.PUBLIC, description="Document access classification"
    )
    acquisition_status: AcquisitionStatus = Field(
        default=AcquisitionStatus.ACQUIRED,
        description="Physical acquisition state",
    )
    sha256: str = Field(
        ...,
        pattern=r"^[a-fA-F0-9]{64}$",
        description="Cryptographic SHA-256 digest of the raw byte stream",
    )
    notes: str | None = Field(
        default=None, description="Curator observations or acquisition anomalies"
    )


class DocumentSection(BaseModel):
    """Structured section within a normalized document."""

    heading: str = Field(..., description="Section title or heading hierarchy")
    content: str = Field(..., description="Normalized section text")
    page_start: int | None = Field(default=None, description="Origin starting page number")
    page_end: int | None = Field(default=None, description="Origin ending page number")


class DocumentRecord(BaseModel):
    """Contract for normalized document content prepared for indexing."""

    model_config = ConfigDict(extra="forbid")

    document_id: str = Field(..., description="Canonical document identifier")
    source_id: str = Field(..., description="Reference to origin SourceRecord")
    title: str = Field(..., description="Normalized document title")
    category: str = Field(..., description="Taxonomy classification")
    normalized_content: str = Field(..., description="Full clean extracted textual content")
    summary: str | None = Field(default=None, description="Brief institutional summary or abstract")
    sections: list[DocumentSection] = Field(
        default_factory=list, description="Extracted structural sections"
    )
    char_count: int = Field(..., ge=0, description="Total characters in normalized content")
    word_count: int = Field(..., ge=0, description="Total words in normalized content")
    language: str = Field(default="fa", description="Primary document language")
    processed_at: datetime = Field(..., description="Timestamp when normalization executed")
    content_hash: str = Field(
        ..., description="SHA-256 hash of normalized text for drift detection"
    )
    metadata: dict[str, Any] = Field(
        default_factory=dict, description="Extensible domain-specific metadata"
    )


class Citation(BaseModel):
    """Traceable citation linking generated answers to underlying retrieved evidence."""

    model_config = ConfigDict(extra="forbid")

    document_id: str = Field(..., description="Referenced document identifier")
    document_title: str = Field(..., description="Referenced document title")
    source_url: str | None = Field(
        default=None, description="Direct origin URL if publicly accessible"
    )
    page_number: int | None = Field(
        default=None, description="Specific page number if available (e.g. PDFs)"
    )
    section_heading: str | None = Field(
        default=None, description="Specific section heading or clause"
    )
    relevant_excerpt: str = Field(..., description="Exact textual span from retrieved evidence")
    document_version: str | None = Field(default=None, description="Document revision identifier")
    confidence_score: float | None = Field(
        default=None,
        ge=0.0,
        le=1.0,
        description="Retrieval similarity or reranking relevance score",
    )


class PipelineStepTrace(BaseModel):
    """Telemetry trace for a single step in the RAG execution pipeline."""

    model_config = ConfigDict(extra="forbid")

    step_name: str = Field(
        ...,
        description=(
            "Stage name (e.g. normalization, retrieval, rerank, generation, citation_verification)"
        ),
    )
    duration_ms: float = Field(..., ge=0.0, description="Step execution latency in milliseconds")
    details: dict[str, Any] = Field(
        default_factory=dict, description="Diagnostic data or counts for this step"
    )


class QueryRequest(BaseModel):
    """Incoming user natural-language query request."""

    model_config = ConfigDict(extra="forbid")

    query: str = Field(
        ..., min_length=2, max_length=1000, description="Persian natural language question"
    )
    category_filter: str | None = Field(
        default=None, description="Optional taxonomy category constraint"
    )
    top_k: int = Field(
        default=3, ge=1, le=10, description="Number of supporting passages/citations to return"
    )


class QueryResponse(BaseModel):
    """Grounded RAG query response with verifiable citations and telemetry."""

    model_config = ConfigDict(extra="forbid")

    query: str = Field(..., description="Original user question")
    normalized_query: str = Field(..., description="Persian-normalized question (ZWNJ preserved)")
    answer: str = Field(..., description="Evidence-grounded synthesized response in Persian")
    citations: list[Citation] = Field(
        default_factory=list, description="Traceable document citations"
    )
    abstention: bool = Field(
        default=False, description="Whether the system abstained due to lack of official evidence"
    )
    confidence: float | None = Field(
        default=None, ge=0.0, le=1.0, description="Calibrated confidence, unavailable in demo"
    )
    response_mode: Literal["prepared_demo", "metadata_search"] = "prepared_demo"
    pipeline_trace: list[PipelineStepTrace] = Field(
        default_factory=list, description="Execution lifecycle telemetry"
    )
    timestamp: datetime = Field(
        default_factory=lambda: datetime.now(UTC), description="Response timestamp"
    )
