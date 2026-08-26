"""Data access for follow relationships and the feed they drive."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import func, select, tuple_

from app.core.pagination import Page, PageParams
from app.models.cook_log import CookLog
from app.models.follow import Follow
from app.models.review import Review
from app.models.user import User
from app.repositories.base import Repository


class FollowRepository(Repository[Follow]):
    model = Follow

    def get_pair(self, follower_id: int, followee_id: int) -> Follow | None:
        return self.session.scalar(
            select(Follow).where(
                Follow.follower_id == follower_id,
                Follow.followee_id == followee_id,
            )
        )

    def followee_ids(self, follower_id: int) -> list[int]:
        return list(
            self.session.scalars(
                select(Follow.followee_id).where(Follow.follower_id == follower_id)
            ).all()
        )

    def count_followers(self, user_id: int) -> int:
        return (
            self.session.scalar(
                select(func.count())
                .select_from(Follow)
                .where(Follow.followee_id == user_id)
            )
            or 0
        )

    def count_following(self, user_id: int) -> int:
        return (
            self.session.scalar(
                select(func.count())
                .select_from(Follow)
                .where(Follow.follower_id == user_id)
            )
            or 0
        )

    def _people_page(self, statement, params: PageParams) -> Page[User]:
        total = self.session.scalar(
            select(func.count()).select_from(statement.subquery())
        )
        rows = self.session.scalars(
            statement.order_by(User.username).offset(params.offset).limit(params.limit)
        ).all()
        return Page.create(items=list(rows), total=total or 0, params=params)

    def list_followers(self, user_id: int, params: PageParams) -> Page[User]:
        statement = (
            select(User)
            .join(Follow, Follow.follower_id == User.id)
            .where(Follow.followee_id == user_id)
        )
        return self._people_page(statement, params)

    def list_following(self, user_id: int, params: PageParams) -> Page[User]:
        statement = (
            select(User)
            .join(Follow, Follow.followee_id == User.id)
            .where(Follow.follower_id == user_id)
        )
        return self._people_page(statement, params)

    def _feed_base(self, follower_id: int):
        followees = select(Follow.followee_id).where(Follow.follower_id == follower_id)
        return select(CookLog).where(
            CookLog.user_id.in_(followees),
            CookLog.is_public.is_(True),
        )

    def feed_after(
        self, follower_id: int, limit: int, after: tuple[datetime, int] | None
    ) -> list[CookLog]:
        """Newest-first feed slice starting after a keyset position.

        Ordered by (started_at, id) so the tiebreak is total: two cooks logged
        in the same second still have one definite order, without which a
        cursor could skip or repeat a row.
        """

        statement = self._feed_base(follower_id)
        if after is not None:
            started_at, last_id = after
            # Bound as a datetime, not the cursor's text: the column's stored
            # representation is the driver's business, and comparing strings
            # against it silently orders by the wrong thing.
            statement = statement.where(
                tuple_(CookLog.started_at, CookLog.id) < (started_at, last_id)
            )
        return list(
            self.session.scalars(
                statement.order_by(CookLog.started_at.desc(), CookLog.id.desc()).limit(limit)
            ).all()
        )

    def feed_candidates(self, follower_id: int, limit: int) -> list[tuple[CookLog, int, float]]:
        """Recent feed items with their review count and mean rating.

        Ranking needs engagement figures, and fetching them per item would be
        one query per card. They are aggregated in the same statement instead.
        """

        followees = select(Follow.followee_id).where(Follow.follower_id == follower_id)
        statement = (
            select(
                CookLog,
                func.count(Review.id),
                func.coalesce(func.avg(Review.rating), 0.0),
            )
            .outerjoin(
                Review,
                (Review.cook_log_id == CookLog.id) & (Review.is_hidden.is_(False)),
            )
            .where(CookLog.user_id.in_(followees), CookLog.is_public.is_(True))
            .group_by(CookLog.id)
            .order_by(CookLog.started_at.desc(), CookLog.id.desc())
            .limit(limit)
        )
        return [(row[0], row[1] or 0, float(row[2] or 0.0)) for row in self.session.execute(statement)]

    def feed(self, follower_id: int, params: PageParams) -> Page[CookLog]:
        """Public cooks by the people this user follows, newest first."""

        followees = select(Follow.followee_id).where(Follow.follower_id == follower_id)
        statement = select(CookLog).where(
            CookLog.user_id.in_(followees),
            CookLog.is_public.is_(True),
        )
        total = self.session.scalar(
            select(func.count()).select_from(statement.subquery())
        )
        rows = self.session.scalars(
            statement.order_by(CookLog.started_at.desc(), CookLog.id.desc())
            .offset(params.offset)
            .limit(params.limit)
        ).all()
        return Page.create(items=list(rows), total=total or 0, params=params)

    def suggestions(self, user_id: int, limit: int) -> list[User]:
        """People worth following: not you, not already followed, most followed first."""

        already = select(Follow.followee_id).where(Follow.follower_id == user_id)
        follower_count = (
            select(Follow.followee_id, func.count().label("followers"))
            .group_by(Follow.followee_id)
            .subquery()
        )
        statement = (
            select(User)
            .outerjoin(follower_count, follower_count.c.followee_id == User.id)
            .where(User.id != user_id, User.id.not_in(already), User.is_active.is_(True))
            .order_by(func.coalesce(follower_count.c.followers, 0).desc(), User.username)
            .limit(limit)
        )
        return list(self.session.scalars(statement).all())
