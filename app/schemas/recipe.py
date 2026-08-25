"""Request/response schemas for recipes."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator


class IngredientIn(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    quantity: float | None = Field(default=None, ge=0)
    unit: str | None = Field(default=None, max_length=50)


class StepIn(BaseModel):
    instruction: str = Field(min_length=1)
    duration_seconds: int | None = Field(default=None, ge=0)


class RecipeBase(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    description: str | None = None
    servings: int = Field(default=1, ge=1)
    is_published: bool = False
    ingredients: list[IngredientIn] = []
    steps: list[StepIn] = []
    tags: list[str] = []

    @field_validator("tags")
    @classmethod
    def _clean_tags(cls, value: list[str]) -> list[str]:
        seen: list[str] = []
        for tag in value:
            normalised = tag.strip().lower()
            if normalised and normalised not in seen:
                seen.append(normalised)
        return seen


class RecipeCreate(RecipeBase):
    """Payload for creating a recipe."""


class RecipeUpdate(RecipeBase):
    """Payload for replacing a recipe (full update)."""


class IngredientRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    name: str
    quantity: float | None = None
    unit: str | None = None
    position: int


class StepRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    instruction: str
    duration_seconds: int | None = None
    position: int


class RecipeSummary(BaseModel):
    """Compact recipe representation for listings."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    owner_id: int
    title: str
    servings: int
    is_published: bool
    created_at: datetime


class RecipePage(BaseModel):
    """A page of recipe summaries."""

    items: list[RecipeSummary]
    total: int
    page: int
    size: int


class ScaledIngredient(BaseModel):
    name: str
    quantity: float | None = None
    unit: str | None = None


class ScaledRecipe(BaseModel):
    """A recipe's ingredients scaled to a target serving count."""

    id: int
    title: str
    base_servings: int
    servings: int
    system: str | None = None
    ingredients: list[ScaledIngredient] = []


class RecipeRead(RecipeSummary):
    """Full recipe representation."""

    description: str | None = None
    ingredients: list[IngredientRead] = []
    steps: list[StepRead] = []
    tags: list[str] = []

    @classmethod
    def from_model(cls, recipe) -> "RecipeRead":
        return cls(
            id=recipe.id,
            owner_id=recipe.owner_id,
            title=recipe.title,
            servings=recipe.servings,
            is_published=recipe.is_published,
            created_at=recipe.created_at,
            description=recipe.description,
            ingredients=[IngredientRead.model_validate(i) for i in recipe.ingredients],
            steps=[StepRead.model_validate(s) for s in recipe.steps],
            tags=[t.name for t in recipe.tags],
        )
