"""Data-access helpers for the cooking journal."""

from __future__ import annotations

from sqlalchemy import func, select

from app.core.pagination import Page, PageParams
from app.models.cook_log import CookLog
from app.repositories.base import Repository


class CookLogRepository(Repository[CookLog]):
    model = CookLog

    def list_for_user(self, user_id: int, params: PageParams) -> Page[CookLog]:
        """Return a user's cook logs, most recently started first."""

        total = self.session.scalar(
            select(func.count()).select_from(CookLog).where(CookLog.user_id == user_id)
        )
        rows = self.session.scalars(
            select(CookLog)
            .where(CookLog.user_id == user_id)
            .order_by(CookLog.started_at.desc(), CookLog.id.desc())
            .offset(params.offset)
            .limit(params.limit)
        ).all()
        return Page.create(items=list(rows), total=total or 0, params=params)

    def list_public_for_user(self, user_id: int, params: PageParams) -> Page[CookLog]:
        """Return only the cooks this user has shared, most recent first."""

        conditions = (CookLog.user_id == user_id, CookLog.is_public.is_(True))
        total = self.session.scalar(
            select(func.count()).select_from(CookLog).where(*conditions)
        )
        rows = self.session.scalars(
            select(CookLog)
            .where(*conditions)
            .order_by(CookLog.started_at.desc(), CookLog.id.desc())
            .offset(params.offset)
            .limit(params.limit)
        ).all()
        return Page.create(items=list(rows), total=total or 0, params=params)

    def get_for_user(self, log_id: int, user_id: int) -> CookLog | None:
        return self.session.scalar(
            select(CookLog).where(CookLog.id == log_id, CookLog.user_id == user_id)
        )
