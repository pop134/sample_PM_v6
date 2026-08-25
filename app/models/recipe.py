"""Recipe ORM models.

A ``Recipe`` is owned by a user and is composed of ordered ingredients (added
here) and ordered steps and tags (added alongside). Quantities are stored as
plain numbers with a free-form unit so scaling and unit conversion can operate
on them later.
"""

from __future__ import annotations

from typing import Optional

from sqlalchemy import (
    Boolean,
    Column,
    Float,
    ForeignKey,
    Integer,
    String,
    Table,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import IntPrimaryKey, TimestampMixin

# Association between recipes and tags (a plain many-to-many link table).
recipe_tags = Table(
    "recipe_tags",
    Base.metadata,
    Column(
        "recipe_id",
        ForeignKey("recipes.id", ondelete="CASCADE"),
        primary_key=True,
    ),
    Column(
        "tag_id",
        ForeignKey("tags.id", ondelete="CASCADE"),
        primary_key=True,
    ),
)


class Recipe(IntPrimaryKey, TimestampMixin, Base):
    """A cookable recipe owned by a user."""

    __tablename__ = "recipes"

    owner_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    # Base number of servings the quantities below are written for.
    servings: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    is_published: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False
    )

    owner: Mapped["User"] = relationship()  # noqa: F821
    ingredients: Mapped[list["Ingredient"]] = relationship(
        back_populates="recipe",
        cascade="all, delete-orphan",
        order_by="Ingredient.position",
        passive_deletes=True,
    )
    steps: Mapped[list["RecipeStep"]] = relationship(
        back_populates="recipe",
        cascade="all, delete-orphan",
        order_by="RecipeStep.position",
        passive_deletes=True,
    )
    tags: Mapped[list["Tag"]] = relationship(
        secondary=recipe_tags,
        back_populates="recipes",
        order_by="Tag.name",
    )
    photos: Mapped[list["RecipePhoto"]] = relationship(  # noqa: F821
        cascade="all, delete-orphan",
        order_by="RecipePhoto.position",
        passive_deletes=True,
    )

    def __repr__(self) -> str:  # pragma: no cover - debug aid
        return f"<Recipe id={self.id} title={self.title!r}>"


class Ingredient(IntPrimaryKey, Base):
    """A single ingredient line belonging to a recipe."""

    __tablename__ = "ingredients"

    recipe_id: Mapped[int] = mapped_column(
        ForeignKey("recipes.id", ondelete="CASCADE"), nullable=False, index=True
    )
    # 0-based ordering within the recipe.
    position: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    quantity: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    unit: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)

    recipe: Mapped["Recipe"] = relationship(back_populates="ingredients")

    def __repr__(self) -> str:  # pragma: no cover - debug aid
        return f"<Ingredient id={self.id} name={self.name!r}>"


class RecipeStep(IntPrimaryKey, Base):
    """One ordered instruction step, optionally timed."""

    __tablename__ = "recipe_steps"

    recipe_id: Mapped[int] = mapped_column(
        ForeignKey("recipes.id", ondelete="CASCADE"), nullable=False, index=True
    )
    position: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    instruction: Mapped[str] = mapped_column(Text, nullable=False)
    # Optional countdown for this step, used by guided cook mode.
    duration_seconds: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)

    recipe: Mapped["Recipe"] = relationship(back_populates="steps")

    def __repr__(self) -> str:  # pragma: no cover - debug aid
        return f"<RecipeStep id={self.id} position={self.position}>"


class Tag(IntPrimaryKey, Base):
    """A normalised, reusable label applied to recipes."""

    __tablename__ = "tags"

    name: Mapped[str] = mapped_column(
        String(50), nullable=False, unique=True, index=True
    )

    recipes: Mapped[list["Recipe"]] = relationship(
        secondary=recipe_tags, back_populates="tags"
    )

    def __repr__(self) -> str:  # pragma: no cover - debug aid
        return f"<Tag id={self.id} name={self.name!r}>"
