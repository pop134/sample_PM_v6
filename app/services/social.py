"""Following people and building the feed that follows from it."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy.orm import Session

from app.core.errors import NotFoundError, ValidationError
from app.core.pagination import (
    CursorPage,
    Page,
    PageParams,
    decode_cursor,
    encode_cursor,
)
from app.core.ranking import rank_score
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


SORT_RECENT = "recent"
SORT_TOP = "top"
SORT_ORDERS = (SORT_RECENT, SORT_TOP)

# How many recent items ranking considers. Exponential decay means anything
# older than a handful of half-lives cannot outrank a fresh item whatever its
# engagement, so scoring beyond this window would change no answer while
# making every page load proportional to the whole feed.
RANK_WINDOW = 200


def _cursor_for(log: CookLog) -> str:
    return encode_cursor(log.started_at.isoformat(), log.id)


def _keyset_position(cursor: str | None) -> tuple[datetime, int] | None:
    """Turn a cursor back into the (timestamp, id) pair the query compares on.

    A cursor whose timestamp will not parse restarts from the top rather than
    failing, same as one that will not decode at all.
    """

    decoded = decode_cursor(cursor)
    if decoded is None:
        return None
    raw, last_id = decoded
    try:
        return datetime.fromisoformat(raw), last_id
    except ValueError:
        return None


def feed_slice(
    db: Session,
    viewer: User,
    *,
    size: int,
    sort: str = SORT_RECENT,
    cursor: str | None = None,
) -> CursorPage[CookLog]:
    """One slice of the feed, ordered by recency or by rank.

    Recency uses keyset paging, so page cost does not grow with depth and a
    cook logged while somebody is reading cannot shift a row across a page
    boundary and be shown twice.
    """

    if sort == SORT_TOP:
        return _ranked_slice(db, viewer, size=size, cursor=cursor)

    after = _keyset_position(cursor)
    # Fetch one extra to learn whether a further page exists without counting.
    rows = FollowRepository(db).feed_after(viewer.id, size + 1, after)
    items = rows[:size]
    next_cursor = _cursor_for(items[-1]) if len(rows) > size and items else None
    return CursorPage(items=items, next_cursor=next_cursor)


def _ranked_slice(
    db: Session, viewer: User, *, size: int, cursor: str | None
) -> CursorPage[CookLog]:
    """Rank a bounded window of recent items and page through the result.

    Scores decay exponentially with age and cannot be expressed portably in
    SQL, so they are computed here over the most recent ``RANK_WINDOW`` items.
    The cursor is an offset into that ranked window rather than a keyset
    position, which is honest about what it is: ranking is a view of recent
    activity, not of the whole archive.
    """

    candidates = FollowRepository(db).feed_candidates(viewer.id, RANK_WINDOW)
    scored = sorted(
        (
            (
                rank_score(
                    log.started_at,
                    review_count=review_count,
                    average_rating=average,
                    photo_count=len(log.photos),
                ),
                log,
            )
            for log, review_count, average in candidates
        ),
        key=lambda pair: (-pair[0], -pair[1].id),
    )

    position = decode_cursor(cursor)
    start = position[1] if position and position[0] == SORT_TOP else 0
    window = scored[start : start + size]
    items = [log for _, log in window]
    has_more = start + size < len(scored)
    next_cursor = encode_cursor(SORT_TOP, start + size) if has_more else None
    return CursorPage(items=items, next_cursor=next_cursor)


def suggestions(db: Session, viewer: User, limit: int = 5) -> list[User]:
    """People the viewer might follow, most-followed first."""

    return FollowRepository(db).suggestions(viewer.id, limit)
