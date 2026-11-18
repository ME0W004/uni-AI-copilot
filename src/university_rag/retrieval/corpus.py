"""Integrity-checked provisional corpus loader."""

import hashlib
import json
from pathlib import Path

from university_rag.retrieval.lexical import Passage


def load_corpus(root: Path) -> tuple[list[Passage], dict[str, dict[str, object]]]:
    """Load the same validated provisional passages used by the CLI."""
    manifests = root / "knowledge_base/manifests"
    approval = json.loads(
        (manifests / "education_provisional_acceptance.json").read_text(encoding="utf-8")
    )
    report = json.loads(
        (manifests / "education_extraction_report.json").read_text(encoding="utf-8")
    )
    reports = {r["document_id"]: r for r in report}
    sources = json.loads((manifests / "source_manifest.json").read_text(encoding="utf-8"))
    by_id = {s["document_id"]: s for s in sources}
    passages = []
    locations = {}
    for approved in approval["sources"]:
        document_id = approved["document_id"]
        source = by_id[document_id]
        if source["access_level"] != "public" or source["sha256"] != approved["sha256"]:
            raise ValueError("source approval mismatch")
        raw_root = (root / "knowledge_base/raw").resolve()
        raw = (raw_root / source["local_path"]).resolve()
        if (
            not raw.is_relative_to(raw_root)
            or hashlib.sha256(raw.read_bytes()).hexdigest() != source["sha256"]
        ):
            raise ValueError("source integrity mismatch")
        if not document_id.startswith("DOC-EDU-") or not document_id[8:].isdigit():
            raise ValueError("invalid document identifier")
        path = root / "knowledge_base/curated/education-v1" / f"{document_id}.json"
        payload = path.read_bytes()
        if hashlib.sha256(payload).hexdigest() != reports[document_id]["artifact_hash"]:
            raise ValueError("artifact integrity mismatch")
        data = json.loads(payload)
        if data["source"]["sha256"] != source["sha256"]:
            raise ValueError("artifact source mismatch")
        pages = {p["page_number"]: p["text"] for p in data["pages"]}
        for chunk in data["chunks"]:
            if (
                chunk["source_hash"] != source["sha256"]
                or chunk["document_id"] != document_id
                or pages[chunk["page_number"]][chunk["start"] : chunk["end"]]
                != chunk["original_text"]
            ):
                raise ValueError("invalid passage provenance")
            item = Passage(
                id=chunk["chunk_id"],
                text=chunk["normalized_text"],
                category=source["category"],
                version=source["version"],
            )
            passages.append(item)
            locations[item.id] = {
                "document_id": document_id,
                "source_sha256": source["sha256"],
                "source_url": source["source_url"],
                "document_version": source["version"],
                "title": source["title"],
                "page": chunk["page_number"],
                "excerpt": chunk["original_text"],
                "method": chunk["extraction_method"],
            }
    return passages, locations
