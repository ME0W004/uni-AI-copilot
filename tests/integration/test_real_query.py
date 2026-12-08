"""The real endpoint returns verified evidence and abstains cleanly when absent."""

from fastapi.testclient import TestClient


def test_query_evidence_mode_returns_real_citations(client: TestClient) -> None:
    response = client.post(
        "/api/v1/query", json={"query": "تسویه حساب اینترنتی", "mode": "evidence"}
    )
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "evidence_only"
    assert data["citations"]
    assert data["citations"][0]["chunk_id"] == "chunk-clearance-1"
    assert data["citations"][0]["relevant_excerpt"]
    assert data["citations"][0]["quality_tier"] == "verified"


def test_no_evidence_triggers_abstention(client: TestClient) -> None:
    response = client.post("/api/v1/query", json={"query": "ژژژژژژژژژژ"})
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "insufficient_evidence"
    assert data["abstention"] is True
    assert data["citations"] == []
