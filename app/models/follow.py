"""Follow relationships between users."""

from __future__ import annotations

from sqlalchemy import CheckConstraint, ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import IntPrimaryKey, TimestampMixin


class Follow(IntPrimaryKey, TimestampMixin, Base):
    """One person following another.

    Directed and not symmetric: following somebody does not make them follow
    back, which is what lets the feed be a personal choice rather than a
    negotiation.
    """

    __tablename__ = "follows"
    __table_args__ = (
        # Following twice must not be two rows: a follower count has to be a
        # count of people.
        UniqueConstraint("follower_id", "followee_id", name="uq_follow_pair"),
        # Following yourself would put your own cooks in your own feed and
        # inflate your follower count by one for free.
        CheckConstraint("follower_id != followee_id", name="ck_follow_not_self"),
    )

    follower_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    followee_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )

    follower: Mapped["User"] = relationship(foreign_keys=[follower_id])  # noqa: F821
    followee: Mapped["User"] = relationship(foreign_keys=[followee_id])  # noqa: F821

    def __repr__(self) -> str:  # pragma: no cover - debug aid
        return f"<Follow {self.follower_id}->{self.followee_id}>"
