"""The real endpoint returns real evidence and never invents a response."""

from fastapi.testclient import TestClient


def test_query_exposes_real_evidence_without_model(client: TestClient) -> None:
    response = client.post("/api/v1/query", json={"query": "تسویه حساب اینترنتی"})
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "evidence_only"
    assert data["citations"]
    assert data["citations"][0]["chunk_id"]
    assert data["citations"][0]["relevant_excerpt"]
    assert data["provisional"] is True


def test_no_evidence_is_not_a_generated_answer(client: TestClient) -> None:
    response = client.post("/api/v1/query", json={"query": "ژژژژژژژژژژ"})
    assert response.status_code == 200
    assert response.json()["status"] == "no_evidence"
    assert response.json()["citations"] == []
