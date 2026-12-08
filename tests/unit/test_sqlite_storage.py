"""Unit tests for SQLite AppRepository (documents catalog, telemetry, and feedback)."""

from pathlib import Path

from university_rag.storage.sqlite import AppRepository, IndexedDocumentRow


def test_sqlite_document_catalog_query_logs_and_feedback(tmp_path: Path) -> None:
    repo = AppRepository(tmp_path / "app.db")
    assert repo.is_healthy() is True

    repo.replace_documents(
        [
            IndexedDocumentRow(
                document_id="DOC-EDU-001",
                source_id="SRC-EDU-001",
                title="تقویم آموزشی رسمی",
                category="education",
                source_type="pdf",
                source_url="https://example.ac.ir/cal",
                version="1405",
                sha256="a" * 64,
                page_count=3,
                chunk_count=10,
                quality_tier="verified",
                indexed_at="2026-12-06T00:00:00Z",
            ),
            IndexedDocumentRow(
                document_id="DOC-REG-001",
                source_id="SRC-REG-001",
                title="آیین‌نامه انضباطی",
                category="regulations",
                source_type="pdf",
                source_url="https://example.ac.ir/reg",
                version="1402",
                sha256="b" * 64,
                page_count=41,
                chunk_count=80,
                quality_tier="ocr_auto",
                indexed_at="2026-12-06T00:00:00Z",
            ),
        ]
    )

    assert repo.get_category_counts() == {"education": 1, "regulations": 1}
    assert len(repo.list_documents(category="education")) == 1
    assert len(repo.list_documents(search="انضباطی")) == 1

    repo.log_query(
        request_id="req-1234",
        status="answered",
        category_filter="education",
        model_used="particle-ai/particle-1:free",
        retrieval_mode="hybrid",
        candidate_count=12,
        citation_count=2,
        top_rerank_score=0.88,
        latency_ms=420.5,
        pipeline_trace=[{"step_name": "retrieval", "duration_ms": 12.3, "details": {}}],
    )
    fb_id = repo.save_feedback(request_id="req-1234", rating="helpful", comment="خیلی خوب")
    assert fb_id > 0

    stats = repo.get_stats()
    assert stats == {"documents": 2, "chunks": 90, "queries": 1, "feedback": 1}
