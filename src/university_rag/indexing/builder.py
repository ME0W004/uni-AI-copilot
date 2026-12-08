"""Unified offline/CLI corpus indexer building persistent BM25, Qdrant, and SQLite state."""

import hashlib
import json
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from university_rag.core.config import Settings
from university_rag.domain.schemas import AccessLevel, DocumentRecord, DocumentSection, SourceRecord
from university_rag.ingestion.calendar import load_calendar
from university_rag.ingestion.page_correction import apply_correction
from university_rag.ingestion.pipeline import (
    Chunk,
    ExtractedPage,
    QualityTier,
    chunk_page_structured,
    extract_source_cached,
    normalize,
    page_quality_score,
    verified_tessdata,
    write_artifact,
)
from university_rag.retrieval.hybrid import Embedder
from university_rag.retrieval.lexical import LexicalIndex, Passage
from university_rag.storage.qdrant import PersistentQdrantStore
from university_rag.storage.sqlite import AppRepository, IndexedDocumentRow


@dataclass(frozen=True)
class IndexBuildSummary:
    """Summary of an indexing run across all approved public sources."""

    documents_total: int
    documents_indexed: int
    pages_indexed: int
    pages_quarantined: int
    chunks_indexed: int
    dense_indexed: int
    report_path: Path


def _curated_v2_dir(root: Path) -> Path:
    return root / "knowledge_base" / "curated" / "v2"


