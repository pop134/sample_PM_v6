"""Moderation and abuse-reporting endpoints (reporting to start)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.deps import current_staff, current_user, page_params
from app.core.database import get_db
from app.core.pagination import PageParams
from app.models.user import User
from app.schemas.report import ReportCreate, ReportPage, ReportRead, ReportResolve
from app.services import moderation as moderation_service

router = APIRouter(tags=["moderation"])


@router.post(
    "/reviews/{review_id}/report",
    response_model=ReportRead,
    status_code=status.HTTP_201_CREATED,
)
def report_review(
    review_id: int,
    data: ReportCreate,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
) -> ReportRead:
    report = moderation_service.report_review(db, user, review_id, data)
    return ReportRead.model_validate(report)


@router.get("/moderation/reports", response_model=ReportPage)
def list_reports(
    params: PageParams = Depends(page_params),
    staff: User = Depends(current_staff),
    db: Session = Depends(get_db),
) -> ReportPage:
    page = moderation_service.list_open_reports(db, params)
    return ReportPage(
        items=[ReportRead.model_validate(r) for r in page.items],
        total=page.total,
        page=page.page,
        size=page.size,
    )


@router.post("/moderation/reports/{report_id}/resolve", response_model=ReportRead)
def resolve_report(
    report_id: int,
    data: ReportResolve,
    staff: User = Depends(current_staff),
    db: Session = Depends(get_db),
) -> ReportRead:
    report = moderation_service.resolve_report(db, report_id, data.action, data.note)
    return ReportRead.model_validate(report)
