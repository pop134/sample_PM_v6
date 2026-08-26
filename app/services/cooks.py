"""Cooking journal business logic."""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.core.errors import NotFoundError
from app.core.pagination import Page, PageParams
from app.models.base import utcnow
from app.models.cook_log import CookLog
from app.models.cook_log_photo import CookLogPhoto
from app.models.user import User
from app.repositories.cook_log import CookLogRepository
from app.repositories.media import MediaRepository
from app.schemas.cook import CookStart, CookUpdate
from app.services import recipes as recipes_service


def start_cook(db: Session, user: User, data: CookStart) -> CookLog:
    """Begin a new cook, optionally against a recipe the user can see."""

    if data.recipe_id is not None:
        # Raises NotFound if the recipe is missing or a hidden draft.
        recipes_service.get_visible_recipe(db, data.recipe_id, user)

    log = CookLog(
        user_id=user.id,
        recipe_id=data.recipe_id,
        title=data.title,
        notes=data.notes,
        started_at=utcnow(),
    )
    CookLogRepository(db).add(log)
    db.commit()
    db.refresh(log)
    return log


def get_own_log(db: Session, user: User, log_id: int) -> CookLog:
    log = CookLogRepository(db).get_for_user(log_id, user.id)
    if log is None:
        raise NotFoundError("No such cook.")
    return log


def get_visible_log(db: Session, viewer: User | None, log_id: int) -> CookLog:
    """Return a cook the viewer is allowed to see.

    Owners see their own entries whatever their visibility; everyone else sees
    only the ones shared publicly. A private entry answers as missing rather
    than forbidden, so its URL never confirms that it exists.
    """

    log = CookLogRepository(db).get(log_id)
    if log is None:
        raise NotFoundError("No such cook.")
    if log.is_public or (viewer is not None and log.user_id == viewer.id):
        return log
    raise NotFoundError("No such cook.")


def list_history(db: Session, user: User, params: PageParams) -> Page[CookLog]:
    return CookLogRepository(db).list_for_user(user.id, params)


def list_public_for_user(db: Session, user_id: int, params: PageParams) -> Page[CookLog]:
    """A person's public cooks, newest first, for their page.

    Separate from ``list_history`` because that one is the owner's private
    journal; sharing an implementation would risk a visibility bug the day
    somebody adds a filter to it.
    """

    return CookLogRepository(db).list_public_for_user(user_id, params)


def update_log(db: Session, user: User, log_id: int, data: CookUpdate) -> CookLog:
    log = get_own_log(db, user, log_id)
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(log, field, value)
    db.commit()
    db.refresh(log)
    return log


def finish_cook(db: Session, user: User, log_id: int) -> CookLog:
    """Mark a cook finished (idempotent), stamping the finish time."""

    log = get_own_log(db, user, log_id)
    if not log.is_finished:
        log.is_finished = True
        log.finished_at = utcnow()
        db.commit()
        db.refresh(log)
    return log


def attach_photo(db: Session, user: User, log_id: int, media_id: int) -> CookLog:
    """Attach one of the user's photos to their cook (idempotent)."""

    log = get_own_log(db, user, log_id)
    asset = MediaRepository(db).get_for_owner(media_id, user.id)
    if asset is None:
        raise NotFoundError("No such photo.")

    if not any(p.media_id == media_id for p in log.photos):
        log.photos.append(
            CookLogPhoto(media_id=media_id, position=len(log.photos))
        )
        db.commit()
        db.refresh(log)
    return log


def detach_photo(db: Session, user: User, log_id: int, media_id: int) -> CookLog:
    log = get_own_log(db, user, log_id)
    remaining = [p for p in log.photos if p.media_id != media_id]
    if len(remaining) == len(log.photos):
        raise NotFoundError("That photo is not attached to this cook.")
    log.photos = remaining
    for index, link in enumerate(log.photos):
        link.position = index
    db.commit()
    db.refresh(log)
    return log
