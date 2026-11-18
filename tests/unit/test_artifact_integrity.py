"""The recorded digest must match actual artifact bytes across platforms."""

import hashlib
from pathlib import Path

from university_rag.ingestion.pipeline import write_artifact


def test_artifact_hash_matches_written_bytes(tmp_path: Path) -> None:
    path = tmp_path / "artifact.json"
    digest = write_artifact(path, '{"text":"آزمایشی"}\n')
    assert digest == hashlib.sha256(path.read_bytes()).hexdigest()
    assert b"\r\n" not in path.read_bytes()
