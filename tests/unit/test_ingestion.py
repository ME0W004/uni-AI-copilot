"""Extraction safety tests use generic text, never invented institutional rules."""

import hashlib
from pathlib import Path

import pytest

from university_rag.ingestion.pipeline import (
    ExtractedPage,
    extract_source,
    normalize,
    quality_issues,
    split_page,
)


def test_normalization_preserves_original_numbers_and_joiners() -> None:
    assert normalize("  متن آزمايشي كد ۱۲۳ می‌رود  ") == "متن آزمایشی کد ۱۲۳ می‌رود"


def test_chunks_have_exact_offsets_and_stable_ids() -> None:
    text = "عنوان آزمایشی\n" + "متن آزمایشی ۱۲۳. " * 200
    first = split_page("id", "hash", 1, text)
    assert first == split_page("id", "hash", 1, text)
    assert len(first) > 1
    assert all(c.original_text == text[c.start : c.end] for c in first)


def test_hash_mismatch_and_path_escape_are_rejected(tmp_path: Path) -> None:
    (tmp_path / "test.html").write_text("test", encoding="utf-8")
    with pytest.raises(ValueError, match="hash"):
        extract_source(tmp_path, "test.html", "0" * 64, "html")
    with pytest.raises(ValueError, match="outside"):
        extract_source(tmp_path, "../outside.html", "0" * 64, "html")


def test_html_extracts_table_without_scripts(tmp_path: Path) -> None:
    content = (
        "<main><h1>آزمایشی</h1><table><tr><td>عدد</td><td>۱۲۳</td></tr>"
        "</table></main><script>secret</script>"
    )
    path = tmp_path / "test.html"
    path.write_text(content, encoding="utf-8")
    pages = extract_source(
        tmp_path, path.name, hashlib.sha256(path.read_bytes()).hexdigest(), "html"
    )
    assert "۱۲۳" in pages[0].text
    assert "secret" not in pages[0].text


def test_corrupt_pdf_is_not_an_empty_success(tmp_path: Path) -> None:
    path = tmp_path / "bad.pdf"
    path.write_bytes(b"not a pdf")
    with pytest.raises(ValueError, match="extract"):
        extract_source(tmp_path, path.name, hashlib.sha256(path.read_bytes()).hexdigest(), "pdf")


def test_low_text_pages_and_encoding_damage_require_review() -> None:
    assert quality_issues([]) == ["empty_document"]
    assert quality_issues([ExtractedPage(page_number=1, text="")])
    assert "page_1:ocr_verification_required" in quality_issues(
        [ExtractedPage(page_number=1, text="متن آزمایشی " * 20, extraction_method="ocr")]
    )
    assert "page_1:encoding_review_required" in quality_issues(
        [ExtractedPage(page_number=1, text="متن آزمایشی " * 20 + "\ufffd")]
    )
