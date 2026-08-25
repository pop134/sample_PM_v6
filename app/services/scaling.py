"""Scale recipe ingredients by serving count and optional unit system."""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.core import units
from app.core.errors import ValidationError
from app.models.user import User
from app.schemas.recipe import ScaledIngredient, ScaledRecipe
from app.services.recipes import get_visible_recipe


def _round(value: float) -> float:
    # Two decimals is plenty for kitchen quantities and avoids float noise.
    return round(value, 2)


def scale_recipe(
    db: Session,
    recipe_id: int,
    viewer: User | None,
    servings: int,
    system: str | None = None,
) -> ScaledRecipe:
    if servings < 1:
        raise ValidationError("Servings must be at least 1.")
    if system is not None and system not in (units.METRIC, units.IMPERIAL):
        raise ValidationError("System must be 'metric' or 'imperial'.")

    recipe = get_visible_recipe(db, recipe_id, viewer)
    base = recipe.servings or 1
    factor = servings / base

    scaled: list[ScaledIngredient] = []
    for item in recipe.ingredients:
        quantity = item.quantity
        unit = item.unit
        if quantity is not None:
            quantity = quantity * factor
            if system is not None and units.is_convertible(unit):
                quantity, unit = units.to_system(quantity, unit, system)
            quantity = _round(quantity)
        scaled.append(ScaledIngredient(name=item.name, quantity=quantity, unit=unit))

    return ScaledRecipe(
        id=recipe.id,
        title=recipe.title,
        base_servings=base,
        servings=servings,
        system=system,
        ingredients=scaled,
    )
