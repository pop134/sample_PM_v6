"""Review ORM model.

A review is one user's star rating and optional comment on another user's cook.
Each reviewer may review a given cook at most once.
"""

from __future__ import annotations

from typing import Optional

from sqlalchemy import Boolean, ForeignKey, Integer, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import IntPrimaryKey, TimestampMixin


class Review(IntPrimaryKey, TimestampMixin, Base):
    """A star rating and comment left on a cook by another user."""

    __tablename__ = "reviews"
    __table_args__ = (
        UniqueConstraint("cook_log_id", "reviewer_id", name="uq_review_per_reviewer"),
    )

    cook_log_id: Mapped[int] = mapped_column(
        ForeignKey("cook_logs.id", ondelete="CASCADE"), nullable=False, index=True
    )
    reviewer_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    rating: Mapped[int] = mapped_column(Integer, nullable=False)
    comment: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    # Set by moderation to withdraw an inappropriate review from public view.
    is_hidden: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    reviewer: Mapped["User"] = relationship()  # noqa: F821
    cook: Mapped["CookLog"] = relationship()  # noqa: F821

    def __repr__(self) -> str:  # pragma: no cover - debug aid
        return f"<Review id={self.id} cook={self.cook_log_id} rating={self.rating}>"
