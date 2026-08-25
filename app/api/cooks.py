"""Cooking journal endpoints (logging here; photo attachments follow)."""

from __future__ import annotations

from fastapi import APIRouter, Body, Depends, status
from sqlalchemy.orm import Session

from app.api.deps import current_user, page_params
from app.core.database import get_db
from app.core.pagination import PageParams
from app.models.user import User
from app.schemas.cook import CookPage, CookRead, CookStart, CookSummary, CookUpdate
from app.services import cooks as cooks_service

router = APIRouter(prefix="/cooks", tags=["cooks"])


@router.post("", response_model=CookRead, status_code=status.HTTP_201_CREATED)
def start_cook(
    data: CookStart,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
) -> CookRead:
    return CookRead.from_model(cooks_service.start_cook(db, user, data))


@router.get("", response_model=CookPage)
def list_history(
    params: PageParams = Depends(page_params),
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
) -> CookPage:
    page = cooks_service.list_history(db, user, params)
    return CookPage(
        items=[CookSummary.from_model(log) for log in page.items],
        total=page.total,
        page=page.page,
        size=page.size,
    )


@router.get("/{log_id}", response_model=CookRead)
def get_cook(
    log_id: int,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
) -> CookRead:
    return CookRead.from_model(cooks_service.get_own_log(db, user, log_id))


@router.patch("/{log_id}", response_model=CookRead)
def update_cook(
    log_id: int,
    data: CookUpdate,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
) -> CookRead:
    return CookRead.from_model(cooks_service.update_log(db, user, log_id, data))


@router.post("/{log_id}/finish", response_model=CookRead)
def finish_cook(
    log_id: int,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
) -> CookRead:
    return CookRead.from_model(cooks_service.finish_cook(db, user, log_id))


@router.post("/{log_id}/photos", response_model=CookRead)
def attach_cook_photo(
    log_id: int,
    media_id: int = Body(..., embed=True),
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
) -> CookRead:
    return CookRead.from_model(cooks_service.attach_photo(db, user, log_id, media_id))


@router.delete("/{log_id}/photos/{media_id}", response_model=CookRead)
def detach_cook_photo(
    log_id: int,
    media_id: int,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
) -> CookRead:
    return CookRead.from_model(cooks_service.detach_photo(db, user, log_id, media_id))
