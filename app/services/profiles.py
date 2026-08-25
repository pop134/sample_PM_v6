"""Profile business logic."""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.core.errors import NotFoundError
from app.models.user import Profile, User
from app.repositories.user import UserRepository
from app.schemas.user import ProfileUpdate
from app.services import search as search_service


def get_own_profile(db: Session, user: User) -> Profile:
    """Return the user's profile, creating an empty one if it is missing."""

    if user.profile is None:
        user.profile = Profile()
        db.commit()
        db.refresh(user)
    return user.profile


def get_public_profile(db: Session, user_id: int) -> tuple[User, Profile]:
    """Return the account and profile for ``user_id`` (public view)."""

    user = UserRepository(db).get(user_id)
    if user is None or not user.is_active:
        raise NotFoundError("No such user.")
    if user.profile is None:
        user.profile = Profile()
        db.commit()
        db.refresh(user)
    return user, user.profile


def update_own_profile(db: Session, user: User, data: ProfileUpdate) -> Profile:
    """Apply a partial update to the current user's profile.

    Only fields present in the request are changed; ``preferences`` is merged
    with any existing settings rather than replaced wholesale.
    """

    profile = get_own_profile(db, user)
    changes = data.model_dump(exclude_unset=True)

    if "preferences" in changes:
        incoming = changes.pop("preferences")
        merged = dict(profile.preferences or {})
        if incoming is None:
            merged = {}
        else:
            merged.update(incoming)
        profile.preferences = merged

    for field, value in changes.items():
        setattr(profile, field, value)

    # Display name and bio are searchable, so the index follows the edit.
    search_service.index_user(db, user)
    db.commit()
    db.refresh(profile)
    return profile
