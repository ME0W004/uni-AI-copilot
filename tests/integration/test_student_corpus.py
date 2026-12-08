"""Only reviewed public notices enter the corpus; unreviewed PDFs stay out."""

from pathlib import Path

from fastapi.testclient import TestClient

from university_rag.retrieval.corpus import load_corpus


def test_reviewed_notices_have_null_page_and_unreviewed_pdfs_are_absent() -> None:
    _, locations = load_corpus(Path(__file__).resolve().parents[2])
    notices = [v for v in locations.values() if str(v["document_id"]).startswith("DOC-ANN-")]
    assert {v["document_id"] for v in notices} == {f"DOC-ANN-{i:03}" for i in range(1, 6)}
    assert all(v["page"] is None for v in notices)
    assert not any(str(v["document_id"]).startswith("DOC-REG-") for v in locations.values())


def test_notice_search_uses_real_evidence(client: TestClient) -> None:
    response = client.post(
        "/api/v1/query",
        json={"query": "بسندگی زبان", "category_filter": "announcements", "mode": "evidence"},
    )
    assert response.status_code == 200
    assert response.json()["status"] == "evidence_only"
    assert response.json()["citations"][0]["document_id"] == "DOC-ANN-005"
    assert response.json()["citations"][0]["page_number"] is None
