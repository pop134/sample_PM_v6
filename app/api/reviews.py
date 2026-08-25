"""Review endpoints (create/update/delete here; listing follows)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.deps import current_user, page_params
from app.core.database import get_db
from app.core.pagination import PageParams
from app.models.user import User
from app.schemas.review import (
    RatingSummaryRead,
    ReviewCreate,
    ReviewPage,
    ReviewRead,
    ReviewUpdate,
)
from app.services import reviews as reviews_service

router = APIRouter(tags=["reviews"])


@router.post(
    "/cooks/{cook_id}/reviews",
    response_model=ReviewRead,
    status_code=status.HTTP_201_CREATED,
)
def create_review(
    cook_id: int,
    data: ReviewCreate,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
) -> ReviewRead:
    review = reviews_service.create_review(db, user, cook_id, data)
    return ReviewRead.from_model(review)


@router.get("/cooks/{cook_id}/reviews", response_model=ReviewPage)
def list_reviews(
    cook_id: int,
    params: PageParams = Depends(page_params),
    db: Session = Depends(get_db),
) -> ReviewPage:
    page = reviews_service.list_reviews(db, cook_id, params)
    return ReviewPage(
        items=[ReviewRead.from_model(r) for r in page.items],
        total=page.total,
        page=page.page,
        size=page.size,
    )


@router.get("/cooks/{cook_id}/rating", response_model=RatingSummaryRead)
def cook_rating(cook_id: int, db: Session = Depends(get_db)) -> RatingSummaryRead:
    summary = reviews_service.cook_rating(db, cook_id)
    return RatingSummaryRead(count=summary.count, average=summary.rounded)


@router.patch("/reviews/{review_id}", response_model=ReviewRead)
def update_review(
    review_id: int,
    data: ReviewUpdate,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
) -> ReviewRead:
    review = reviews_service.update_review(db, user, review_id, data)
    return ReviewRead.from_model(review)


@router.delete("/reviews/{review_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_review(
    review_id: int,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
) -> None:
    reviews_service.delete_review(db, user, review_id)
