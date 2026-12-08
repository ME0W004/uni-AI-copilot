"""Register a new public institutional document in source_manifest.json and rebuild indexes."""

import argparse
import hashlib
import json
import mimetypes
import shutil
from datetime import UTC, datetime
from pathlib import Path

from university_rag.core.config import get_settings
from university_rag.domain.schemas import AccessLevel, AcquisitionStatus, SourceRecord
from university_rag.indexing.builder import CorpusIndexer
from university_rag.retrieval.embeddings import FastEmbedder


def main() -> None:
    """Validate, copy into knowledge_base/raw/<category>/, register, and index a public file."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--file", required=True, type=Path, help="Path to PDF, DOCX, or HTML file")
    parser.add_argument("--document-id", required=True, help="Canonical ID, e.g. DOC-EDU-006")
    parser.add_argument("--source-id", required=True, help="Source ID, e.g. SRC-EDU-006")
    parser.add_argument("--title", required=True, help="Official Persian title of the document")
    parser.add_argument("--category", required=True, help="Taxonomy category (e.g. education)")
    parser.add_argument("--source-url", required=True, help="Official institutional URL")
    parser.add_argument("--version", default=None, help="Optional document version or circular ID")
    parser.add_argument("--ocr", action="store_true", help="Enable local OCR during indexing")
    parser.add_argument("--skip-dense", action="store_true", help="Skip Qdrant embedding step")
    args = parser.parse_args()

    src_file = args.file.resolve()
    if not src_file.is_file():
        raise FileNotFoundError(f"Source file not found: {src_file}")
    ext = src_file.suffix.lower().lstrip(".")
    if ext not in {"pdf", "docx", "html", "htm"}:
        raise ValueError(f"Unsupported file extension: {ext}")
    source_type = "html" if ext == "htm" else ext

    root = Path(__file__).resolve().parent.parent
    raw_dir = root / "knowledge_base" / "raw" / args.category
    raw_dir.mkdir(parents=True, exist_ok=True)
    dest_file = (raw_dir / src_file.name).resolve()
    if not dest_file.is_relative_to((root / "knowledge_base" / "raw").resolve()):
        raise ValueError("Destination path escapes raw root")
    if src_file != dest_file:
        shutil.copy2(src_file, dest_file)

    digest = hashlib.sha256(dest_file.read_bytes()).hexdigest()
    mime, _ = mimetypes.guess_type(dest_file.name)
    record = SourceRecord(
        source_id=args.source_id,
        document_id=args.document_id,
        title=args.title,
        category=args.category,
        source_type=source_type,
        source_url=args.source_url,
        local_path=f"{args.category}/{dest_file.name}",
        language="fa",
        mime_type=mime or "application/octet-stream",
        retrieved_at=datetime.now(UTC),
        version=args.version,
        access_level=AccessLevel.PUBLIC,
        acquisition_status=AcquisitionStatus.ACQUIRED,
        sha256=digest,
    )

    manifest_path = root / "knowledge_base" / "manifests" / "source_manifest.json"
    items = json.loads(manifest_path.read_text(encoding="utf-8"))
    filtered = [item for item in items if item.get("document_id") != record.document_id]
    filtered.append(record.model_dump(mode="json"))
    manifest_path.write_text(
        json.dumps(filtered, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    settings = get_settings()
    embedder = None
    if not args.skip_dense and settings.EMBEDDING_PROVIDER == "fastembed":
        embedder = FastEmbedder(
            model_name=settings.EMBEDDING_MODEL,
            cache_dir=settings.resolved_model_cache_dir,
        )
    summary = CorpusIndexer(root, settings).build(
        use_ocr=args.ocr,
        embedder=embedder,
        skip_dense=args.skip_dense,
    )
    print(
        f"Registered {record.document_id} ({digest[:12]}...) and indexed "
        f"{summary.chunks_indexed} total chunks."
    )


if __name__ == "__main__":
    main()
