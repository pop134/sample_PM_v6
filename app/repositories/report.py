"""Data-access helpers for abuse reports."""

from __future__ import annotations

from sqlalchemy import func, select

from app.core.pagination import Page, PageParams
from app.models.report import STATUS_OPEN, Report
from app.repositories.base import Repository


class ReportRepository(Repository[Report]):
    model = Report

    def get_by_review_and_reporter(self, review_id: int, reporter_id: int) -> Report | None:
        return self.session.scalar(
            select(Report).where(
                Report.review_id == review_id,
                Report.reporter_id == reporter_id,
            )
        )

    def list_open(self, params: PageParams) -> Page[Report]:
        """Return open reports for the moderation queue, oldest first."""

        total = self.session.scalar(
            select(func.count()).select_from(Report).where(Report.status == STATUS_OPEN)
        )
        rows = self.session.scalars(
            select(Report)
            .where(Report.status == STATUS_OPEN)
            .order_by(Report.created_at.asc(), Report.id.asc())
            .offset(params.offset)
            .limit(params.limit)
        ).all()
        return Page.create(items=list(rows), total=total or 0, params=params)
