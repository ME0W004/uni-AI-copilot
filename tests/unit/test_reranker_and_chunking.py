"""Unit tests for structure-aware chunking, page quality scoring, and reranker."""

from pathlib import Path

from university_rag.ingestion.pipeline import chunk_page_structured, page_quality_score
from university_rag.retrieval.hybrid import ProductionRetriever
from university_rag.retrieval.lexical import LexicalIndex, Match, Passage
from university_rag.retrieval.reranker import NoOpReranker, _sigmoid


def test_page_quality_score_flags_blank_and_garbled_pages() -> None:
    score_empty, issues_empty = page_quality_score("   \n  ")
    assert score_empty == 0.0
    assert "empty_page" in issues_empty

    score_junk, issues_junk = page_quality_score("!!!@@@###$$$%%%^^^&&&***((()))")
    assert score_junk < 0.45
    assert "low_alpha_ratio" in issues_junk

    score_ok, issues_ok = page_quality_score(
        "ماده ۱: کلیه دانشجویان موظف به رعایت تقویم آموزشی مصوب دانشگاه هستند."
    )
    assert score_ok > 0.8
    assert issues_ok == []


def test_structured_chunking_preserves_headings_overlap_and_exact_offsets() -> None:
    text = (
        "فصل اول: کلیات ثبت‌نام\n"
        + ("دانشجویان باید در بازه تعیین‌شده نسبت به انتخاب واحد اقدام کنند. " * 22)
        + "\nماده ۲: حذف و اضافه\n"
        + "حذف و اضافه در هفته دوم نیمسال بصورت اینترنتی انجام می‌شود."
    )
    chunks = chunk_page_structured(
        "DOC-TEST-1",
        "h" * 64,
        1,
        text,
        title="راهنمای آموزش",
        target_chars=500,
        max_chars=700,
        overlap_chars=120,
    )
    assert len(chunks) >= 2
    assert all(text[c.start : c.end] == c.original_text for c in chunks)
    assert chunks[0].section_heading == "فصل اول: کلیات ثبت‌نام"
    assert chunks[-1].section_heading == "ماده ۲: حذف و اضافه"
    assert "راهنمای آموزش" in chunks[0].search_text


def test_lexical_index_save_load_and_digit_normalization(tmp_path: Path) -> None:
    passages = [
        Passage("p1", "حذف و اضافه ۱۴۰۵ بصورت اینترنتی", "education"),
        Passage("p2", "آیین نامه انضباطی", "regulations"),
    ]
    index_path = tmp_path / "bm25.json"
    LexicalIndex(passages).save(index_path)
    loaded = LexicalIndex.load(index_path)

    # ASCII digits in query match Persian digits in corpus
    matches = loaded.search("حذف و اضافه 1405", 5)
    assert [m.passage.id for m in matches] == ["p1"]


def test_sigmoid_calibration_and_production_retriever() -> None:
    assert 0.49 < _sigmoid(0.0) < 0.51
    assert _sigmoid(10.0) > 0.99
    assert _sigmoid(-10.0) < 0.01

    class FakeReranker:
        active = True

        def rerank(self, query: str, candidates: list[Match], top_k: int) -> list[Match]:
            return sorted(
                [Match(m.passage, 0.91 if "معتبر" in m.passage.text else 0.12) for m in candidates],
                key=lambda item: -item.score,
            )[:top_k]

    p1 = Passage("id1", "متن ساده", "education")
    p2 = Passage("id2", "متن معتبر دانشگاه", "education")
    retriever = ProductionRetriever(
        lexical=LexicalIndex([p1, p2]),
        chunks_meta={
            "id1": {
                "document_id": "D1",
                "title": "T1",
                "source_url": "u",
                "document_version": "1",
                "page": 1,
                "excerpt": "متن ساده",
                "method": "native",
            },
            "id2": {
                "document_id": "D2",
                "title": "T2",
                "source_url": "u",
                "document_version": "1",
                "page": 1,
                "excerpt": "متن معتبر",
                "method": "native",
            },
        },
        reranker=FakeReranker(),
    )
    res = retriever.retrieve("متن", top_k=2)
    assert res.reranked is True
    assert res.matches[0].passage.id == "id2"
    assert res.top_score == 0.91
    assert NoOpReranker().rerank("q", res.matches, 1)[0].passage.id == "id2"
