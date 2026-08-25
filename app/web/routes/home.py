"""Public landing page."""

from __future__ import annotations

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse

from app.web.templating import render

router = APIRouter(tags=["web"])


@router.get("/", response_class=HTMLResponse)
def home(request: Request) -> HTMLResponse:
    highlights = [
        "Browse and follow step-by-step recipes",
        "Capture and save photos of your dishes",
        "Log every cook in your personal journal",
        "Review and rate each other's cooking",
    ]
    return render(request, "home.html", {"highlights": highlights})
