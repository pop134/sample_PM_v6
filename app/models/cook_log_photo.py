"""Association between a cook log and the photos attached to it."""

from __future__ import annotations

from sqlalchemy import ForeignKey, Integer, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import IntPrimaryKey


class CookLogPhoto(IntPrimaryKey, Base):
    """A photo attached to a cook log, in display order."""

    __tablename__ = "cook_log_photos"
    __table_args__ = (
        UniqueConstraint("cook_log_id", "media_id", name="uq_cook_log_photo"),
    )

    cook_log_id: Mapped[int] = mapped_column(
        ForeignKey("cook_logs.id", ondelete="CASCADE"), nullable=False, index=True
    )
    media_id: Mapped[int] = mapped_column(
        ForeignKey("media_assets.id", ondelete="CASCADE"), nullable=False, index=True
    )
    position: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    media: Mapped["MediaAsset"] = relationship()  # noqa: F821

    def __repr__(self) -> str:  # pragma: no cover - debug aid
        return f"<CookLogPhoto cook_log={self.cook_log_id} media={self.media_id}>"
