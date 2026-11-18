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


@pytest.fixture
def test_settings(monkeypatch: pytest.MonkeyPatch) -> Settings:
    """Return test settings with safe test configuration."""
    monkeypatch.setitem(Settings.model_config, "env_file", None)
    return Settings(
        ENVIRONMENT="testing",
        APP_NAME="University Knowledge Assistant (Test)",
        DEBUG=True,
        LOG_LEVEL="DEBUG",
    )


@pytest.fixture
def app(test_settings: Settings) -> Generator[FastAPI, None, None]:
    """FastAPI application instance configured with test settings."""
    app_instance = create_application()
    app_instance.dependency_overrides[get_settings] = lambda: test_settings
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
