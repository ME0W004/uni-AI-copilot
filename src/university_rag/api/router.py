"""Centralized routing aggregator for API versions."""

from fastapi import APIRouter

from university_rag.api.v1 import documents, feedback, health, query

api_router = APIRouter()
api_router.include_router(health.router, prefix="", tags=["Health"])
api_router.include_router(query.router)
api_router.include_router(documents.router)
api_router.include_router(feedback.router)
