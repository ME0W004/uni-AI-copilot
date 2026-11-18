"""Apply a page transcription only to its matching source revision."""

from typing import Any

from university_rag.ingestion.pipeline import ExtractedPage


def apply_correction(
    pages: list[ExtractedPage], correction: dict[str, Any], *, document_id: str, source_hash: str
) -> list[ExtractedPage]:
    """Return corrected pages while leaving the original extraction untouched."""
    if (
        correction.get("document_id") != document_id
        or correction.get("source_sha256") != source_hash
    ):
        raise ValueError("correction source mismatch")
    number = correction.get("page")
    text = correction.get("text")
    if type(number) is not int or not isinstance(text, str) or not text.strip():
        raise ValueError("invalid correction")
    if sum(page.page_number == number for page in pages) != 1:
        raise ValueError("correction page mismatch")
    return [
        ExtractedPage(
            page_number=page.page_number, text=text, extraction_method="manual_transcription"
        )
        if page.page_number == number
        else page
        for page in pages
    ]
