"""Server-rendered profile screens (view to start; edit follows)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from pydantic import ValidationError
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.user import User
from app.schemas.user import ProfileUpdate
from app.services import profiles as profiles_service
from app.web.auth import optional_web_user
from app.web.templating import render

router = APIRouter(tags=["web"])


@router.get("/profile", response_class=HTMLResponse)
def view_profile(
    request: Request,
    user: User | None = Depends(optional_web_user),
    db: Session = Depends(get_db),
) -> HTMLResponse:
    if user is None:
        return RedirectResponse("/login", status_code=303)
    profile = profiles_service.get_own_profile(db, user)
    return render(
        request,
        "profile.html",
        {"current_user": user, "profile": profile},
    )


@router.get("/profile/edit", response_class=HTMLResponse)
def edit_profile_form(
    request: Request,
    user: User | None = Depends(optional_web_user),
    db: Session = Depends(get_db),
) -> HTMLResponse:
    if user is None:
        return RedirectResponse("/login", status_code=303)
    profile = profiles_service.get_own_profile(db, user)
    return render(
        request,
        "profile_edit.html",
        {"current_user": user, "profile": profile},
    )


@router.post("/profile/edit")
def edit_profile_submit(
    request: Request,
    display_name: str = Form(""),
    bio: str = Form(""),
    avatar_ref: str = Form(""),
    user: User | None = Depends(optional_web_user),
    db: Session = Depends(get_db),
):
    if user is None:
        return RedirectResponse("/login", status_code=303)

    # Empty text inputs clear the corresponding field.
    payload = {
        "display_name": display_name.strip() or None,
        "bio": bio.strip() or None,
        "avatar_ref": avatar_ref.strip() or None,
    }
    try:
        data = ProfileUpdate(**payload)
    except ValidationError as exc:
        profile = profiles_service.get_own_profile(db, user)
        message = exc.errors()[0].get("msg", "Invalid input")
        return render(
            request,
            "profile_edit.html",
            {"current_user": user, "profile": profile, "error": message},
            status_code=400,
        )

    profiles_service.update_own_profile(db, user, data)
    return RedirectResponse("/profile", status_code=303)
