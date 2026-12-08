"""FastAPI application entrypoint for University Knowledge Assistant."""

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, Response
from fastapi.staticfiles import StaticFiles

from university_rag import __version__
from university_rag.api.middleware import SlidingWindowRateLimiter
from university_rag.api.router import api_router
from university_rag.api.v1.demo import router as demo_router
from university_rag.api.v1.health import router as health_router
from university_rag.core.config import Settings, get_settings
from university_rag.core.logging import configure_logging
from university_rag.orchestrator.factory import build_runtime

logger = logging.getLogger(__name__)

_FAVICON_SVG = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">'
    '<rect width="64" height="64" rx="14" fill="#1e3a8a"/>'
    '<path d="M18 20h12c3 0 4 2 4 4v22c0-2-2-3-5-3H18V20zm28 '
    '0H34c-3 0-4 2-4 4v22c0-2 2-3 5-3h11V20z" '
    'fill="none" stroke="#fff" stroke-width="3.5" stroke-linejoin="round"/></svg>'
)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Initialize persistent indexes and providers at startup; close cleanly on shutdown."""
    configure_logging()
    settings: Settings = getattr(app.state, "settings_override", None) or get_settings()
    logger.info(
        "Starting %s v%s in %s mode (retrieval=%s, rerank=%s)",
        settings.APP_NAME,
        settings.APP_VERSION,
        settings.ENVIRONMENT,
        settings.RETRIEVAL_MODE,
        settings.RERANKING_ENABLED,
    )
    runtime = build_runtime(settings)
    app.state.runtime = runtime
    try:
        yield
    finally:
        await runtime.close()
        logger.info("Shutting down %s", settings.APP_NAME)


def create_application(settings_override: Settings | None = None) -> FastAPI:
    """Application factory for University Knowledge Assistant."""
    settings = settings_override or get_settings()

    app = FastAPI(
        title=settings.APP_NAME,
        version=__version__,
        description=(
            "Production-oriented Retrieval-Augmented Generation (RAG) backend "
            "for university institutional documentation and knowledge discovery."
        ),
        docs_url="/docs" if settings.DEBUG else None,
        redoc_url="/redoc" if settings.DEBUG else None,
        lifespan=lifespan,
    )
    app.state.settings_override = settings_override

    app.add_middleware(
        SlidingWindowRateLimiter,
        limit_per_minute=settings.RATE_LIMIT_PER_MINUTE,
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.allowed_origin_list,
        allow_credentials=bool(settings.allowed_origin_list != ["*"]),
        allow_methods=["GET", "POST", "OPTIONS"],
        allow_headers=["*"],
    )

    # Mount health & readiness endpoints at root for load balancers / Liara / Docker probes
    app.include_router(health_router, prefix="", tags=["Health"])

    # Mount legacy demo routes only when explicitly enabled
    if settings.ENABLE_DEMO_ROUTES:
        app.include_router(demo_router, prefix="")

    # Mount versioned API routes under /api/v1
    app.include_router(api_router, prefix=settings.API_V1_STR)

    @app.get("/favicon.ico", include_in_schema=False)
    @app.get("/favicon.svg", include_in_schema=False)
    async def favicon() -> Response:
        """Serve lightweight inline SVG icon so browsers do not log 404."""
        return Response(content=_FAVICON_SVG, media_type="image/svg+xml")

    frontend_dist = Path(__file__).resolve().parent.parent.parent / "frontend" / "dist"
    if frontend_dist.exists() and (frontend_dist / "assets").exists():
        app.mount(
            "/assets",
            StaticFiles(directory=frontend_dist / "assets"),
            name="frontend_assets",
        )

        @app.get("/chat", response_class=HTMLResponse, include_in_schema=False)
        @app.get("/", response_class=HTMLResponse, include_in_schema=False)
        async def serve_frontend() -> HTMLResponse:
            """Serve the React single-page conversational application."""
            return HTMLResponse(content=(frontend_dist / "index.html").read_text(encoding="utf-8"))

    return app


app = create_application()

if __name__ == "__main__":
    import uvicorn

    current_settings = get_settings()
    uvicorn.run(
        "university_rag.main:app",
        host=current_settings.HOST,
        port=current_settings.PORT,
        reload=current_settings.DEBUG,
    )