class CorpusIndexer:
    """Process public SourceRecords into DocumentRecords, BM25, Qdrant, and SQLite."""

    def __init__(self, root: Path, settings: Settings) -> None:
        self.root = root.resolve()
        self.settings = settings
        self.storage_dir = settings.resolved_storage_dir
        self.index_dir = self.storage_dir / "index"
        self.ocr_cache_dir = self.storage_dir / "ocr_cache"

    def _load_sources(self) -> list[SourceRecord]:
        manifest_path = self.root / "knowledge_base" / "manifests" / "source_manifest.json"
        raw_items = json.loads(manifest_path.read_text(encoding="utf-8"))
        return [SourceRecord.model_validate(item) for item in raw_items]

    def _extract_document(
        self,
        source: SourceRecord,
        *,
        tessdata: Path | None,
    ) -> tuple[list[ExtractedPage], list[Chunk], list[dict[str, Any]], QualityTier]:
        manifests = self.root / "knowledge_base" / "manifests"
        raw_root = self.root / "knowledge_base" / "raw"

        # Reuse verified manual transcriptions bound to the exact source SHA-256.
        if source.document_id == "DOC-EDU-001":
            calendar_path = manifests / "calendar_transcription.json"
            if calendar_path.exists():
                calendar = load_calendar(calendar_path, raw_root / source.local_path)
                if calendar.source.sha256 == source.sha256:
                    calendar_pages = calendar.to_pages()
                    norm_title = normalize(source.title)
                    calendar_chunks = [
                        c.model_copy(
                            update={
                                "quality_tier": "verified",
                                "section_heading": "تقویم آموزشی",
                                "search_text": f"{norm_title} | تقویم آموزشی | {c.normalized_text}",
                            }
                        )
                        for c in calendar.to_chunks()
                    ]
                    return calendar_pages, calendar_chunks, [], "verified"

        # Reuse prior v1 curated OCR pages when source SHA-256 matches and OCR is requested.
        pages: list[ExtractedPage] | None = None
        if tessdata is not None:
            for scope in ("education-v1", "student-v1"):
                prior = (
                    self.root / "knowledge_base" / "curated" / scope / f"{source.document_id}.json"
                )
                if prior.exists():
                    prior_data = json.loads(prior.read_text(encoding="utf-8"))
                    if prior_data.get("source", {}).get("sha256") == source.sha256 and isinstance(
                        prior_data.get("pages"), list
                    ):
                        pages = [ExtractedPage.model_validate(p) for p in prior_data["pages"]]
                        break

        if pages is None:
            pages = extract_source_cached(
                raw_root,
                source.local_path,
                source.sha256,
                source.source_type,
                tessdata=tessdata,
                cache_dir=self.ocr_cache_dir,
            )

        doc_tier_override: QualityTier | None = None
        if source.document_id == "DOC-EDU-004":
            corr_path = manifests / "clearance_page1_transcription.json"
            if corr_path.exists():
                correction = json.loads(corr_path.read_text(encoding="utf-8"))
                if correction.get("source_sha256") == source.sha256:
                    pages = apply_correction(
                        pages,
                        correction,
                        document_id=source.document_id,
                        source_hash=source.sha256,
                    )
                    doc_tier_override = "verified"

        chunks: list[Chunk] = []
        quarantined_pages: list[dict[str, Any]] = []
        used_ocr = False
        for page in pages:
            score, issues = page_quality_score(page.text)
            is_bad = "empty_page" in issues or "low_meaningful_text" in issues or score < 0.45
            if is_bad:
                quarantined_pages.append(
                    {
                        "page_number": page.page_number,
                        "quality_score": score,
                        "issues": issues,
                    }
                )
                continue
            tier: QualityTier = (
                doc_tier_override
                if doc_tier_override is not None
                else ("ocr_auto" if page.extraction_method == "ocr" else "native")
            )
            if tier == "ocr_auto":
                used_ocr = True
            page_chunks = chunk_page_structured(
                source.document_id,
                source.sha256,
                page.page_number,
                page.text,
                title=source.title,
                extraction_method=page.extraction_method,
                quality_tier=tier,
            )
            chunks.extend(page_chunks)

        doc_tier: QualityTier = (
            doc_tier_override
            if doc_tier_override is not None
            else ("ocr_auto" if used_ocr else "native")
        )
        return pages, chunks, quarantined_pages, doc_tier

    def build(
        self,
        *,
        use_ocr: bool = True,
        embedder: Embedder | None = None,
        skip_dense: bool = False,
        only_doc_ids: set[str] | None = None,
        on_progress: Callable[[str], None] | None = None,
    ) -> IndexBuildSummary:
        """Extract, chunk, persist SQLite + BM25 + Qdrant, and write curated DocumentRecords."""
        tessdata = verified_tessdata(self.root) if use_ocr else None
        sources = self._load_sources()

        passages: list[Passage] = []
        chunks_meta: dict[str, dict[str, Any]] = {}
        doc_rows: list[IndexedDocumentRow] = []
        report_docs: list[dict[str, Any]] = []

        curated_dir = _curated_v2_dir(self.root)
        curated_dir.mkdir(parents=True, exist_ok=True)
        self.index_dir.mkdir(parents=True, exist_ok=True)

        total_pages_indexed = 0
        total_pages_quarantined = 0
        now_iso = datetime.now(UTC).isoformat()

        for source in sources:
            if only_doc_ids is not None and source.document_id not in only_doc_ids:
                continue
            if source.access_level != AccessLevel.PUBLIC:
                report_docs.append(
                    {
                        "document_id": source.document_id,
                        "status": "skipped_non_public",
                    }
                )
                continue

            if on_progress is not None:
                on_progress(f"Extracting {source.document_id} ({source.source_type})...")
            pages, chunks, quarantined_pages, doc_tier = self._extract_document(
                source, tessdata=tessdata
            )
            readable_page_count = max(0, len(pages) - len(quarantined_pages))
            total_pages_indexed += readable_page_count
            total_pages_quarantined += len(quarantined_pages)

            # Build canonical DocumentRecord for curated/v2 persistence.
            full_norm = "\n\n".join(
                normalize(p.text)
                for p in pages
                if not any(q["page_number"] == p.page_number for q in quarantined_pages)
            ).strip()
            sections = [
                DocumentSection(
                    heading=chunk.section_heading or source.title,
                    content=chunk.normalized_text,
                    page_start=chunk.page_number,
                    page_end=chunk.page_number,
                )
                for chunk in chunks
            ]
            doc_record = DocumentRecord(
                document_id=source.document_id,
                source_id=source.source_id,
                title=normalize(source.title),
                category=source.category,
                normalized_content=full_norm,
                sections=sections,
                char_count=len(full_norm),
                word_count=len(full_norm.split()) if full_norm else 0,
                language=source.language,
                processed_at=datetime.now(UTC),
                content_hash=hashlib.sha256(full_norm.encode("utf-8")).hexdigest(),
                metadata={
                    "source_sha256": source.sha256,
                    "quality_tier": doc_tier,
                    "quarantined_pages": quarantined_pages,
                    "chunk_count": len(chunks),
                },
            )
            curated_payload = {
                "document": doc_record.model_dump(mode="json"),
                "chunks": [c.model_dump(mode="json") for c in chunks],
            }
            write_artifact(
                curated_dir / f"{source.document_id}.json",
                json.dumps(curated_payload, ensure_ascii=False, indent=2) + "\n",
            )

            for chunk in chunks:
                passage_text = chunk.search_text or chunk.normalized_text
                passages.append(
                    Passage(
                        id=chunk.chunk_id,
                        text=passage_text,
                        category=source.category,
                        version=source.version,
                    )
                )
                chunks_meta[chunk.chunk_id] = {
                    "chunk_id": chunk.chunk_id,
                    "document_id": source.document_id,
                    "source_sha256": source.sha256,
                    "source_url": source.source_url,
                    "document_version": source.version,
                    "title": source.title,
                    "category": source.category,
                    "access_level": source.access_level.value,
                    "page": chunk.page_number,
                    "excerpt": chunk.original_text,
                    "method": chunk.extraction_method,
                    "section_heading": chunk.section_heading,
                    "quality_tier": chunk.quality_tier,
                }

            doc_rows.append(
                IndexedDocumentRow(
                    document_id=source.document_id,
                    source_id=source.source_id,
                    title=source.title,
                    category=source.category,
                    source_type=source.source_type,
                    source_url=source.source_url,
                    version=source.version,
                    sha256=source.sha256,
                    page_count=len(pages),
                    chunk_count=len(chunks),
                    quality_tier=doc_tier if chunks else "quarantined",
                    indexed_at=now_iso,
                )
            )
            report_docs.append(
                {
                    "document_id": source.document_id,
                    "category": source.category,
                    "source_type": source.source_type,
                    "pages_total": len(pages),
                    "pages_indexed": readable_page_count,
                    "pages_quarantined": len(quarantined_pages),
                    "chunks": len(chunks),
                    "quality_tier": doc_tier if chunks else "quarantined",
                    "quarantined_details": quarantined_pages,
                }
            )

        # Persist BM25 inverted index and chunk metadata.
        LexicalIndex(passages).save(self.index_dir / "bm25_index.json")
        write_artifact(
            self.index_dir / "chunks_meta.json",
            json.dumps(chunks_meta, ensure_ascii=False),
        )

        # Persist document catalog in SQLite.
        repo = AppRepository(self.settings.resolved_sqlite_path)
        repo.replace_documents(doc_rows)

        # Persist Qdrant vector embeddings when dense indexing is enabled.
        dense_count = 0
        if not skip_dense and embedder is not None and passages:
            qdrant_store = PersistentQdrantStore(
                embedder=embedder,
                collection_name=self.settings.QDRANT_COLLECTION_NAME,
                path=None if self.settings.QDRANT_URL else self.settings.resolved_qdrant_path,
                url=self.settings.QDRANT_URL,
                api_key=self.settings.QDRANT_API_KEY,
            )
            try:
                dense_count = qdrant_store.upsert_passages(
                    passages, chunks_meta, batch_size=64, recreate=True
                )
            finally:
                qdrant_store.close()

        report = {
            "built_at": now_iso,
            "ocr_enabled": use_ocr,
            "documents_total": len(report_docs),
            "documents_indexed": sum(1 for row in doc_rows if row.chunk_count > 0),
            "pages_indexed": total_pages_indexed,
            "pages_quarantined": total_pages_quarantined,
            "chunks_indexed": len(passages),
            "dense_indexed": dense_count,
            "documents": report_docs,
        }
        report_path = self.index_dir / "index_report.json"
        write_artifact(report_path, json.dumps(report, ensure_ascii=False, indent=2) + "\n")

        return IndexBuildSummary(
            documents_total=len(report_docs),
            documents_indexed=sum(1 for row in doc_rows if row.chunk_count > 0),
            pages_indexed=total_pages_indexed,
            pages_quarantined=total_pages_quarantined,
            chunks_indexed=len(passages),
            dense_indexed=dense_count,
            report_path=report_path,
        )
