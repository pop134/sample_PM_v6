"""Jinja2 setup and a thin ``render`` helper reused by every UI route.

Centralising template configuration means routes only pass a template name and
context; shared values (the app name) are injected here for every page.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from fastapi import Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

from app.core.config import get_settings

TEMPLATES_DIR = Path(__file__).resolve().parent / "templates"
STATIC_DIR = Path(__file__).resolve().parent / "static"

templates = Jinja2Templates(directory=str(TEMPLATES_DIR))


def render(
    request: Request,
    template_name: str,
    context: dict[str, Any] | None = None,
    *,
    status_code: int = 200,
) -> HTMLResponse:
    """Render ``template_name`` with common context merged in."""

    settings = get_settings()
    # ``current_user`` is always present (possibly None) so shared chrome such
    # as the header nav can render consistently on every page.
    merged: dict[str, Any] = {"app_name": settings.app_name, "current_user": None}
    if context:
        merged.update(context)
    # Starlette's current signature is (request, name, context).
    return templates.TemplateResponse(
        request, template_name, merged, status_code=status_code
    )
