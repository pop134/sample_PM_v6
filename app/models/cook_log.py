"""Cooking journal ORM model.

A cook log records one occasion of someone cooking: optionally against a recipe,
with notes, an outcome, a self-rating and (added alongside) attached photos. It
can be marked public so others can view and review it.
"""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import IntPrimaryKey, TimestampMixin, utcnow


class CookLog(IntPrimaryKey, TimestampMixin, Base):
    """A single logged cook in a user's journal."""

    __tablename__ = "cook_logs"

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    # Optional link to a recipe. If the recipe is deleted the log survives as a
    # free-form entry, so the reference is cleared rather than cascaded.
    recipe_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("recipes.id", ondelete="SET NULL"), nullable=True, index=True
    )
    # A label, used mainly for free-form cooks with no linked recipe.
    title: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    # A short qualitative result, e.g. "great", "ok", "needs work".
    outcome: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    self_rating: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)

    is_finished: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    is_public: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow
    )
    finished_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    user: Mapped["User"] = relationship()  # noqa: F821
    recipe: Mapped[Optional["Recipe"]] = relationship()  # noqa: F821
    photos: Mapped[list["CookLogPhoto"]] = relationship(  # noqa: F821
        cascade="all, delete-orphan",
        order_by="CookLogPhoto.position",
        passive_deletes=True,
    )

    @property
    def display_title(self) -> str:
        """A human label for the cook, falling back to the recipe title."""

        if self.title:
            return self.title
        if self.recipe is not None:
            return self.recipe.title
        return "Untitled cook"

    def __repr__(self) -> str:  # pragma: no cover - debug aid
        return f"<CookLog id={self.id} user={self.user_id} finished={self.is_finished}>"
