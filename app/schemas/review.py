"""Request/response schemas for reviews."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class ReviewCreate(BaseModel):
    rating: int = Field(ge=1, le=5)
    comment: str | None = None


class ReviewUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    rating: int | None = Field(default=None, ge=1, le=5)
    comment: str | None = None


class ReviewRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    cook_log_id: int
    reviewer_id: int
    reviewer_username: str
    rating: int
    comment: str | None = None
    created_at: datetime

    @classmethod
    def from_model(cls, review) -> "ReviewRead":
        return cls(
            id=review.id,
            cook_log_id=review.cook_log_id,
            reviewer_id=review.reviewer_id,
            reviewer_username=review.reviewer.username,
            rating=review.rating,
            comment=review.comment,
            created_at=review.created_at,
        )


class ReviewPage(BaseModel):
    items: list[ReviewRead]
    total: int
    page: int
    size: int


class RatingSummaryRead(BaseModel):
    count: int
    average: float
