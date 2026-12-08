"""User feedback endpoint for continuous answer quality evaluation."""

from typing import Annotated, Literal

from fastapi import APIRouter, Depends, status
from pydantic import BaseModel, ConfigDict, Field

from university_rag.api.deps import get_repository
from university_rag.storage.sqlite import AppRepository

router = APIRouter()


class FeedbackRequest(BaseModel):
    """Payload for submitting helpful/not_helpful feedback on a response."""

    model_config = ConfigDict(extra="forbid")

    request_id: str = Field(min_length=4, max_length=100)
    rating: Literal["helpful", "not_helpful"]
    comment: str | None = Field(default=None, max_length=500)


class FeedbackResponse(BaseModel):
    """Confirmation returned after storing user feedback."""

    id: int
    request_id: str
    rating: Literal["helpful", "not_helpful"]


@router.post(
    "/feedback",
    response_model=FeedbackResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["Feedback"],
)
def submit_feedback(
    payload: FeedbackRequest,
    repository: Annotated[AppRepository, Depends(get_repository)],
) -> FeedbackResponse:
    """Persist user feedback for a given query request_id."""
    feedback_id = repository.save_feedback(
        request_id=payload.request_id,
        rating=payload.rating,
        comment=payload.comment,
    )
    return FeedbackResponse(
        id=feedback_id,
        request_id=payload.request_id,
        rating=payload.rating,
    )
