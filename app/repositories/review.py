"""Data-access helpers for reviews."""

from __future__ import annotations

from sqlalchemy import func, select

from app.core.pagination import Page, PageParams
from app.models.review import Review
from app.repositories.base import Repository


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
            .where(Review.cook_log_id == cook_log_id)
        )
        rows = self.session.scalars(
            select(Review)
            .where(Review.cook_log_id == cook_log_id)
            .order_by(Review.created_at.desc(), Review.id.desc())
            .offset(params.offset)
            .limit(params.limit)
        ).all()
        return Page.create(items=list(rows), total=total or 0, params=params)
