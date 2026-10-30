"""Integration tests for application health endpoints."""

import httpx
import pytest
from fastapi.testclient import TestClient


def test_health_endpoint_sync(client: TestClient) -> None:
    """Verify synchronous GET /health returns 200 with valid schema."""
    response = client.get("/health")
    assert response.status_code == 200

    data = response.json()
    assert data["status"] == "healthy"
    assert data["app_name"] == "University Knowledge Assistant (Test)"
    assert data["environment"] == "testing"
    assert "version" in data
    assert "timestamp" in data


def test_health_endpoint_versioned(client: TestClient) -> None:
    """Verify versioned GET /api/v1/health returns 200 with valid schema."""
    response = client.get("/api/v1/health")
    assert response.status_code == 200

    data = response.json()
    assert data["status"] == "healthy"
    assert "version" in data


@pytest.mark.asyncio
async def test_health_endpoint_async(async_client: httpx.AsyncClient) -> None:
    """Verify asynchronous GET /health via httpx AsyncClient."""
    response = await async_client.get("/health")
    assert response.status_code == 200

    data = response.json()
    assert data["status"] == "healthy"
    assert data["environment"] == "testing"
