"""Prepare approved student sources locally for review, without publishing an index."""

import argparse
import json
import re
from pathlib import Path

from university_rag.domain.schemas import AccessLevel, SourceRecord
from university_rag.ingestion.pipeline import (
    extract_source,
    quality_issues,
    split_page,
    verified_tessdata,
    write_artifact,
)


def main() -> None:
    """Preserve provenance and quarantine extraction failures; never auto-approve quality."""
    root = Path(__file__).resolve().parent.parent
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ocr", action="store_true", help="Use verified local Persian/English OCR")
    args = parser.parse_args()
    tessdata = verified_tessdata(root) if args.ocr else None
    manifests = root / "knowledge_base/manifests"
    approval = json.loads((manifests / "student_release_review.json").read_text(encoding="utf-8"))
    sources = {
        source.document_id: source
        for source in (
            SourceRecord.model_validate(record)
            for record in json.loads(
                (manifests / "source_manifest.json").read_text(encoding="utf-8")
            )
        )
    }
    out = root / "knowledge_base/curated/student-v1"
    out.mkdir(parents=True, exist_ok=True)
    report = []
    for review in approval["sources"]:
        if review["status"] != "approved":
            continue
        identifier = review["document_id"]
        if not re.fullmatch(r"DOC-(?:REG|SA|ANN)-[0-9]{3}", identifier):
            raise ValueError("Invalid student document identifier")
        source = sources[identifier]
        if source.access_level != AccessLevel.PUBLIC or source.sha256 != review["sha256"]:
            raise ValueError("Approval hash/access mismatch")
        try:
            pages = extract_source(
                root / "knowledge_base/raw",
                source.local_path,
                source.sha256,
                source.source_type,
                tessdata=tessdata,
            )
            issues = quality_issues(pages)
            chunks = [
                chunk.model_copy(update={"extraction_method": page.extraction_method})
                for page in pages
                for chunk in split_page(identifier, source.sha256, page.page_number, page.text)
            ]
            payload = {
                "source": source.model_dump(mode="json"),
                "parser_version": "v1",
                "status": "quarantined" if issues else "pending_extraction_review",
                "issues": issues,
                "pages": [page.model_dump() for page in pages],
                "chunks": [chunk.model_dump() for chunk in chunks],
            }
            digest = write_artifact(
                out / f"{identifier}.json",
                json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
            )
            report.append(
                {
                    "document_id": identifier,
                    "status": payload["status"],
                    "pages": len(pages),
                    "chunks": len(chunks),
                    "issues": issues,
                    "artifact_hash": digest,
                }
            )
        except (OSError, ValueError) as exc:
            report.append({"document_id": identifier, "status": "failed", "error": str(exc)})
    (manifests / "student_extraction_report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    for item in report:
        print(item["document_id"], item["status"], "pages:", item.get("pages", 0))


if __name__ == "__main__":
    main()
