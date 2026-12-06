"""OCR must use local integrity-checked weights, never implicit downloads."""

import hashlib
import json
from pathlib import Path

import pytest

from university_rag.ingestion.pipeline import verified_tessdata


def test_verified_weights_reject_drift_and_escape(tmp_path: Path) -> None:
    manifests = tmp_path / "knowledge_base/manifests"
    manifests.mkdir(parents=True)
    weights = tmp_path / "local_storage/ocr"
    weights.mkdir(parents=True)
    records = []
    for language in ("fas", "eng"):
        path = weights / f"{language}.traineddata"
        path.write_bytes(b"test")
        records.append(
            {
                "local_path": str(path.relative_to(tmp_path)),
                "sha256": hashlib.sha256(b"test").hexdigest(),
            }
        )
    manifest = manifests / "ocr_model_manifest.json"
    manifest.write_text(json.dumps(records))
    assert verified_tessdata(tmp_path) == weights
    (weights / "fas.traineddata").write_bytes(b"changed")
    with pytest.raises(ValueError, match="hash"):
        verified_tessdata(tmp_path)
    records[0]["local_path"] = "../outside.traineddata"
    manifest.write_text(json.dumps(records))
    with pytest.raises(ValueError, match="outside"):
        verified_tessdata(tmp_path)


def test_missing_language_is_rejected(tmp_path: Path) -> None:
    manifests = tmp_path / "knowledge_base/manifests"
    manifests.mkdir(parents=True)
    (manifests / "ocr_model_manifest.json").write_text("[]")
    with pytest.raises(ValueError, match="languages"):
        verified_tessdata(tmp_path)
