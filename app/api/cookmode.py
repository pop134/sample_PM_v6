"""Guided cook-mode endpoints (serve steps and start; progress follows)."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import current_user, optional_current_user
from app.core.database import get_db
from app.models.user import User
from app.schemas.cookmode import CookModeState, CookStep
from app.services import cookmode as cookmode_service

router = APIRouter(prefix="/recipes/{recipe_id}/cook", tags=["cook-mode"])


@router.get("/steps", response_model=list[CookStep])
def cook_steps(
    recipe_id: int,
    user: User | None = Depends(optional_current_user),
    db: Session = Depends(get_db),
) -> list[CookStep]:
    return cookmode_service.list_steps(db, recipe_id, user)


@router.post("/start", response_model=CookModeState)
def start_cook(
    recipe_id: int,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
) -> CookModeState:
    return cookmode_service.start(db, user, recipe_id)


@router.get("", response_model=CookModeState)
def cook_state(
    recipe_id: int,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
) -> CookModeState:
    return cookmode_service.get_state(db, user, recipe_id)


@router.post("/advance", response_model=CookModeState)
def advance_cook(
    recipe_id: int,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
) -> CookModeState:
    return cookmode_service.advance(db, user, recipe_id)


@router.post("/back", response_model=CookModeState)
def back_cook(
    recipe_id: int,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
) -> CookModeState:
    return cookmode_service.go_back(db, user, recipe_id)


@router.post("/finish", response_model=CookModeState)
def finish_cook(
    recipe_id: int,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
) -> CookModeState:
    return cookmode_service.finish(db, user, recipe_id)
