"""Server-rendered recipe screens (browse to start; detail follows)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query, Request
from fastapi.responses import HTMLResponse
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.errors import NotFoundError
from app.core.pagination import resolve_page_params
from app.models.user import User
from app.services import recipes as recipes_service
from app.web.auth import optional_web_user
from app.web.templating import render

router = APIRouter(tags=["web"])


@router.get("/recipes", response_class=HTMLResponse)
def browse_recipes(
    request: Request,
    page: int = Query(1, ge=1),
    user: User | None = Depends(optional_web_user),
    db: Session = Depends(get_db),
) -> HTMLResponse:
    params = resolve_page_params(page=page, size=12)
    result = recipes_service.list_published(db, params)
    return render(
        request,
        "recipes_list.html",
        {"current_user": user, "page": result},
    )


@router.get("/recipes/{recipe_id}", response_class=HTMLResponse)
def recipe_detail(
    request: Request,
    recipe_id: int,
    user: User | None = Depends(optional_web_user),
    db: Session = Depends(get_db),
) -> HTMLResponse:
    try:
        recipe = recipes_service.get_visible_recipe(db, recipe_id, user)
    except NotFoundError:
        return render(
            request,
            "not_found.html",
            {"current_user": user, "message": "That recipe could not be found."},
            status_code=404,
        )
    is_owner = user is not None and recipe.owner_id == user.id
    return render(
        request,
        "recipe_detail.html",
        {"current_user": user, "recipe": recipe, "is_owner": is_owner},
    )
