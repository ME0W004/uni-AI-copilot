"""Source-bound, visually reviewed calendar tables with physical cell locations."""

import hashlib
from datetime import datetime
from pathlib import Path
from typing import Literal, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

from university_rag.domain.schemas import AccessLevel, SourceRecord
from university_rag.ingestion.pipeline import Chunk, ExtractedPage, normalize

WEEKDAYS = ("شنبه", "یکشنبه", "دوشنبه", "سه‌شنبه", "چهارشنبه", "پنجشنبه", "جمعه")
BBox = tuple[float, float, float, float]


class StrictRecord(BaseModel):
    """Reject unknown transcription fields rather than silently dropping them."""

    model_config = ConfigDict(extra="forbid")


class CalendarCell(StrictRecord):
    """Date is transcribed literally; no calendar conversion or year inference."""

    weekday: str
    date: str | None = Field(pattern=r"^[۰-۹]{2}/[۰-۹]{2}$")
    events: list[str]
    bbox: BBox
    inline_label: str | None = None


class CalendarRow(StrictRecord):
    """One physical seven-day row, ordered right to left."""

    row_number: int = Field(ge=1)
    month_label: str
    week_label: str
    cells: list[CalendarCell] = Field(min_length=7, max_length=7)

    @model_validator(mode="after")
    def check_order(self) -> Self:
        if tuple(c.weekday for c in self.cells) != WEEKDAYS:
            raise ValueError("calendar weekday order mismatch")
        if any(c.events and c.date is None for c in self.cells):
            raise ValueError("event without a source date")
        if any(
            left.bbox[0] < right.bbox[2]
            for left, right in zip(self.cells, self.cells[1:], strict=False)
        ):
            raise ValueError("calendar cells overlap or are not ordered right to left")
        return self


class Footnote(StrictRecord):
    """Document-level caveat with its own physical location."""

    text: str = Field(min_length=1)
    bbox: BBox


class CalendarPage(StrictRecord):
    """Table page, including source context and geometry in PDF points."""

    page_number: int = Field(ge=1)
    title: str
    width: float = Field(gt=0)
    height: float = Field(gt=0)
    rows: list[CalendarRow] = Field(min_length=1)
    footnote: Footnote | None

    @model_validator(mode="after")
    def check_geometry(self) -> Self:
        if [r.row_number for r in self.rows] != list(range(1, len(self.rows) + 1)):
            raise ValueError("non-contiguous source rows")
        boxes = [c.bbox for row in self.rows for c in row.cells]
        if self.footnote:
            boxes.append(self.footnote.bbox)
        for x0, y0, x1, y1 in boxes:
            if not (0 <= x0 < x1 <= self.width and 0 <= y0 < y1 <= self.height):
                raise ValueError("cell outside source page")
        return self


class CalendarTranscription(StrictRecord):
    """The reviewer certifies transcription, not institutional policy validity."""

    schema_version: Literal["1"]
    source: SourceRecord
    method: Literal["visual_cell_transcription"]
    reviewed_by: str = Field(min_length=1)
    reviewed_at: datetime
    coverage: str
    pages: list[CalendarPage] = Field(min_length=3, max_length=3)

    @model_validator(mode="after")
    def check_source(self) -> Self:
        if self.source.access_level != AccessLevel.PUBLIC:
            raise ValueError("non-public calendar")
        if [p.page_number for p in self.pages] != [1, 2, 3]:
            raise ValueError("missing or duplicate calendar pages")
        if [len(p.rows) for p in self.pages] != [22, 22, 11]:
            raise ValueError("incomplete calendar grid")
        if self.pages[2].footnote is None:
            raise ValueError("missing source footnote")
        if sum(c.date is not None for p in self.pages for r in p.rows for c in r.cells) != 383:
            raise ValueError("missing dated calendar cells")
        return self

    def to_pages(self) -> list[ExtractedPage]:
        """Flatten reviewed cells deterministically; preserve dates and row context."""
        pages, _ = self._materialize()
        return pages

    def to_chunks(self) -> list[Chunk]:
        """Return one dated cell per chunk, plus the separate source footnote."""
        _, chunks = self._materialize()
        return chunks

    def _materialize(self) -> tuple[list[ExtractedPage], list[Chunk]]:
        pages = []
        chunks = []
        for page in self.pages:
            text = page.title + "\n"
            entries: list[tuple[str, BBox]] = []
            for row in page.rows:
                for cell in row.cells:
                    if cell.date is None:
                        continue
                    value = (
                        f"ماه چاپ‌شده در جدول: {row.month_label}؛ هفته: {row.week_label}\n"
                        f"{cell.weekday} {cell.date}\n"
                        + ((cell.inline_label + "\n") if cell.inline_label else "")
                        + "\n".join(cell.events)
                    ).rstrip()
                    entries.append((value, cell.bbox))
            if page.footnote:
                entries.append((page.footnote.text, page.footnote.bbox))
            for value, bbox in entries:
                start = len(text)
                text += value + "\n"
                key = f"{self.source.sha256}:{page.page_number}:{bbox}:{value}:manual-v1"
                chunks.append(
                    Chunk(
                        chunk_id=hashlib.sha256(key.encode()).hexdigest(),
                        document_id=self.source.document_id,
                        source_hash=self.source.sha256,
                        page_number=page.page_number,
                        start=start,
                        end=start + len(value),
                        original_text=value,
                        normalized_text=normalize(value),
                        bbox=bbox,
                        extraction_method="manual_transcription",
                    )
                )
            pages.append(
                ExtractedPage(
                    page_number=page.page_number,
                    text=text,
                    extraction_method="manual_transcription",
                )
            )
        return pages, chunks


def load_calendar(path: Path, raw_path: Path) -> CalendarTranscription:
    """A transcript for another source revision must never be applied silently."""
    calendar = CalendarTranscription.model_validate_json(path.read_text(encoding="utf-8"))
    if hashlib.sha256(raw_path.read_bytes()).hexdigest() != calendar.source.sha256:
        raise ValueError("calendar source hash mismatch")
    return calendar
