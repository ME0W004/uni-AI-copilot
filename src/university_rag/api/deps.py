"""Shared FastAPI dependencies for accessing the initialized runtime container."""

from typing import Annotated

from fastapi import Depends, Request

from university_rag.core.config import Settings, get_settings
from university_rag.orchestrator.factory import RuntimeContainer, build_runtime
from university_rag.orchestrator.service import RAGOrchestrator
from university_rag.storage.sqlite import AppRepository


def get_runtime(
    request: Request,
    settings: Annotated[Settings, Depends(get_settings)],
) -> RuntimeContainer:
    """Return startup-loaded RuntimeContainer or lazily initialize for bare test clients."""
    runtime: RuntimeContainer | None = getattr(request.app.state, "runtime", None)
    if runtime is None:
        runtime = build_runtime(settings)
        request.app.state.runtime = runtime
    return runtime


def get_orchestrator(
    runtime: Annotated[RuntimeContainer, Depends(get_runtime)],
) -> RAGOrchestrator:
    """Dependency returning the active RAGOrchestrator."""
    return runtime.orchestrator


def get_repository(
    runtime: Annotated[RuntimeContainer, Depends(get_runtime)],
) -> AppRepository:
    """Dependency returning the SQLite AppRepository."""
    return runtime.repository
