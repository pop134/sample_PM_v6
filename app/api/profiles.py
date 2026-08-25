"""Profile endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import current_user
from app.core.database import get_db
from app.models.user import User
from app.schemas.user import ProfileRead, ProfileUpdate, PublicProfile
from app.services import profiles as profiles_service

router = APIRouter(tags=["profiles"])


@router.get("/me/profile", response_model=ProfileRead)
def read_own_profile(
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
) -> ProfileRead:
    profile = profiles_service.get_own_profile(db, user)
    return ProfileRead.model_validate(profile)


@router.patch("/me/profile", response_model=ProfileRead)
def update_own_profile(
    data: ProfileUpdate,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
) -> ProfileRead:
    profile = profiles_service.update_own_profile(db, user, data)
    return ProfileRead.model_validate(profile)


@router.get("/users/{user_id}/profile", response_model=PublicProfile)
def read_public_profile(
    user_id: int,
    db: Session = Depends(get_db),
) -> PublicProfile:
    user, profile = profiles_service.get_public_profile(db, user_id)
    return PublicProfile(
        user_id=user.id,
        username=user.username,
        display_name=profile.display_name,
        bio=profile.bio,
        avatar_ref=profile.avatar_ref,
    )
