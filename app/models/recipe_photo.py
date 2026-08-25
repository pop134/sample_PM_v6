"""Association between a recipe and the photos attached to it."""

from __future__ import annotations

from sqlalchemy import ForeignKey, Integer, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import IntPrimaryKey


class RecipePhoto(IntPrimaryKey, Base):
    """A photo attached to a recipe, in display order."""

    __tablename__ = "recipe_photos"
    __table_args__ = (
        UniqueConstraint("recipe_id", "media_id", name="uq_recipe_photo"),
    )

    recipe_id: Mapped[int] = mapped_column(
        ForeignKey("recipes.id", ondelete="CASCADE"), nullable=False, index=True
    )
    media_id: Mapped[int] = mapped_column(
        ForeignKey("media_assets.id", ondelete="CASCADE"), nullable=False, index=True
    )
    position: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    media: Mapped["MediaAsset"] = relationship()  # noqa: F821

    def __repr__(self) -> str:  # pragma: no cover - debug aid
        return f"<RecipePhoto recipe={self.recipe_id} media={self.media_id}>"
