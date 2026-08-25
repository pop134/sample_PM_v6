"""Follow relationships and the personalised activity feed."""

from __future__ import annotations

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.deps import current_user, page_params
from app.core.database import get_db
from app.core.pagination import PageParams
from app.models.user import User
from app.schemas.social import (
    FeedItem,
    FeedPage,
    FollowState,
    PersonPage,
    PersonRead,
)
from app.services import social as social_service

router = APIRouter(tags=["social"])


def _state(db: Session, viewer: User | None, user_id: int) -> FollowState:
    followers, following_count = social_service.counts(db, user_id)
    return FollowState(
        user_id=user_id,
        following=social_service.is_following(db, viewer, user_id),
        followers=followers,
        following_count=following_count,
    )


@router.post("/users/{user_id}/follow", response_model=FollowState)
def follow_user(
    user_id: int,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
) -> FollowState:
    social_service.follow(db, user, user_id)
    return _state(db, user, user_id)


@router.delete("/users/{user_id}/follow", response_model=FollowState)
def unfollow_user(
    user_id: int,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
) -> FollowState:
    social_service.unfollow(db, user, user_id)
    return _state(db, user, user_id)


@router.get("/users/{user_id}/followers", response_model=PersonPage)
def followers(
    user_id: int,
    params: PageParams = Depends(page_params),
    db: Session = Depends(get_db),
) -> PersonPage:
    page = social_service.list_followers(db, user_id, params)
    return PersonPage(
        items=[PersonRead.model_validate(row) for row in page.items],
        total=page.total,
        page=page.page,
        size=page.size,
    )


@router.get("/users/{user_id}/following", response_model=PersonPage)
def following(
    user_id: int,
    params: PageParams = Depends(page_params),
    db: Session = Depends(get_db),
) -> PersonPage:
    page = social_service.list_following(db, user_id, params)
    return PersonPage(
        items=[PersonRead.model_validate(row) for row in page.items],
        total=page.total,
        page=page.page,
        size=page.size,
    )


@router.get("/feed", response_model=FeedPage)
def feed(
    params: PageParams = Depends(page_params),
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
) -> FeedPage:
    page = social_service.feed(db, user, params)
    return FeedPage(
        items=[FeedItem.from_model(log) for log in page.items],
        total=page.total,
        page=page.page,
        size=page.size,
    )


@router.get("/discover/people", response_model=list[PersonRead], status_code=status.HTTP_200_OK)
def discover_people(
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
) -> list[PersonRead]:
    return [
        PersonRead.model_validate(person)
        for person in social_service.suggestions(db, user)
    ]
