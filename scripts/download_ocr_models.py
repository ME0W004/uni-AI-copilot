"""Fetch pinned public Tesseract weights, never university documents."""

import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path

import httpx

COMMIT = "87416418657359cb625c412a48b6e1d6d41c29bd"


def main() -> None:
    """Download Persian/English weights and record provenance for local OCR."""
    root = Path(__file__).resolve().parent.parent
    target = root / "local_storage/ocr"
    target.mkdir(parents=True, exist_ok=True)
    records = []
    with httpx.Client(timeout=120, headers={"Accept": "application/vnd.github.raw+json"}) as client:
        for language in ("fas", "eng"):
            url = f"https://api.github.com/repos/tesseract-ocr/tessdata_fast/contents/{language}.traineddata?ref={COMMIT}"
            response = client.get(url)
            response.raise_for_status()
            data = response.content
            if len(data) < 100000:
                raise ValueError("Unexpected OCR weights payload")
            path = target / f"{language}.traineddata"
            path.write_bytes(data)
            records.append(
                {
                    "source_id": f"OCR-{language}",
                    "source_url": url,
                    "local_path": str(path.relative_to(root)),
                    "revision": COMMIT,
                    "sha256": hashlib.sha256(data).hexdigest(),
                    "retrieved_at": datetime.now(UTC).isoformat(),
                    "access_level": "public",
                    "purpose": "Local OCR weights; not institutional knowledge",
                }
            )
    (root / "knowledge_base/manifests/ocr_model_manifest.json").write_text(
        json.dumps(records, indent=2) + "\n", encoding="utf-8"
    )
    print("Downloaded pinned fas/eng OCR weights; provenance recorded.")


if __name__ == "__main__":
    main()
