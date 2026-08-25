"""Attach and detach photos on recipes."""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.core.errors import NotFoundError, PermissionError
from app.models.recipe import Recipe
from app.models.recipe_photo import RecipePhoto
from app.models.user import User
from app.repositories.media import MediaRepository
from app.repositories.recipe import RecipeRepository


def _owned_recipe(db: Session, recipe_id: int, owner: User) -> Recipe:
    recipe = RecipeRepository(db).get(recipe_id)
    if recipe is None:
        raise NotFoundError("No such recipe.")
    if recipe.owner_id != owner.id:
        raise PermissionError("You can only change your own recipes.")
    return recipe


def attach_photo(db: Session, owner: User, recipe_id: int, media_id: int) -> RecipePhoto:
    """Attach one of the owner's photos to their recipe (idempotent)."""

    recipe = _owned_recipe(db, recipe_id, owner)
    asset = MediaRepository(db).get_for_owner(media_id, owner.id)
    if asset is None:
        raise NotFoundError("No such photo.")

    for existing in recipe.photos:
        if existing.media_id == media_id:
            return existing

    position = len(recipe.photos)
    link = RecipePhoto(recipe_id=recipe.id, media_id=media_id, position=position)
    recipe.photos.append(link)
    db.commit()
    db.refresh(link)
    return link


def detach_photo(db: Session, owner: User, recipe_id: int, media_id: int) -> None:
    recipe = _owned_recipe(db, recipe_id, owner)
    remaining = [p for p in recipe.photos if p.media_id != media_id]
    if len(remaining) == len(recipe.photos):
        raise NotFoundError("That photo is not attached to this recipe.")
    # Reindex positions after removal so ordering stays contiguous.
    recipe.photos = remaining
    for index, link in enumerate(recipe.photos):
        link.position = index
    db.commit()
