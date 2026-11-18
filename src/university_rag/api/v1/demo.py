"""API controller and endpoints for the interactive demonstration and stakeholder dashboard."""

from typing import Annotated, Any

from fastapi import APIRouter, Depends, Query
from fastapi.responses import HTMLResponse

from university_rag.demo.engine import DemoEngine
from university_rag.demo.ui import get_demo_html
from university_rag.domain.schemas import QueryRequest, QueryResponse

router = APIRouter()

# Singleton or cached DemoEngine instance
_demo_engine: DemoEngine | None = None


def get_demo_engine() -> DemoEngine:
    """Dependency provider returning singleton DemoEngine instance."""
    global _demo_engine
    if _demo_engine is None:
        _demo_engine = DemoEngine()
    return _demo_engine


@router.get(
    "/demo",
    response_class=HTMLResponse,
    tags=["Demo"],
    summary="Stakeholder Interactive Web Dashboard",
)
async def demo_dashboard() -> HTMLResponse:
    """Serve the complete Persian RTL single-page dashboard for stakeholder presentations."""
    return HTMLResponse(content=get_demo_html())


@router.get(
    "/api/v1/demo/scenarios",
    tags=["Demo"],
    summary="List prepared example questions",
)
async def list_scenarios(
    engine: Annotated[DemoEngine, Depends(get_demo_engine)],
) -> list[dict[str, Any]]:
    """Return list of prepared demonstration scenarios with unverified catalog references."""
    return engine.get_scenarios()


@router.get(
    "/api/v1/demo/stats",
    tags=["Demo"],
    summary="Get knowledge base and system statistics",
)
async def get_system_stats(
    engine: Annotated[DemoEngine, Depends(get_demo_engine)],
) -> dict[str, Any]:
    """Return summary statistics of the 43 institutional documents and system capabilities."""
    return engine.get_stats()


@router.get(
    "/api/v1/demo/documents",
    tags=["Demo"],
    summary="Catalog of acquired documents",
)
async def list_documents(
    engine: Annotated[DemoEngine, Depends(get_demo_engine)],
    search: Annotated[str | None, Query(description="Search title, ID, or notes")] = None,
    category: Annotated[str | None, Query(description="Filter by taxonomy category")] = None,
) -> list[dict[str, Any]]:
    """Return filtered list of institutional documents."""
    return engine.get_documents(search=search, category=category)


@router.post(
    "/api/v1/demo/query",
    response_model=QueryResponse,
    tags=["Demo"],
    summary="Run prepared example or metadata lookup",
)
async def execute_query(
    request: QueryRequest,
    engine: Annotated[DemoEngine, Depends(get_demo_engine)],
) -> QueryResponse:
    """Return measured demo lookup timing and labelled catalog references."""
    return engine.process_query(request)
