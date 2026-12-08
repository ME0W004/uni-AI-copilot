"""Shared pytest fixtures for unit and integration testing."""

import json
from collections.abc import AsyncGenerator, Generator
from pathlib import Path
from typing import Any, cast

import httpx
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from university_rag.core.config import Settings, get_settings
from university_rag.main import create_application
from university_rag.retrieval.hybrid import ProductionRetriever
from university_rag.retrieval.lexical import LexicalIndex, Passage
from university_rag.retrieval.reranker import NoOpReranker
from university_rag.storage.sqlite import AppRepository, IndexedDocumentRow


@pytest.fixture
def test_settings(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Settings:
    """Return isolated test settings backed by a temporary storage directory."""
    monkeypatch.setitem(Settings.model_config, "env_file", None)
    return Settings(
        ENVIRONMENT="testing",
        APP_NAME="University Knowledge Assistant (Test)",
        DEBUG=True,
        LOG_LEVEL="DEBUG",
        DATA_STORAGE_DIR=tmp_path / "storage",
        RETRIEVAL_MODE="bm25",
        EMBEDDING_PROVIDER="disabled",
        RERANKING_ENABLED=False,
        LLM_ENABLED=False,
        LLM_API_KEY=None,
        ENABLE_DEMO_ROUTES=False,
        RATE_LIMIT_PER_MINUTE=100,
    )


def seed_test_index(storage_dir: Path) -> None:
    """Seed a deterministic minimal BM25 index + SQLite catalog in tmp_path."""
    passages = [
        Passage(
            id="chunk-clearance-1",
            text=(
                "راهنمای تسویه حساب الکترونیکی | تسویه حساب اینترنتی دانشجویان پس از فراغت از تحصیل"
            ),
            category="education",
            version="v1",
        ),
        Passage(
            id="chunk-calendar-1",
            text="تقویم آموزشی ۱۴۰۵ | حذف و اضافه اینترنتی نیمسال اول شنبه ۴ مهر و یکشنبه ۵ مهر",
            category="education",
            version="1405-1406",
        ),
        Passage(
            id="chunk-reg-1",
            text="آیین نامه انضباطی دانشجویان | شوراهای انضباطی و رسیدگی به تخلفات",
            category="regulations",
            version="1402",
        ),
        Passage(
            id="chunk-ann-5",
            text="اطلاعیه برگزاری دوره هفتم آزمون بسندگی زبان انگلیسی دانشگاه",
            category="announcements",
            version="1405",
        ),
    ]
    index_dir = storage_dir / "index"
    index_dir.mkdir(parents=True, exist_ok=True)
    LexicalIndex(passages).save(index_dir / "bm25_index.json")
    chunks_meta = {
        "chunk-clearance-1": {
            "chunk_id": "chunk-clearance-1",
            "document_id": "DOC-EDU-004",
            "source_sha256": "a" * 64,
            "source_url": "https://amozeshi.azaruniv.ac.ir/clearance",
            "document_version": "v1",
            "title": "راهنمای تسویه حساب الکترونیکی دانشجویان",
            "category": "education",
            "access_level": "public",
            "page": 1,
            "excerpt": "راهنمای تسویه حساب اینترنتی دانشجویان پس از فراغت از تحصیل.",
            "method": "manual_transcription",
            "section_heading": "مراحل تسویه",
            "quality_tier": "verified",
        },
        "chunk-calendar-1": {
            "chunk_id": "chunk-calendar-1",
            "document_id": "DOC-EDU-001",
            "source_sha256": "b" * 64,
            "source_url": "https://amozeshi.azaruniv.ac.ir/calendar",
            "document_version": "1405-1406",
            "title": "تقویم آموزشی رسمی دانشگاه سال تحصیلی ۱۴۰۵-۱۴۰۶",
            "category": "education",
            "access_level": "public",
            "page": 1,
            "excerpt": "حذف و اضافه اینترنتی نیمسال اول شنبه ۴ مهر و یکشنبه ۵ مهر ۱۴۰۵.",
            "method": "manual_transcription",
            "section_heading": "تقویم آموزشی",
            "quality_tier": "verified",
        },
        "chunk-reg-1": {
            "chunk_id": "chunk-reg-1",
            "document_id": "DOC-REG-001",
            "source_sha256": "c" * 64,
            "source_url": "https://www.azaruniv.ac.ir/discipline",
            "document_version": "1402",
            "title": "شیوه‌نامه اجرایی آیین‌نامه انضباطی دانشجویان",
            "category": "regulations",
            "access_level": "public",
            "page": 2,
            "excerpt": "رسیدگی به تخلفات دانشجویی در کمیته انضباطی دانشگاه.",
            "method": "ocr",
            "section_heading": "فصل اول",
            "quality_tier": "ocr_auto",
        },
        "chunk-ann-5": {
            "chunk_id": "chunk-ann-5",
            "document_id": "DOC-ANN-005",
            "source_sha256": "d" * 64,
            "source_url": "https://www.azaruniv.ac.ir/ann-5",
            "document_version": "1405",
            "title": "اطلاعیه برگزاری دوره هفتم آزمون بسندگی زبان انگلیسی",
            "category": "announcements",
            "access_level": "public",
            "page": None,
            "excerpt": "اطلاعیه برگزاری دوره هفتم آزمون بسندگی زبان انگلیسی دانشگاه.",
            "method": "native",
            "section_heading": None,
            "quality_tier": "native",
        },
    }
    (index_dir / "chunks_meta.json").write_text(
        json.dumps(chunks_meta, ensure_ascii=False), encoding="utf-8"
    )
    repo = AppRepository(storage_dir / "app.db")
    repo.replace_documents(
        [
            IndexedDocumentRow(
                document_id="DOC-EDU-004",
                source_id="SRC-EDU-004",
                title="راهنمای تسویه حساب الکترونیکی دانشجویان",
                category="education",
                source_type="pdf",
                source_url="https://amozeshi.azaruniv.ac.ir/clearance",
                version="v1",
                sha256="a" * 64,
                page_count=1,
                chunk_count=1,
                quality_tier="verified",
                indexed_at="2026-12-06T00:00:00+00:00",
            ),
            IndexedDocumentRow(
                document_id="DOC-EDU-001",
                source_id="SRC-EDU-001",
                title="تقویم آموزشی رسمی دانشگاه سال تحصیلی ۱۴۰۵-۱۴۰۶",
                category="education",
                source_type="pdf",
                source_url="https://amozeshi.azaruniv.ac.ir/calendar",
                version="1405-1406",
                sha256="b" * 64,
                page_count=3,
                chunk_count=1,
                quality_tier="verified",
                indexed_at="2026-12-06T00:00:00+00:00",
            ),
            IndexedDocumentRow(
                document_id="DOC-REG-001",
                source_id="SRC-REG-001",
                title="شیوه‌نامه اجرایی آیین‌نامه انضباطی دانشجویان",
                category="regulations",
                source_type="pdf",
                source_url="https://www.azaruniv.ac.ir/discipline",
                version="1402",
                sha256="c" * 64,
                page_count=41,
                chunk_count=1,
                quality_tier="ocr_auto",
                indexed_at="2026-12-06T00:00:00+00:00",
            ),
            IndexedDocumentRow(
                document_id="DOC-ANN-005",
                source_id="SRC-ANN-005",
                title="اطلاعیه برگزاری دوره هفتم آزمون بسندگی زبان انگلیسی",
                category="announcements",
                source_type="html",
                source_url="https://www.azaruniv.ac.ir/ann-5",
                version="1405",
                sha256="d" * 64,
                page_count=1,
                chunk_count=1,
                quality_tier="native",
                indexed_at="2026-12-06T00:00:00+00:00",
            ),
        ]
    )


@pytest.fixture
def seeded_settings(test_settings: Settings) -> Settings:
    """Test settings pre-populated with a tiny deterministic index on disk."""
    seed_test_index(test_settings.DATA_STORAGE_DIR)
    return test_settings


@pytest.fixture
def app(seeded_settings: Settings) -> Generator[FastAPI, None, None]:
    """FastAPI application instance configured with isolated seeded test settings."""
    app_instance = create_application(seeded_settings)
    app_instance.dependency_overrides[get_settings] = lambda: seeded_settings
    yield app_instance
    app_instance.dependency_overrides.clear()


@pytest.fixture
def client(app: FastAPI) -> TestClient:
    """Synchronous test client for API integration tests."""
    return TestClient(app)


@pytest.fixture
async def async_client(app: FastAPI) -> AsyncGenerator[httpx.AsyncClient, None]:
    """Asynchronous HTTP test client for testing async endpoints."""
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


@pytest.fixture
def fixtures_dir() -> Path:
    """Return path to tests/fixtures directory."""
    return Path(__file__).parent / "fixtures"


@pytest.fixture
def sample_source_record_data(fixtures_dir: Path) -> dict[str, Any]:
    """Load sample source record fixture."""
    fixture_path = fixtures_dir / "sample_source_record.json"
    with open(fixture_path, encoding="utf-8") as f:
        return cast(dict[str, Any], json.load(f))


@pytest.fixture
def sample_document_record_data(fixtures_dir: Path) -> dict[str, Any]:
    """Load sample document record fixture."""
    fixture_path = fixtures_dir / "sample_document_record.json"
    with open(fixture_path, encoding="utf-8") as f:
        return cast(dict[str, Any], json.load(f))


def build_tiny_retriever(storage_dir: Path) -> ProductionRetriever:
    """Build a ProductionRetriever from a seeded storage_dir."""
    index_dir = storage_dir / "index"
    lexical = LexicalIndex.load(index_dir / "bm25_index.json")
    chunks_meta = json.loads((index_dir / "chunks_meta.json").read_text(encoding="utf-8"))
    return ProductionRetriever(
        lexical=lexical,
        chunks_meta=chunks_meta,
        dense=None,
        reranker=NoOpReranker(),
    )
