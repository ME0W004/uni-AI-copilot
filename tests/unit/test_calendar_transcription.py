"""Reject transcription drift and preserve physical cell provenance."""

from pathlib import Path

import pytest
from pydantic import ValidationError

from university_rag.ingestion.calendar import CalendarTranscription, load_calendar

ROOT = Path(__file__).resolve().parents[2]
TRANSCRIPT = ROOT / "knowledge_base/manifests/calendar_transcription.json"
RAW = ROOT / "knowledge_base/raw/education/academic_calendar_1405_1406.pdf"


def test_real_calendar_has_complete_located_grid_and_footnote() -> None:
    calendar = load_calendar(TRANSCRIPT, RAW)
    assert [len(page.rows) for page in calendar.pages] == [22, 22, 11]
    assert all(len(row.cells) == 7 for page in calendar.pages for row in page.rows)
    assert calendar.pages[2].footnote is not None
    assert len(calendar.to_chunks()) == 384  # 383 dated cells plus the source footnote.
    assert all(chunk.bbox is not None for chunk in calendar.to_chunks())


def test_dates_stay_attached_to_their_events() -> None:
    calendar = load_calendar(TRANSCRIPT, RAW)
    first = calendar.pages[0]
    assert first.rows[3].cells[0].date == "۰۷/۰۴"
    assert "حذف و اضافه" in " ".join(first.rows[3].cells[0].events)
    assert first.rows[20].cells[4].date == "۱۱/۰۷"
    assert "پایان امتحانات" in " ".join(first.rows[20].cells[4].events)
    assert calendar.pages[1].rows[21].cells[4].date == "۰۴/۱۶"


def test_hash_drift_blocks_reuse(tmp_path: Path) -> None:
    other = tmp_path / "source.pdf"
    other.write_bytes(b"not the approved source")
    with pytest.raises(ValueError, match="hash"):
        load_calendar(TRANSCRIPT, other)


def test_bad_grid_cannot_be_accepted() -> None:
    calendar = load_calendar(TRANSCRIPT, RAW)
    data = calendar.model_dump()
    data["pages"][0]["rows"][0]["cells"].pop()
    with pytest.raises(ValidationError):
        CalendarTranscription.model_validate(data)


def test_chunks_are_exact_spans_of_reviewed_pages() -> None:
    calendar = load_calendar(TRANSCRIPT, RAW)
    pages = {p.page_number: p.text for p in calendar.to_pages()}
    chunks = calendar.to_chunks()
    assert chunks == calendar.to_chunks()
    assert all(c.original_text == pages[c.page_number][c.start : c.end] for c in chunks)
    assert all(c.extraction_method == "manual_transcription" for c in chunks)


def test_edited_transcription_changes_chunk_identity() -> None:
    calendar = load_calendar(TRANSCRIPT, RAW)
    before = calendar.to_chunks()
    calendar.pages[0].rows[0].cells[0].events.append("test-only change")
    after = calendar.to_chunks()
    assert before[0].chunk_id != after[0].chunk_id


def test_geometry_outside_page_is_rejected() -> None:
    data = load_calendar(TRANSCRIPT, RAW).model_dump()
    data["pages"][0]["rows"][0]["cells"][0]["bbox"] = (0, 0, 1000, 1000)
    with pytest.raises(ValidationError):
        CalendarTranscription.model_validate(data)
