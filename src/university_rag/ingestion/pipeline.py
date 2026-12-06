"""Local extraction with source integrity checks and lossless chunk locations."""

import hashlib
import json
import re
import unicodedata
from collections.abc import Callable
from io import BytesIO
from pathlib import Path
from typing import Any, Literal, cast

from bs4 import BeautifulSoup
from docx import Document
from docx.table import Table
from docx.text.paragraph import Paragraph
from pydantic import BaseModel, ConfigDict, Field


class ExtractedPage(BaseModel):
    """A physical PDF page or a logical section for unpaginated formats."""

    page_number: int | None
    text: str
    native_text: str | None = None
    extraction_method: Literal["native", "ocr", "manual_transcription"] = "native"


class Chunk(BaseModel):
    """Offsets refer to the original extraction, never to normalized text."""

    model_config = ConfigDict(extra="forbid", frozen=True)
    chunk_id: str
    document_id: str
    source_hash: str
    page_number: int | None
    start: int = Field(ge=0)
    end: int = Field(gt=0)
    original_text: str
    normalized_text: str
    bbox: tuple[float, float, float, float] | None = None
    extraction_method: Literal["native", "ocr", "manual_transcription"] = "native"


def write_artifact(path: Path, serialized: str) -> str:
    """Write UTF-8 bytes and return the digest of the bytes actually written."""
    payload = serialized.encode("utf-8")
    path.write_bytes(payload)
    return hashlib.sha256(payload).hexdigest()


def verified_tessdata(root: Path) -> Path:
    """Require both pinned OCR languages and verify every local weight before use."""
    directory = (root / "local_storage/ocr").resolve()
    records = json.loads(
        (root / "knowledge_base/manifests/ocr_model_manifest.json").read_text(encoding="utf-8")
    )
    names = set()
    for record in records:
        path = (root / record["local_path"]).resolve()
        if not path.is_relative_to(directory):
            raise ValueError("OCR weights outside configured directory")
        if hashlib.sha256(path.read_bytes()).hexdigest() != record["sha256"]:
            raise ValueError("OCR weights hash mismatch")
        names.add(path.name)
    if not {"fas.traineddata", "eng.traineddata"}.issubset(names):
        raise ValueError("OCR languages missing from verified manifest")
    return directory


def normalize(text: str) -> str:
    """Normalize search text without changing Persian digits or ZWNJ."""
    text = unicodedata.normalize("NFKC", text)
    text = text.translate(str.maketrans("يىك", "ییک"))
    return re.sub(r"[ \t]+", " ", text.replace("ـ", "")).strip()


def split_page(document_id: str, source_hash: str, page: int | None, text: str) -> list[Chunk]:
    """Split at paragraph or clause boundaries; retain exact page offsets."""
    boundaries = [m.start() for m in re.finditer(r"\n(?=(?:ماده|تبصره|فصل|بخش)\s|\s*\n)", text)]
    boundaries = sorted({0, *boundaries, len(text)})
    spans: list[tuple[int, int]] = []
    for left, right in zip(boundaries, boundaries[1:], strict=False):
        while right - left > 1200:
            end = text.rfind(" ", left + 600, left + 1200)
            if end < left + 600:
                end = left + 1200
            spans.append((left, end))
            left = end
        if right > left:
            spans.append((left, right))
    result = []
    for start, end in spans:
        original = text[start:end]
        if not original.strip():
            continue
        key = f"{document_id}:{source_hash}:{page}:{start}:{end}:v1"
        result.append(
            Chunk(
                chunk_id=hashlib.sha256(key.encode()).hexdigest(),
                document_id=document_id,
                source_hash=source_hash,
                page_number=page,
                start=start,
                end=end,
                original_text=original,
                normalized_text=normalize(original),
            )
        )
    return result


def extract_source(
    root: Path, local_path: str, digest: str, source_type: str, *, tessdata: Path | None = None
) -> list[ExtractedPage]:
    """Read only files inside raw root and reject drift, corrupt or unsupported files."""
    root = root.resolve()
    path = (root / local_path).resolve()
    if not path.is_relative_to(root):
        raise ValueError("source outside raw root")
    content = path.read_bytes()
    if hashlib.sha256(content).hexdigest() != digest:
        raise ValueError("source hash mismatch")
    try:
        if source_type == "pdf":
            import pymupdf

            # PyMuPDF exposes an untyped constructor; isolate that boundary here.
            open_pdf = cast(Callable[..., Any], pymupdf.open)
            with open_pdf(stream=content, filetype="pdf") as pdf:
                if pdf.is_encrypted:
                    raise ValueError("encrypted PDF")
                result = []
                for i, page in enumerate(pdf):
                    native = str(page.get_text())
                    if tessdata is not None and len(native.strip()) < 50:
                        textpage = page.get_textpage_ocr(
                            language="fas+eng", dpi=300, full=True, tessdata=str(tessdata)
                        )
                        result.append(
                            ExtractedPage(
                                page_number=i + 1,
                                text=page.get_text(textpage=textpage),
                                native_text=native,
                                extraction_method="ocr",
                            )
                        )
                    else:
                        result.append(ExtractedPage(page_number=i + 1, text=native))
                return result
        if source_type == "docx":
            doc = Document(BytesIO(content))
            lines = []
            for block in doc.iter_inner_content():
                if isinstance(block, Paragraph):
                    lines.append(block.text)
                elif isinstance(block, Table):
                    lines.extend(" | ".join(c.text for c in row.cells) for row in block.rows)
            return [ExtractedPage(page_number=None, text="\n".join(lines))]
        if source_type == "html":
            soup = BeautifulSoup(content, "html.parser")
            for tag in soup(["script", "style", "nav", "footer", "header"]):
                tag.decompose()
            main = soup.find("main") or soup.find("article") or soup
            return [ExtractedPage(page_number=None, text=main.get_text("\n", strip=True))]
    except Exception as exc:
        raise ValueError(f"extract failed: {type(exc).__name__}") from exc
    raise ValueError("unsupported source format")


def quality_issues(pages: list[ExtractedPage]) -> list[str]:
    """Conservative screening; passing is not a guarantee of reading-order quality."""
    issues = []
    if not pages:
        return ["empty_document"]
    for i, page in enumerate(pages, 1):
        text = page.text.strip()
        if page.extraction_method == "ocr":
            issues.append(f"page_{i}:ocr_verification_required")
        if len(text) < 50:
            issues.append(f"page_{i}:ocr_or_manual_review_required")
        if "\ufffd" in text or "\x00" in text:
            issues.append(f"page_{i}:encoding_review_required")
    return issues
