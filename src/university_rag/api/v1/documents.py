"""Document library API exposing indexed institutional sources."""

from typing import Annotated, Any

from fastapi import APIRouter, Depends, Query

from university_rag.api.deps import get_repository
from university_rag.storage.sqlite import AppRepository

router = APIRouter()


@router.get("/documents", tags=["Documents"])
def list_documents(
    repository: Annotated[AppRepository, Depends(get_repository)],
    category: Annotated[str | None, Query(description="Filter by taxonomy category")] = None,
    search: Annotated[str | None, Query(description="Search title or document ID")] = None,
) -> dict[str, Any]:
    """Return active indexed university documents and per-category counts."""
    documents = repository.list_documents(category=category, search=search)
    categories = repository.get_category_counts()
    return {
        "total": sum(categories.values()),
        "filtered_count": len(documents),
        "categories": categories,
        "documents": documents,
    }
