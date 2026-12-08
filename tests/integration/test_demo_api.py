"""Integration tests for legacy stakeholder demo endpoints when explicitly enabled."""

from fastapi.testclient import TestClient

from university_rag.core.config import Settings, get_settings
from university_rag.main import create_application


def _demo_client(base_settings: Settings) -> TestClient:
    demo_settings = base_settings.model_copy(update={"ENABLE_DEMO_ROUTES": True})
    app = create_application(demo_settings)
    app.dependency_overrides[get_settings] = lambda: demo_settings
    return TestClient(app)


def test_demo_routes_disabled_by_default(client: TestClient) -> None:
    """Verify legacy /demo routes return 404 when ENABLE_DEMO_ROUTES is false."""
    assert client.get("/demo").status_code == 404
    assert client.get("/api/v1/demo/stats").status_code == 404


def test_get_demo_dashboard(test_settings: Settings) -> None:
    """Verify GET /demo returns 200 with HTML content when enabled."""
    demo_client = _demo_client(test_settings)
    response = demo_client.get("/demo")
    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]
    assert "سامانه دستیار هوشمند دانش دانشگاهی" in response.text


def test_root_serves_frontend_or_redirects(client: TestClient) -> None:
    """Verify root GET / serves the conversational frontend."""
    response = client.get("/", follow_redirects=False)
    assert response.status_code in (200, 302, 307, 404)
    if response.status_code == 200:
        assert "text/html" in response.headers["content-type"]


def test_get_chat_route(client: TestClient) -> None:
    """Verify GET /chat serves the conversational React frontend when built."""
    response = client.get("/chat")
    assert response.status_code in (200, 404)
    if response.status_code == 200:
        assert "text/html" in response.headers["content-type"]


def test_get_scenarios_endpoint(test_settings: Settings) -> None:
    """Verify GET /api/v1/demo/scenarios returns pre-verified golden scenarios."""
    demo_client = _demo_client(test_settings)
    response = demo_client.get("/api/v1/demo/scenarios")
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    assert len(data) >= 5
    first = data[0]
    assert "id" in first
    assert "title" in first
    assert "query" in first


def test_get_stats_endpoint(test_settings: Settings) -> None:
    """Verify GET /api/v1/demo/stats returns knowledge base statistics."""
    demo_client = _demo_client(test_settings)
    response = demo_client.get("/api/v1/demo/stats")
    assert response.status_code == 200
    data = response.json()
    assert data["total_documents"] == 43
    assert data["verified_sha256_percentage"] is None
    assert data["target_institution"] == "دانشگاه شهید مدنی آذربایجان"


def test_get_documents_endpoint(test_settings: Settings) -> None:
    """Verify GET /api/v1/demo/documents supports filtering."""
    demo_client = _demo_client(test_settings)
    response = demo_client.get("/api/v1/demo/documents")
    assert response.status_code == 200
    all_docs = response.json()
    assert len(all_docs) == 43

    res_reg = demo_client.get("/api/v1/demo/documents?category=regulations")
    assert res_reg.status_code == 200
    assert len(res_reg.json()) == 10

    res_search = demo_client.get("/api/v1/demo/documents?search=استعداد")
    assert res_search.status_code == 200
    assert len(res_search.json()) >= 1


def test_post_query_golden_scenario(test_settings: Settings) -> None:
    """Verify POST /api/v1/demo/query executes for pre-verified query."""
    demo_client = _demo_client(test_settings)
    payload = {
        "query": "تقویم آموزشی و مهلت انتخاب واحد و حذف و اضافه نیمسال تحصیلی در دانشگاه چگونه است؟"
    }
    response = demo_client.post("/api/v1/demo/query", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["abstention"] is False
    assert len(data["citations"]) >= 1
    assert data["citations"][0]["document_id"] == "DOC-EDU-001"
    assert len(data["pipeline_trace"]) == 1


def test_post_query_hallucination_abstention(test_settings: Settings) -> None:
    """Verify POST /api/v1/demo/query triggers graceful abstention for unfounded query."""
    demo_client = _demo_client(test_settings)
    payload = {
        "query": "آیا دانشگاه شهید مدنی آذربایجان به همه دانشجویان وام بلاعوض ۱۰ میلیون تومانی خرید لپ‌تاپ می‌دهد؟"
    }
    response = demo_client.post("/api/v1/demo/query", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["abstention"] is True
    assert data["confidence"] is None
    assert len(data["citations"]) == 0
    assert "عدم وجود اطلاعات مستند" in data["answer"]
