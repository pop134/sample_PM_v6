"""Cookie-based session helpers for the server-rendered UI.

The browser UI carries the same opaque session token as the JSON API, but in an
HttpOnly cookie instead of an ``Authorization`` header. These helpers are the
single place the cookie is read, set and cleared, and provide the dependency
that resolves the signed-in user for pages.
"""

from __future__ import annotations

from fastapi import Depends, Request, Response
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.models.user import User
from app.services import auth as auth_service

SESSION_COOKIE = "session"


def set_session_cookie(response: Response, token: str) -> None:
    settings = get_settings()
    response.set_cookie(
        SESSION_COOKIE,
        token,
        max_age=settings.session_max_age,
        httponly=True,
        samesite="lax",
        secure=settings.is_production,
    )


def clear_session_cookie(response: Response) -> None:
    response.delete_cookie(SESSION_COOKIE)


def optional_web_user(
    request: Request,
    db: Session = Depends(get_db),
) -> User | None:
    """Resolve the signed-in user from the session cookie, or ``None``."""

    token = request.cookies.get(SESSION_COOKIE)
    if not token:
        return None
    session = auth_service.resolve_session(db, token)
    return session.user if session is not None else None
