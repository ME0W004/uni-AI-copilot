"""The presentation launcher must detect missing or invalid prerequisites."""

from pathlib import Path

import pytest

from university_rag.demo import preflight


def test_launcher_rejects_missing_frontend(tmp_path: Path) -> None:
    assert not preflight.verify_prerequisites(tmp_path)


def test_launcher_rejects_unavailable_corpus(tmp_path: Path) -> None:
    frontend = tmp_path / "frontend" / "dist"
    (frontend / "assets").mkdir(parents=True)
    (frontend / "index.html").write_text("<html></html>", encoding="utf-8")
    assert not preflight.verify_prerequisites(tmp_path)


def test_launcher_accepts_built_frontend_and_valid_corpus(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    frontend = tmp_path / "frontend" / "dist"
    (frontend / "assets").mkdir(parents=True)
    (frontend / "index.html").write_text("<html></html>", encoding="utf-8")
    monkeypatch.setattr(preflight, "load_corpus", lambda root: ([object()], {}))
    assert preflight.verify_prerequisites(tmp_path)
