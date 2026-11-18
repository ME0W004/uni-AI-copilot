"""The demonstration must never masquerade as evaluated retrieval."""

from university_rag.demo.engine import DemoEngine
from university_rag.domain.schemas import QueryRequest


def test_demo_has_no_unmeasured_metrics() -> None:
    stats = DemoEngine().get_stats()
    assert stats["hallucination_rate"] is None
    assert stats["verified_sha256_percentage"] is None


def test_prepared_answer_is_labelled_without_fake_telemetry() -> None:
    engine = DemoEngine()
    result = engine.process_query(QueryRequest(query=engine.get_scenarios()[0]["query"]))
    assert result.response_mode == "prepared_demo"
    assert result.confidence is None
    assert "نمایشی" in result.answer
    assert {step.step_name for step in result.pipeline_trace} == {"prepared_lookup"}
    assert all(c.page_number is None and c.confidence_score is None for c in result.citations)


def test_catalog_results_are_not_document_evidence() -> None:
    result = DemoEngine().process_query(QueryRequest(query="دانشگاه"))
    assert result.response_mode == "metadata_search"
    assert result.citations == []
    assert result.abstention is True


def test_category_filter_cannot_return_other_categories() -> None:
    engine = DemoEngine()
    result = engine.process_query(
        QueryRequest(query=engine.get_scenarios()[0]["query"], category_filter="research")
    )
    assert result.response_mode == "metadata_search"
