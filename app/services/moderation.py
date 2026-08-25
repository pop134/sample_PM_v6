"""Moderation and abuse-reporting business logic (reporting to start)."""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.core.errors import (
    ConflictError,
    NotFoundError,
    PermissionError,
    ValidationError,
)
from app.core.pagination import Page, PageParams
from app.models.report import STATUS_DISMISSED, STATUS_OPEN, STATUS_RESOLVED, Report
from app.models.user import User
from app.repositories.report import ReportRepository
from app.repositories.review import ReviewRepository
from app.schemas.report import ReportCreate


def report_review(db: Session, reporter: User, review_id: int, data: ReportCreate) -> Report:
    """File a report against a review (once per reporter)."""

    review = ReviewRepository(db).get(review_id)
    if review is None:
        raise NotFoundError("No such review.")
    if review.reviewer_id == reporter.id:
        raise PermissionError("You cannot report your own review.")

    reports = ReportRepository(db)
    if reports.get_by_review_and_reporter(review_id, reporter.id) is not None:
        raise ConflictError("You have already reported this review.")

    report = Report(review_id=review_id, reporter_id=reporter.id, reason=data.reason)
    reports.add(report)
    db.commit()
    db.refresh(report)
    return report


def list_open_reports(db: Session, params: PageParams) -> Page[Report]:
    """Return the moderation queue of open reports (moderator use)."""

    return ReportRepository(db).list_open(params)


def resolve_report(
    db: Session, report_id: int, action: str, note: str | None = None
) -> Report:
    """Resolve a report by hiding the review or dismissing the report.

    ``action`` is "hide" (withdraw the review from public view and mark the
    report resolved) or "dismiss" (leave the review, mark the report dismissed).
    """

    report = ReportRepository(db).get(report_id)
    if report is None:
        raise NotFoundError("No such report.")
    if report.status != STATUS_OPEN:
        raise ConflictError("This report has already been handled.")

    if action == "hide":
        review = ReviewRepository(db).get(report.review_id)
        if review is not None:
            review.is_hidden = True
        report.status = STATUS_RESOLVED
    elif action == "dismiss":
        report.status = STATUS_DISMISSED
    else:
        raise ValidationError("Action must be 'hide' or 'dismiss'.")

    report.resolution_note = note
    db.commit()
    db.refresh(report)
    return report
