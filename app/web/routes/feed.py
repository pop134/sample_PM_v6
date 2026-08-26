"""The activity feed and the person pages that make following possible."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Form, Query, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.errors import AppError
from app.core.pagination import resolve_page_params
from app.models.user import User
from app.repositories.review import ReviewRepository
from app.services import cooks as cooks_service
from app.services import profiles as profiles_service
from app.services import social as social_service
from app.web.auth import optional_web_user
from app.web.templating import render

router = APIRouter(tags=["web"])

FEED_SIZE = 12


@router.get("/feed", response_class=HTMLResponse)
def activity_feed(
    request: Request,
    sort: str = Query(social_service.SORT_RECENT),
    cursor: str | None = Query(None),
    user: User | None = Depends(optional_web_user),
    db: Session = Depends(get_db),
) -> HTMLResponse:
    if user is None:
        return RedirectResponse("/login?next=/feed", status_code=303)

    order = sort if sort in social_service.SORT_ORDERS else social_service.SORT_RECENT
    slice_ = social_service.feed_slice(db, user, size=FEED_SIZE, sort=order, cursor=cursor)

    return render(
        request,
        "feed.html",
        {
            "current_user": user,
            "cooks": slice_.items,
            "sort": order,
            "next_cursor": slice_.next_cursor,
            # Somebody following nobody needs people to follow, not an empty
            # box; the suggestions are the way out of a cold start.
            "suggestions": social_service.suggestions(db, user, limit=5),
            "following_anyone": social_service.counts(db, user.id)[1] > 0,
        },
    )


@router.get("/users/{user_id}", response_class=HTMLResponse)
def person_page(
    request: Request,
    user_id: int,
    page: int = Query(1, ge=1),
    user: User | None = Depends(optional_web_user),
    db: Session = Depends(get_db),
) -> HTMLResponse:
    try:
        person, profile = profiles_service.get_public_profile(db, user_id)
    except AppError:
        return render(
            request,
            "not_found.html",
            {"current_user": user, "message": "There is nobody here."},
            status_code=404,
        )

    followers, following_count = social_service.counts(db, person.id)
    params = resolve_page_params(page=page, size=12)
    return render(
        request,
        "person.html",
        {
            "current_user": user,
            "person": person,
            "profile": profile,
            "followers": followers,
            "following_count": following_count,
            "is_following": social_service.is_following(db, user, person.id),
            "is_self": user is not None and user.id == person.id,
            "rating": ReviewRepository(db).rating_summary_for_user(person.id),
            "cooks": cooks_service.list_public_for_user(db, person.id, params),
        },
    )


@router.post("/users/{user_id}/follow")
def follow_person(
    request: Request,
    user_id: int,
    back: str = Form("/feed"),
    user: User | None = Depends(optional_web_user),
    db: Session = Depends(get_db),
):
    if user is None:
        return RedirectResponse(f"/login?next=/users/{user_id}", status_code=303)
    try:
        social_service.follow(db, user, user_id)
    except AppError:
        # Following is idempotent, so the only failures left are "no such
        # person" and "yourself" -- neither needs a page of its own.
        pass
    return RedirectResponse(_safe_back(back, user_id), status_code=303)


@router.post("/users/{user_id}/unfollow")
def unfollow_person(
    request: Request,
    user_id: int,
    back: str = Form("/feed"),
    user: User | None = Depends(optional_web_user),
    db: Session = Depends(get_db),
):
    if user is None:
        return RedirectResponse(f"/login?next=/users/{user_id}", status_code=303)
    social_service.unfollow(db, user, user_id)
    return RedirectResponse(_safe_back(back, user_id), status_code=303)


def _safe_back(back: str, user_id: int) -> str:
    """Only ever redirect within this site.

    ``back`` comes from a form field, so an absolute URL would turn the
    follow button into an open redirect somebody could send around.
    """

    if back.startswith("/") and not back.startswith("//"):
        return back
    return f"/users/{user_id}"
