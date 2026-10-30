"""Unit tests for domain schemas and contract JSON schemas."""

import json
from pathlib import Path
from typing import Any

import jsonschema
import pytest
from pydantic import ValidationError

from university_rag.domain.schemas import (
    AccessLevel,
    AcquisitionStatus,
    Citation,
    DocumentRecord,
    HealthResponse,
    SourceRecord,
)


def test_health_response_schema() -> None:
    """Verify HealthResponse model serialization."""
    health = HealthResponse(
        status="healthy",
        app_name="University Knowledge Assistant",
        version="0.1.0",
        environment="testing",
    )
    data = health.model_dump()
    assert data["status"] == "healthy"
    assert data["app_name"] == "University Knowledge Assistant"
    assert "timestamp" in data


def test_source_record_pydantic_validation(sample_source_record_data: dict[str, Any]) -> None:
    """Verify sample fixture loads into Pydantic SourceRecord successfully."""
    record = SourceRecord.model_validate(sample_source_record_data)
    assert record.source_id == "SRC-FIXTURE-EDU-001"
    assert record.access_level == AccessLevel.PUBLIC
    assert record.acquisition_status == AcquisitionStatus.ACQUIRED
    assert len(record.sha256) == 64


def test_source_record_invalid_sha256(sample_source_record_data: dict[str, Any]) -> None:
    """Verify that malformed SHA-256 strings are rejected by Pydantic validation."""
    invalid_data = sample_source_record_data.copy()
    invalid_data["sha256"] = "invalid_short_hash"
    with pytest.raises(ValidationError):
        SourceRecord.model_validate(invalid_data)


def test_document_record_pydantic_validation(sample_document_record_data: dict[str, Any]) -> None:
    """Verify sample fixture loads into Pydantic DocumentRecord successfully."""
    doc = DocumentRecord.model_validate(sample_document_record_data)
    assert doc.document_id == "DOC-FIXTURE-EDU-001"
    assert doc.char_count == 147
    assert doc.word_count == 27
    assert len(doc.sections) == 2
    assert doc.sections[0].heading == "ماده ۱: مدارک لازم"


def test_document_record_negative_counts(sample_document_record_data: dict[str, Any]) -> None:
    """Verify that negative character/word counts are rejected."""
    invalid_data = sample_document_record_data.copy()
    invalid_data["char_count"] = -10
    with pytest.raises(ValidationError):
        DocumentRecord.model_validate(invalid_data)


def test_citation_model_validation() -> None:
    """Verify Citation model attributes and validation."""
    citation = Citation(
        document_id="DOC-EDU-001",
        document_title="آیین‌نامه آموزشی",
        source_url="https://example.ac.ir/bachelor.pdf",
        page_number=5,
        section_heading="ماده ۳",
        relevant_excerpt="نمره قبولی ۱۰ می‌باشد.",
        confidence_score=0.92,
    )
    assert citation.document_id == "DOC-EDU-001"
    assert citation.page_number == 5
    assert citation.confidence_score == 0.92


def test_source_record_json_schema_validation(sample_source_record_data: dict[str, Any]) -> None:
    """Verify sample source fixture satisfies docs/contracts/source-record.schema.json."""
    schema_path = Path("docs/contracts/source-record.schema.json")
    with open(schema_path, encoding="utf-8") as f:
        schema = json.load(f)

    # Must not raise jsonschema.exceptions.ValidationError
    jsonschema.validate(instance=sample_source_record_data, schema=schema)


def test_document_record_json_schema_validation(
    sample_document_record_data: dict[str, Any],
) -> None:
    """Verify sample document fixture satisfies docs/contracts/document-record.schema.json."""
    schema_path = Path("docs/contracts/document-record.schema.json")
    with open(schema_path, encoding="utf-8") as f:
        schema = json.load(f)

    # Must not raise jsonschema.exceptions.ValidationError
    jsonschema.validate(instance=sample_document_record_data, schema=schema)
