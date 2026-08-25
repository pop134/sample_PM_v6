"""Data-access helpers for reviews."""

from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy import func, select

from app.core.pagination import Page, PageParams
from app.models.cook_log import CookLog
from app.models.review import Review
from app.repositories.base import Repository


@dataclass(frozen=True)
class RatingSummary:
    """Aggregated star ratings: how many reviews and their mean."""

    count: int
    average: float

    @property
    def rounded(self) -> float:
        return round(self.average, 2)


class ReviewRepository(Repository[Review]):
    model = Review

    def get_by_cook_and_reviewer(self, cook_log_id: int, reviewer_id: int) -> Review | None:
        return self.session.scalar(
            select(Review).where(
                Review.cook_log_id == cook_log_id,
                Review.reviewer_id == reviewer_id,
            )
        )

    def list_for_cook(self, cook_log_id: int, params: PageParams) -> Page[Review]:
        """Return a cook's reviews, newest first."""

        total = self.session.scalar(
            select(func.count())
            .select_from(Review)
            .where(Review.cook_log_id == cook_log_id, Review.is_hidden.is_(False))
        )
        rows = self.session.scalars(
            select(Review)
            .where(Review.cook_log_id == cook_log_id, Review.is_hidden.is_(False))
            .order_by(Review.created_at.desc(), Review.id.desc())
            .offset(params.offset)
            .limit(params.limit)
        ).all()
        return Page.create(items=list(rows), total=total or 0, params=params)

    def rating_summary_for_cook(self, cook_log_id: int) -> RatingSummary:
        """Return the review count and mean rating for one cook."""

        row = self.session.execute(
            select(func.count(Review.id), func.avg(Review.rating)).where(
                Review.cook_log_id == cook_log_id, Review.is_hidden.is_(False)
            )
        ).one()
        count, average = row
        return RatingSummary(count=count or 0, average=float(average) if average else 0.0)

    def rating_summary_for_user(self, user_id: int) -> RatingSummary:
        """Return the count and mean rating across all of a user's cooks."""

        row = self.session.execute(
            select(func.count(Review.id), func.avg(Review.rating))
            .join(CookLog, Review.cook_log_id == CookLog.id)
            .where(CookLog.user_id == user_id, Review.is_hidden.is_(False))
        ).one()
        count, average = row
        return RatingSummary(count=count or 0, average=float(average) if average else 0.0)
