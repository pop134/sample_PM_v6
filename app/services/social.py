"""Following people and building the feed that follows from it."""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.core.errors import NotFoundError, ValidationError
from app.core.pagination import Page, PageParams
from app.models.cook_log import CookLog
from app.models.follow import Follow
from app.models.user import User
from app.repositories.follow import FollowRepository
from app.repositories.user import UserRepository


def _target(db: Session, user_id: int) -> User:
    target = UserRepository(db).get(user_id)
    if target is None or not target.is_active:
        raise NotFoundError("No such person.")
    return target


def follow(db: Session, follower: User, user_id: int) -> Follow:
    """Follow someone. Following again is a no-op, not a conflict."""

    target = _target(db, user_id)
    if target.id == follower.id:
        raise ValidationError("You cannot follow yourself.")

    follows = FollowRepository(db)
    existing = follows.get_pair(follower.id, target.id)
    if existing is not None:
        # Idempotent on purpose: a double-tapped follow button on a phone
        # should not produce an error the reader has to understand.
        return existing

    relationship = Follow(follower_id=follower.id, followee_id=target.id)
    follows.add(relationship)
    db.commit()
    db.refresh(relationship)
    return relationship


def unfollow(db: Session, follower: User, user_id: int) -> None:
    """Stop following someone. Unfollowing a stranger is not an error."""

    follows = FollowRepository(db)
    existing = follows.get_pair(follower.id, user_id)
    if existing is None:
        return
    follows.delete(existing)
    db.commit()


def is_following(db: Session, follower: User | None, user_id: int) -> bool:
    if follower is None:
        return False
    return FollowRepository(db).get_pair(follower.id, user_id) is not None


def counts(db: Session, user_id: int) -> tuple[int, int]:
    """Return (followers, following) for a user."""

    follows = FollowRepository(db)
    return follows.count_followers(user_id), follows.count_following(user_id)


def list_followers(db: Session, user_id: int, params: PageParams) -> Page[User]:
    _target(db, user_id)
    return FollowRepository(db).list_followers(user_id, params)


def list_following(db: Session, user_id: int, params: PageParams) -> Page[User]:
    _target(db, user_id)
    return FollowRepository(db).list_following(user_id, params)


def feed(db: Session, viewer: User, params: PageParams) -> Page[CookLog]:
    """The viewer's personalised feed: public cooks by people they follow.

    Only public cooks appear. Following someone grants no access to their
    private journal, which is the whole reason the two flags are separate.
    """

    return FollowRepository(db).feed(viewer.id, params)


def suggestions(db: Session, viewer: User, limit: int = 5) -> list[User]:
    """People the viewer might follow, most-followed first."""

    return FollowRepository(db).suggestions(viewer.id, limit)
