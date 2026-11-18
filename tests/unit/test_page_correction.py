"""Manual corrections remain tied to the approved original source."""

import pytest

from university_rag.ingestion.page_correction import apply_correction
from university_rag.ingestion.pipeline import ExtractedPage


def test_corrected_page_preserves_original_page_list() -> None:
    pages = [ExtractedPage(page_number=1, text="raw text")]
    correction = {"document_id": "id", "source_sha256": "abc", "page": 1, "text": "reviewed text"}
    result = apply_correction(pages, correction, document_id="id", source_hash="abc")
    assert result[0].text == "reviewed text"
    assert result[0].extraction_method == "manual_transcription"
    assert pages[0].text == "raw text"


@pytest.mark.parametrize("field,value", [("source_sha256", "different"), ("page", 2), ("text", "")])
def test_wrong_source_or_missing_page_is_rejected(field: str, value: object) -> None:
    correction: dict[str, object] = {
        "document_id": "id",
        "source_sha256": "abc",
        "page": 1,
        "text": "reviewed",
    }
    correction[field] = value
    with pytest.raises(ValueError):
        apply_correction(
            [ExtractedPage(page_number=1, text="raw")],
            correction,
            document_id="id",
            source_hash="abc",
        )
