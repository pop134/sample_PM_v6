"""Abuse report ORM model.

A report flags a review as inappropriate. Each user may report a given review
once; moderators later resolve or dismiss the report.
"""

from __future__ import annotations

from typing import Optional

from sqlalchemy import ForeignKey, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import IntPrimaryKey, TimestampMixin

# Report lifecycle states.
STATUS_OPEN = "open"
STATUS_RESOLVED = "resolved"
STATUS_DISMISSED = "dismissed"


class Report(IntPrimaryKey, TimestampMixin, Base):
    """A user's report that a review is inappropriate."""

    __tablename__ = "reports"
    __table_args__ = (
        UniqueConstraint("review_id", "reporter_id", name="uq_report_per_reporter"),
    )

    review_id: Mapped[int] = mapped_column(
        ForeignKey("reviews.id", ondelete="CASCADE"), nullable=False, index=True
    )
    reporter_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    reason: Mapped[str] = mapped_column(String(500), nullable=False)
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, default=STATUS_OPEN, index=True
    )
    resolution_note: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    review: Mapped["Review"] = relationship()  # noqa: F821
    reporter: Mapped["User"] = relationship()  # noqa: F821

    def __repr__(self) -> str:  # pragma: no cover - debug aid
        return f"<Report id={self.id} review={self.review_id} status={self.status!r}>"
