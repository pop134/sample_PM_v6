"""Review business logic."""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.core.errors import ConflictError, NotFoundError, PermissionError
from app.core.pagination import Page, PageParams
from app.models.cook_log import CookLog
from app.models.review import Review
from app.models.user import User
from app.repositories.cook_log import CookLogRepository
from app.repositories.review import RatingSummary, ReviewRepository
from app.schemas.review import ReviewCreate, ReviewUpdate


def _public_cook(db: Session, cook_id: int) -> CookLog:
    """Return a cook that is publicly reviewable, or raise NotFound."""

    cook = CookLogRepository(db).get(cook_id)
    if cook is None or not cook.is_public:
        raise NotFoundError("No such cook.")
    return cook


def create_review(
    db: Session, reviewer: User, cook_id: int, data: ReviewCreate
) -> Review:
    cook = _public_cook(db, cook_id)
    if cook.user_id == reviewer.id:
        raise PermissionError("You cannot review your own cook.")

    reviews = ReviewRepository(db)
    if reviews.get_by_cook_and_reviewer(cook_id, reviewer.id) is not None:
        raise ConflictError("You have already reviewed this cook.")

    review = Review(
        cook_log_id=cook_id,
        reviewer_id=reviewer.id,
        rating=data.rating,
        comment=data.comment,
    )
    reviews.add(review)
    db.commit()
    db.refresh(review)
    return review


def _own_review(db: Session, user: User, review_id: int) -> Review:
    review = ReviewRepository(db).get(review_id)
    if review is None:
        raise NotFoundError("No such review.")
    if review.reviewer_id != user.id:
        raise PermissionError("You can only change your own reviews.")
    return review


def update_review(
    db: Session, user: User, review_id: int, data: ReviewUpdate
) -> Review:
    review = _own_review(db, user, review_id)
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(review, field, value)
    db.commit()
    db.refresh(review)
    return review


def delete_review(db: Session, user: User, review_id: int) -> None:
    review = _own_review(db, user, review_id)
    ReviewRepository(db).delete(review)
    db.commit()


def list_reviews(db: Session, cook_id: int, params: PageParams) -> Page[Review]:
    _public_cook(db, cook_id)
    return ReviewRepository(db).list_for_cook(cook_id, params)


def cook_rating(db: Session, cook_id: int) -> RatingSummary:
    _public_cook(db, cook_id)
    return ReviewRepository(db).rating_summary_for_cook(cook_id)


def own_review(db: Session, user: User | None, cook_id: int) -> Review | None:
    """Return the viewer's own review of a cook, if they have written one.

    Lets a page offer "edit yours" instead of a second compose form, which the
    one-review-per-person constraint would reject anyway.
    """

    if user is None:
        return None
    return ReviewRepository(db).get_by_cook_and_reviewer(cook_id, user.id)
