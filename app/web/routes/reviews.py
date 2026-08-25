"""Server-rendered review composing and abuse reporting.

Every handler here posts and redirects back to the cook page, so the browser
never holds a resubmittable POST and the reader stays where they were.

Feedback travels as a short *code* in the query string, not the message text.
Carrying the text would let anyone hand out a link that made the page display
whatever sentence they chose; a code that is not in ``MESSAGES`` simply renders
nothing.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.errors import AppError, ConflictError
from app.models.user import User
from app.schemas.report import ReportCreate
from app.schemas.review import ReviewCreate, ReviewUpdate
from app.services import moderation as moderation_service
from app.services import reviews as reviews_service
from app.web.auth import optional_web_user

router = APIRouter(tags=["web"])

# Codes the cook page knows how to render. Anything else is ignored.
MESSAGES: dict[str, str] = {
    "posted": "Thanks for your review.",
    "updated": "Your review was updated.",
    "removed": "Your review was removed.",
    "reported": "Thanks — a moderator will take a look.",
    "rating-required": "Choose a star rating.",
    "reason-required": "Say briefly what is wrong with it.",
    "already-reviewed": "You have already reviewed this cook — edit yours below.",
    "already-reported": "You have already reported this review.",
    "not-allowed": "That is not something you can do here.",
}


def _back(cook_id: int, *, notice: str | None = None, error: str | None = None):
    """Redirect to the cook's review section, optionally with a message code."""

    target = f"/cooks/{cook_id}"
    if notice:
        target += f"?notice={notice}"
    elif error:
        target += f"?error={error}"
    return RedirectResponse(f"{target}#reviews", status_code=303)


def _error_code(exc: AppError) -> str:
    """Map a service failure onto a code the page can render."""

    if isinstance(exc, ConflictError):
        return "already-reported" if "reported" in exc.message else "already-reviewed"
    return "not-allowed"


def _sign_in_first(request: Request):
    return RedirectResponse(f"/login?next={request.url.path}", status_code=303)


@router.post("/cooks/{cook_id}/reviews")
def submit_review(
    request: Request,
    cook_id: int,
    rating: str = Form(""),
    comment: str = Form(""),
    user: User | None = Depends(optional_web_user),
    db: Session = Depends(get_db),
):
    if user is None:
        return _sign_in_first(request)
    if not rating.strip().isdigit():
        return _back(cook_id, error="rating-required")

    data = ReviewCreate(rating=int(rating), comment=comment.strip() or None)
    try:
        reviews_service.create_review(db, user, cook_id, data)
    except AppError as exc:
        return _back(cook_id, error=_error_code(exc))
    return _back(cook_id, notice="posted")


@router.post("/reviews/{review_id}/edit")
def edit_review(
    request: Request,
    review_id: int,
    cook_id: int = Form(...),
    rating: str = Form(""),
    comment: str = Form(""),
    user: User | None = Depends(optional_web_user),
    db: Session = Depends(get_db),
):
    if user is None:
        return _sign_in_first(request)

    data = ReviewUpdate(
        rating=int(rating) if rating.strip().isdigit() else None,
        comment=comment.strip() or None,
    )
    try:
        reviews_service.update_review(db, user, review_id, data)
    except AppError as exc:
        return _back(cook_id, error=_error_code(exc))
    return _back(cook_id, notice="updated")


@router.post("/reviews/{review_id}/delete")
def delete_review(
    request: Request,
    review_id: int,
    cook_id: int = Form(...),
    user: User | None = Depends(optional_web_user),
    db: Session = Depends(get_db),
):
    if user is None:
        return _sign_in_first(request)
    try:
        reviews_service.delete_review(db, user, review_id)
    except AppError as exc:
        return _back(cook_id, error=_error_code(exc))
    return _back(cook_id, notice="removed")


@router.post("/reviews/{review_id}/report")
def report_review(
    request: Request,
    review_id: int,
    cook_id: int = Form(...),
    reason: str = Form(""),
    user: User | None = Depends(optional_web_user),
    db: Session = Depends(get_db),
):
    if user is None:
        return _sign_in_first(request)
    if not reason.strip():
        return _back(cook_id, error="reason-required")

    try:
        moderation_service.report_review(
            db, user, review_id, ReportCreate(reason=reason.strip())
        )
    except AppError as exc:
        return _back(cook_id, error=_error_code(exc))
    # Deliberately worded as "a moderator will look", not "removed": reporting
    # asks for a decision, it does not take the review down.
    return _back(cook_id, notice="reported")
