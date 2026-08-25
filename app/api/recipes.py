"""Recipe endpoints (create/read/list here; update/delete follow)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.deps import current_user, optional_current_user, page_params
from app.core.database import get_db
from app.core.pagination import PageParams
from app.models.user import User
from app.schemas.recipe import (
    RecipeCreate,
    RecipePage,
    RecipeRead,
    RecipeSummary,
    RecipeUpdate,
    ScaledRecipe,
)
from app.services import recipes as recipes_service
from app.services import scaling as scaling_service

router = APIRouter(prefix="/recipes", tags=["recipes"])


def _page(page) -> RecipePage:
    return RecipePage(
        items=[RecipeSummary.model_validate(r) for r in page.items],
        total=page.total,
        page=page.page,
        size=page.size,
    )


@router.post("", response_model=RecipeRead, status_code=status.HTTP_201_CREATED)
def create_recipe(
    data: RecipeCreate,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
) -> RecipeRead:
    recipe = recipes_service.create_recipe(db, user, data)
    return RecipeRead.from_model(recipe)


@router.get("", response_model=RecipePage)
def list_recipes(
    params: PageParams = Depends(page_params),
    db: Session = Depends(get_db),
) -> RecipePage:
    return _page(recipes_service.list_published(db, params))


@router.get("/mine", response_model=RecipePage)
def list_my_recipes(
    params: PageParams = Depends(page_params),
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
) -> RecipePage:
    return _page(recipes_service.list_owned(db, user, params))


@router.get("/{recipe_id}", response_model=RecipeRead)
def get_recipe(
    recipe_id: int,
    user: User | None = Depends(optional_current_user),
    db: Session = Depends(get_db),
) -> RecipeRead:
    recipe = recipes_service.get_visible_recipe(db, recipe_id, user)
    return RecipeRead.from_model(recipe)


@router.get("/{recipe_id}/scaled", response_model=ScaledRecipe)
def scaled_recipe(
    recipe_id: int,
    servings: int = Query(..., ge=1),
    system: str | None = Query(None),
    user: User | None = Depends(optional_current_user),
    db: Session = Depends(get_db),
) -> ScaledRecipe:
    return scaling_service.scale_recipe(db, recipe_id, user, servings, system)


@router.put("/{recipe_id}", response_model=RecipeRead)
def update_recipe(
    recipe_id: int,
    data: RecipeUpdate,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
) -> RecipeRead:
    recipe = recipes_service.update_recipe(db, recipe_id, user, data)
    return RecipeRead.from_model(recipe)


@router.delete("/{recipe_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_recipe(
    recipe_id: int,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
) -> None:
    recipes_service.delete_recipe(db, recipe_id, user)
