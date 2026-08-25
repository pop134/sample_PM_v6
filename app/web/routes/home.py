"""Public landing page."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse

from app.models.user import User
from app.web.auth import optional_web_user
from app.web.templating import render

router = APIRouter(tags=["web"])


@router.get("/", response_class=HTMLResponse)
def home(
    request: Request,
    user: User | None = Depends(optional_web_user),
) -> HTMLResponse:
    highlights = [
        "Browse and follow step-by-step recipes",
        "Capture and save photos of your dishes",
        "Log every cook in your personal journal",
        "Review and rate each other's cooking",
    ]
    return render(
        request, "home.html", {"highlights": highlights, "current_user": user}
    )
