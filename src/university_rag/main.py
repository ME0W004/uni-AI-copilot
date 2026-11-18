"""FastAPI application entrypoint for University Knowledge Assistant."""

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles

from university_rag import __version__
from university_rag.api.router import api_router
from university_rag.api.v1.demo import router as demo_router
from university_rag.api.v1.health import router as health_router
from university_rag.core.config import get_settings
from university_rag.core.logging import configure_logging

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Application lifespan context manager for startup and shutdown hooks."""
    configure_logging()
    settings = get_settings()
    logger.info(
        "Starting %s v%s in %s mode",
        settings.APP_NAME,
        settings.APP_VERSION,
        settings.ENVIRONMENT,
    )
    yield
    logger.info("Shutting down %s", settings.APP_NAME)


def create_application() -> FastAPI:
    """Application factory for University Knowledge Assistant."""
    settings = get_settings()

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

    # Cross-Origin Resource Sharing (CORS)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"] if settings.DEBUG else [],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Mount health endpoint at root /health for load balancers / container probes
    app.include_router(health_router, prefix="", tags=["Health"])

    # Mount interactive demonstration dashboard and API endpoints
    app.include_router(demo_router, prefix="")

    # Mount versioned API routes under /api/v1
    app.include_router(api_router, prefix=settings.API_V1_STR)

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
    else:

        @app.get("/", include_in_schema=False)
        async def root_redirect() -> RedirectResponse:
            """Redirect root requests to the demonstration dashboard."""
            return RedirectResponse(url="/demo")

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
