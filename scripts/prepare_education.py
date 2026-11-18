"""Extract explicitly approved source versions locally; quarantine quality issues."""

import argparse
import hashlib
import json
import re
from pathlib import Path

from university_rag.domain.schemas import AccessLevel, SourceRecord
from university_rag.ingestion.calendar import load_calendar
from university_rag.ingestion.page_correction import apply_correction
from university_rag.ingestion.pipeline import (
    extract_source,
    quality_issues,
    split_page,
    write_artifact,
)


def main() -> None:
    """Produce deterministic extraction artifacts and a review report, not an index."""
    root = Path(__file__).resolve().parent.parent
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--ocr", action="store_true", help="Use local Persian OCR on low-text pages"
    )
    parser.add_argument(
        "--reviewed-calendar",
        action="store_true",
        help="Apply the source-hash-bound visual calendar transcription; retain raw extraction",
    )
    parser.add_argument("--reviewed-clearance", action="store_true")
    args = parser.parse_args()
    tessdata = root / "local_storage/ocr" if args.ocr else None
    if tessdata is not None:
        weights = json.loads(
            (root / "knowledge_base/manifests/ocr_model_manifest.json").read_text()
        )
        for record in weights:
            path = (root / record["local_path"]).resolve()
            if not path.is_relative_to(tessdata.resolve()):
                raise ValueError("OCR weights outside configured directory")
            if hashlib.sha256(path.read_bytes()).hexdigest() != record["sha256"]:
                raise ValueError("OCR weights hash mismatch")
    manifests = root / "knowledge_base/manifests"
    reviews = json.loads((manifests / "education_release_review.json").read_text(encoding="utf-8"))
    sources = [
        SourceRecord.model_validate(s)
        for s in json.loads((manifests / "source_manifest.json").read_text(encoding="utf-8"))
    ]
    approved = {s["document_id"]: s for s in reviews["sources"] if s["status"] == "approved"}
    out = root / "knowledge_base/curated/education-v1"
    out.mkdir(parents=True, exist_ok=True)
    report = []
    for source in sources:
        review = approved.get(source.document_id)
        if review is None:
            continue
        if not re.fullmatch(r"DOC-EDU-[0-9]{3}", source.document_id):
            raise ValueError("unexpected educational document identifier")
        if source.access_level != AccessLevel.PUBLIC or source.sha256 != review["sha256"]:
            raise ValueError("approval hash/access mismatch")
        try:
            pages = extract_source(
                root / "knowledge_base/raw",
                source.local_path,
                source.sha256,
                source.source_type,
                tessdata=tessdata,
            )
            raw_pages = pages
            raw_issues = quality_issues(raw_pages)
            transcription = None
            if args.reviewed_calendar and source.document_id == "DOC-EDU-001":
                transcript_path = manifests / "calendar_transcription.json"
                calendar = load_calendar(
                    transcript_path, root / "knowledge_base/raw" / source.local_path
                )
                if calendar.source != source:
                    raise ValueError("calendar metadata differs from canonical source")
                pages = calendar.to_pages()
                transcription = {
                    "path": str(transcript_path.relative_to(root)),
                    "sha256": hashlib.sha256(transcript_path.read_bytes()).hexdigest(),
                    "reviewed_by": calendar.reviewed_by,
                    "method": calendar.method,
                }
            elif args.reviewed_clearance and source.document_id == "DOC-EDU-004":
                transcript_path = manifests / "clearance_page1_transcription.json"
                correction = json.loads(transcript_path.read_text(encoding="utf-8"))
                if (
                    correction.get("source_url") != source.source_url
                    or correction.get("access_level") != "public"
                ):
                    raise ValueError("correction metadata mismatch")
                pages = apply_correction(
                    pages, correction, document_id=source.document_id, source_hash=source.sha256
                )
                transcription = {
                    "path": str(transcript_path.relative_to(root)),
                    "sha256": hashlib.sha256(transcript_path.read_bytes()).hexdigest(),
                    "reviewed_by": correction["reviewer"],
                    "method": correction["method"],
                }
            issues = quality_issues(pages)
            chunks = (
                calendar.to_chunks()
                if transcription and source.document_id == "DOC-EDU-001"
                else [
                    c
                    for page in pages
                    for c in split_page(
                        source.document_id, source.sha256, page.page_number, page.text
                    )
                ]
            )
            if source.document_id != "DOC-EDU-001" or not transcription:
                methods = {page.page_number: page.extraction_method for page in pages}
                chunks = [
                    c.model_copy(
                        update={
                            "extraction_method": methods[c.page_number],
                            "chunk_id": hashlib.sha256(
                                (c.chunk_id + c.original_text).encode("utf-8")
                            ).hexdigest()
                            if methods[c.page_number] == "manual_transcription"
                            else c.chunk_id,
                        }
                    )
                    for c in chunks
                ]
            payload = {
                "source": source.model_dump(mode="json"),
                "parser_version": "v1",
                "status": (
                    "manual_correction_pending_quality_review"
                    if transcription and source.document_id == "DOC-EDU-004" and not issues
                    else "transcription_reviewed"
                    if transcription and not issues
                    else "quarantined"
                    if issues
                    else "pending_extraction_review"
                ),
                "issues": issues,
                "raw_issues": raw_issues,
                "raw_pages": [p.model_dump() for p in raw_pages],
                "reviewed_transcription": transcription,
                "pages": [p.model_dump() for p in pages],
                "chunks": [c.model_dump() for c in chunks],
            }
            serialized = json.dumps(payload, ensure_ascii=False, indent=2) + "\n"
            target = out / f"{source.document_id}.json"
            artifact_hash = write_artifact(target, serialized)
            report.append(
                {
                    "document_id": source.document_id,
                    "status": payload["status"],
                    "pages": len(pages),
                    "chunks": len(chunks),
                    "issues": issues,
                    "artifact_hash": artifact_hash,
                }
            )
        except (ValueError, OSError) as exc:
            report.append(
                {"document_id": source.document_id, "status": "failed", "error": str(exc)}
            )
    (manifests / "education_extraction_report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(report, ensure_ascii=True, indent=2))


if __name__ == "__main__":
    main()
