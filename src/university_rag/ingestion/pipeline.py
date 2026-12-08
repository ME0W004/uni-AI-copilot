"""Local extraction with source integrity checks, OCR cache, and structured Persian chunking."""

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

QualityTier = Literal["verified", "native", "ocr_auto"]

_DIACRITICS_RE = re.compile(r"[\u064b-\u065f\u0670\u06d6-\u06ed]")
_HEADING_LINE_RE = re.compile(
    r"^(?:فصل|بخش|ماده|تبصره|بند)\s+[^\n]{1,100}$|"
    r"^(?:[۰-۹0-9]{1,3}[\.\-\)]\s+[^\n]{3,80})$"
)
_PERSIAN_OR_LATIN_CHAR_RE = re.compile(r"[\u0600-\u06ffA-Za-z0-9۰-۹]")
_DIGIT_TRANSLATION = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")
_CHAR_TRANSLATION = str.maketrans(
    {
        "ي": "ی",
        "ى": "ی",
        "ك": "ک",
        "ة": "ه",
        "أ": "ا",
        "إ": "ا",
        "ؤ": "و",
        "٠": "۰",
        "١": "۱",
        "٢": "۲",
        "٣": "۳",
        "٤": "۴",
        "٥": "۵",
        "٦": "۶",
        "٧": "۷",
        "٨": "۸",
        "٩": "۹",
    }
)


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
    section_heading: str | None = None
    quality_tier: QualityTier = "native"
    search_text: str = ""


def write_artifact(path: Path, serialized: str) -> str:
    """Write UTF-8 bytes and return the digest of the bytes actually written."""
    payload = serialized.encode("utf-8")
    path.parent.mkdir(parents=True, exist_ok=True)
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
    """Normalize Persian/Arabic text while preserving Persian digits and ZWNJ."""
    text = unicodedata.normalize("NFKC", text)
    text = _DIACRITICS_RE.sub("", text)
    text = text.translate(_CHAR_TRANSLATION)
    return re.sub(r"[ \t]+", " ", text.replace("ـ", "")).strip()


def normalize_digits_ascii(text: str) -> str:
    """Convert Persian and Arabic-Indic digits to ASCII digits for search matching."""
    return normalize(text).translate(_DIGIT_TRANSLATION)


def page_quality_score(text: str) -> tuple[float, list[str]]:
    """Score extracted page readability and return conservative quality flags."""
    stripped = text.strip()
    if not stripped:
        return 0.0, ["empty_page"]
    issues: list[str] = []
    if "\ufffd" in stripped or "\x00" in stripped:
        issues.append("encoding_damage")
    non_ws = re.sub(r"\s+", "", stripped)
    if not non_ws:
        return 0.0, ["empty_page"]
    meaningful = _PERSIAN_OR_LATIN_CHAR_RE.findall(non_ws)
    ratio = len(meaningful) / len(non_ws)
    if len(meaningful) < 25:
        issues.append("low_meaningful_text")
    if ratio < 0.45:
        issues.append("low_alpha_ratio")
    score = ratio
    if len(meaningful) < 25:
        score = min(score, len(meaningful) / 50.0)
    if "\ufffd" in stripped or "\x00" in stripped:
        score *= 0.5
    return round(score, 4), issues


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


def _detect_heading(block_text: str) -> str | None:
    """Detect whether a block begins with a Persian section/clause heading."""
    for raw_line in block_text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        if _HEADING_LINE_RE.match(line):
            return normalize(line)[:120]
        if line.startswith("#"):
            cleaned = line.lstrip("#").strip()
            if cleaned:
                return normalize(cleaned)[:120]
        break
    return None


