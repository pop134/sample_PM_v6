"""Guided cook-mode progress.

Tracks how far a user has progressed through a recipe's ordered steps so they
can pause and resume a guided cook. One progress row exists per user + recipe.
"""

from __future__ import annotations

from sqlalchemy import Boolean, ForeignKey, Integer, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import IntPrimaryKey, TimestampMixin


class CookModeProgress(IntPrimaryKey, TimestampMixin, Base):
    """A user's position within a recipe's guided steps."""

    __tablename__ = "cook_mode_progress"
    __table_args__ = (
        UniqueConstraint("user_id", "recipe_id", name="uq_cookmode_user_recipe"),
    )

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    recipe_id: Mapped[int] = mapped_column(
        ForeignKey("recipes.id", ondelete="CASCADE"), nullable=False, index=True
    )
    # 0-based index of the step the user is currently on.
    current_step: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    is_finished: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    recipe: Mapped["Recipe"] = relationship()  # noqa: F821

    def __repr__(self) -> str:  # pragma: no cover - debug aid
        return (
            f"<CookModeProgress user={self.user_id} recipe={self.recipe_id} "
            f"step={self.current_step} finished={self.is_finished}>"
        )
