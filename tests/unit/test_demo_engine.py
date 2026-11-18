"""Unit tests for the demonstration engine and Persian text normalization."""

from university_rag.demo.engine import DemoEngine, normalize_persian_text
from university_rag.domain.schemas import QueryRequest


def test_normalize_persian_text() -> None:
    """Verify Arabic character mapping and ZWNJ standardization."""
    # Arabic Yeh and Kaf
    raw = "دانشكده فني و مهندسي"
    normalized = normalize_persian_text(raw)
    assert normalized == "دانشکده فنی و مهندسی"

    # ZWNJ insertion for verbal prefixes
    raw_verbs = "می رود و نمی داند"
    norm_verbs = normalize_persian_text(raw_verbs)
    assert norm_verbs == "می‌رود و نمی‌داند"

    # Extra whitespaces collapsed
    raw_spaces = "  دانشگاه    شهید   مدنی  "
    norm_spaces = normalize_persian_text(raw_spaces)
    assert norm_spaces == "دانشگاه شهید مدنی"


def test_demo_engine_initialization() -> None:
    """Verify DemoEngine loads 43 authentic documents."""
    engine = DemoEngine()
    stats = engine.get_stats()
    assert stats["total_documents"] == 43
    assert stats["verified_sha256_percentage"] is None
    assert stats["hallucination_rate"] is None
    assert "regulations" in stats["categories"]


def test_demo_engine_golden_scenarios() -> None:
    """Verify golden scenarios return valid citations and proper telemetry."""
    engine = DemoEngine()
    scenarios = engine.get_scenarios()
    assert len(scenarios) >= 5

    # Test Calendar Scenario
    req = QueryRequest(
        query="تقویم آموزشی و مهلت انتخاب واحد و حذف و اضافه نیمسال تحصیلی در دانشگاه چگونه است؟"
    )
    res = engine.process_query(req)
    assert res.abstention is False
    assert res.confidence is None
    assert len(res.citations) >= 1
    assert res.citations[0].document_id == "DOC-EDU-001"
    assert len(res.pipeline_trace) == 1


def test_demo_engine_hallucination_abstention() -> None:
    """Verify strict graceful abstention when asked an unfounded question."""
    engine = DemoEngine()
    req = QueryRequest(
        query="آیا دانشگاه شهید مدنی وام بلاعوض ۱۰ میلیونی خرید لپ‌تاپ به همه دانشجویان می‌دهد؟"
    )
    res = engine.process_query(req)
    assert res.abstention is True
    assert res.confidence is None
    assert len(res.citations) == 0
    assert res.response_mode == "metadata_search"


def test_demo_engine_document_filtering() -> None:
    """Verify catalog search and filtering."""
    engine = DemoEngine()
    reg_docs = engine.get_documents(category="regulations")
    assert len(reg_docs) == 10

    search_docs = engine.get_documents(search="انضباطی")
    assert len(search_docs) >= 2
