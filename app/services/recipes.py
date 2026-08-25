"""Recipe business logic."""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.core.errors import NotFoundError, PermissionError
from app.core.pagination import Page, PageParams
from app.models.recipe import Ingredient, Recipe, RecipeStep
from app.models.user import User
from app.repositories.recipe import RecipeRepository, TagRepository
from app.schemas.recipe import RecipeCreate, RecipeUpdate
from app.models.search import ENTITY_RECIPE
from app.services import search as search_service


def _apply_children(db: Session, recipe: Recipe, data: RecipeCreate) -> None:
    """Replace a recipe's ingredients, steps and tags from a payload."""

    recipe.ingredients = [
        Ingredient(
            position=index,
            name=item.name,
            quantity=item.quantity,
            unit=item.unit,
        )
        for index, item in enumerate(data.ingredients)
    ]
    recipe.steps = [
        RecipeStep(
            position=index,
            instruction=step.instruction,
            duration_seconds=step.duration_seconds,
        )
        for index, step in enumerate(data.steps)
    ]
    tags = TagRepository(db)
    recipe.tags = [tags.get_or_create(name) for name in data.tags]


def _reindex(db: Session, recipe: Recipe) -> None:
    """Keep the search index in step with a saved recipe.

    Done here rather than in the routes so every path that writes a recipe --
    the API, the browser form, anything later -- updates the index by
    construction instead of by remembering to.
    """

    search_service.index_recipe(db, recipe)
    for tag in recipe.tags:
        search_service.index_tag(db, tag)


def create_recipe(db: Session, owner: User, data: RecipeCreate) -> Recipe:
    recipe = Recipe(
        owner_id=owner.id,
        title=data.title,
        description=data.description,
        servings=data.servings,
        is_published=data.is_published,
    )
    _apply_children(db, recipe, data)
    RecipeRepository(db).add(recipe)
    db.flush()
    _reindex(db, recipe)
    db.commit()
    db.refresh(recipe)
    return recipe


def get_visible_recipe(db: Session, recipe_id: int, viewer: User | None) -> Recipe:
    """Return a recipe the viewer is allowed to see.

    Published recipes are visible to everyone; unpublished recipes only to their
    owner. Anything else is reported as missing so drafts are not disclosed.
    """

    recipe = RecipeRepository(db).get(recipe_id)
    if recipe is None:
        raise NotFoundError("No such recipe.")
    if not recipe.is_published and (viewer is None or recipe.owner_id != viewer.id):
        raise NotFoundError("No such recipe.")
    return recipe


def list_published(db: Session, params: PageParams) -> Page[Recipe]:
    return RecipeRepository(db).list_published(params)


def list_owned(db: Session, owner: User, params: PageParams) -> Page[Recipe]:
    return RecipeRepository(db).list_for_owner(owner.id, params)


def _get_owned_recipe(db: Session, recipe_id: int, owner: User) -> Recipe:
    """Return a recipe that ``owner`` is allowed to modify."""

    recipe = RecipeRepository(db).get(recipe_id)
    if recipe is None:
        raise NotFoundError("No such recipe.")
    if recipe.owner_id != owner.id:
        raise PermissionError("You can only change your own recipes.")
    return recipe


def update_recipe(
    db: Session, recipe_id: int, owner: User, data: RecipeUpdate
) -> Recipe:
    """Replace a recipe's fields and children (owner only)."""

    recipe = _get_owned_recipe(db, recipe_id, owner)
    recipe.title = data.title
    recipe.description = data.description
    recipe.servings = data.servings
    recipe.is_published = data.is_published
    _apply_children(db, recipe, data)
    db.flush()
    _reindex(db, recipe)
    db.commit()
    db.refresh(recipe)
    return recipe


def delete_recipe(db: Session, recipe_id: int, owner: User) -> None:
    """Delete a recipe and its children (owner only)."""

    recipe = _get_owned_recipe(db, recipe_id, owner)
    search_service.remove_document(db, ENTITY_RECIPE, recipe.id)
    RecipeRepository(db).delete(recipe)
    db.commit()