def chunk_page_structured(
    document_id: str,
    source_hash: str,
    page: int | None,
    text: str,
    *,
    title: str = "",
    extraction_method: Literal["native", "ocr", "manual_transcription"] = "native",
    quality_tier: QualityTier = "native",
    target_chars: int = 800,
    max_chars: int = 1000,
    overlap_chars: int = 150,
) -> list[Chunk]:
    """Chunk text with active section-heading tracking, controlled overlap, and exact offsets."""
    if not text.strip():
        return []

    boundaries = [
        m.start() for m in re.finditer(r"\n(?=(?:فصل|بخش|ماده|تبصره|بند)\s|#|\s*\n)", text)
    ]
    boundaries = sorted({0, *boundaries, len(text)})

    raw_blocks: list[tuple[int, int, str | None]] = []
    active_heading: str | None = None
    for left, right in zip(boundaries, boundaries[1:], strict=False):
        segment = text[left:right]
        if not segment.strip():
            continue
        detected = _detect_heading(segment)
        if detected:
            active_heading = detected
        raw_blocks.append((left, right, active_heading))

    if not raw_blocks:
        return []

    # Merge small adjacent blocks under the same heading up to target_chars.
    merged: list[tuple[int, int, str | None]] = []
    for start, end, heading in raw_blocks:
        if merged and merged[-1][2] == heading and (end - merged[-1][0]) <= target_chars:
            prev_start, _, prev_heading = merged[-1]
            merged[-1] = (prev_start, end, prev_heading)
        else:
            merged.append((start, end, heading))

    # Split oversized blocks with overlap on whitespace/sentence boundaries.
    spans: list[tuple[int, int, str | None]] = []
    for start, end, heading in merged:
        if end - start <= max_chars:
            spans.append((start, end, heading))
            continue
        cursor = start
        while cursor < end:
            if end - cursor <= max_chars:
                spans.append((cursor, end, heading))
                break
            min_cut = cursor + max(200, target_chars // 2)
            max_cut = min(end, cursor + max_chars)
            cut = text.rfind("\n", min_cut, max_cut)
            if cut < min_cut:
                cut = text.rfind("۔", min_cut, max_cut)
            if cut < min_cut:
                cut = text.rfind(".", min_cut, max_cut)
            if cut < min_cut:
                cut = text.rfind(" ", min_cut, max_cut)
            if cut < min_cut:
                cut = max_cut
            spans.append((cursor, cut, heading))
            next_cursor = max(cursor + 1, cut - overlap_chars)
            # Align overlap start forward to whitespace so we don't cut mid-word.
            if next_cursor < cut:
                ws = text.find(" ", next_cursor, cut)
                if ws != -1 and ws + 1 < cut:
                    next_cursor = ws + 1
            cursor = next_cursor

    chunks: list[Chunk] = []
    norm_title = normalize(title)
    for start, end, heading in spans:
        original = text[start:end]
        if not original.strip():
            continue
        norm_text = normalize(original)
        search_parts = [part for part in (norm_title, heading, norm_text) if part]
        search_text = " | ".join(search_parts)
        key = f"{document_id}:{source_hash}:{page}:{start}:{end}:{extraction_method}:v2"
        chunks.append(
            Chunk(
                chunk_id=hashlib.sha256(key.encode("utf-8")).hexdigest(),
                document_id=document_id,
                source_hash=source_hash,
                page_number=page,
                start=start,
                end=end,
                original_text=original,
                normalized_text=norm_text,
                extraction_method=extraction_method,
                section_heading=heading,
                quality_tier=quality_tier,
                search_text=search_text,
            )
        )
    return chunks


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
            lines = []
            for node in main.find_all(["h1", "h2", "h3", "h4", "p", "li", "tr"], recursive=True):
                if node.name == "tr":
                    cells = [c.get_text(" ", strip=True) for c in node.find_all(["th", "td"])]
                    row_text = " | ".join(c for c in cells if c)
                    if row_text:
                        lines.append(row_text)
                elif node.name in {"h1", "h2", "h3", "h4"}:
                    heading = node.get_text(" ", strip=True)
                    if heading:
                        lines.append(f"## {heading}")
                else:
                    # Avoid duplicating text nested inside table rows, headings, or list items.
                    if node.find_parent("tr") is not None:
                        continue
                    if (
                        node.name == "p"
                        and node.find_parent(["li", "h1", "h2", "h3", "h4"]) is not None
                    ):
                        continue
                    text_val = node.get_text(" ", strip=True)
                    if text_val:
                        lines.append(text_val)
            extracted_html = "\n".join(lines) if lines else main.get_text("\n", strip=True)
            return [ExtractedPage(page_number=None, text=extracted_html)]
    except Exception as exc:
        raise ValueError(f"extract failed: {type(exc).__name__}") from exc
    raise ValueError("unsupported source format")


def extract_source_cached(
    root: Path,
    local_path: str,
    digest: str,
    source_type: str,
    *,
    tessdata: Path | None = None,
    cache_dir: Path | None = None,
) -> list[ExtractedPage]:
    """Extract a source with disk caching keyed by source SHA-256 and OCR mode."""
    ocr_enabled = tessdata is not None
    cache_file: Path | None = None
    if cache_dir is not None:
        cache_dir.mkdir(parents=True, exist_ok=True)
        suffix = "ocr" if ocr_enabled else "native"
        cache_file = cache_dir / f"{digest}_{suffix}.json"
        if cache_file.exists():
            cached = json.loads(cache_file.read_text(encoding="utf-8"))
            if cached.get("sha256") == digest and isinstance(cached.get("pages"), list):
                return [ExtractedPage.model_validate(item) for item in cached["pages"]]

    pages = extract_source(root, local_path, digest, source_type, tessdata=tessdata)
    if cache_file is not None:
        payload = {
            "sha256": digest,
            "ocr": ocr_enabled,
            "pages": [page.model_dump() for page in pages],
        }
        cache_file.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
    return pages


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
