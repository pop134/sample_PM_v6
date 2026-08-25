"""Shared FastAPI dependencies for authenticated endpoints.

These are the single source of truth for turning a bearer token into the
current user, reused by every protected route.
"""

from __future__ import annotations

from fastapi import Depends, Query, Request
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.errors import AuthenticationError
from app.core.pagination import PageParams, resolve_page_params
from app.models.session import Session as SessionModel
from app.models.user import User
from app.services import auth as auth_service


def bearer_token(request: Request) -> str | None:
    """Extract a bearer token from the ``Authorization`` header, if present."""

    header = request.headers.get("Authorization", "")
    scheme, _, token = header.partition(" ")
    if scheme.lower() != "bearer" or not token:
        return None
    return token.strip()


def optional_current_session(
    token: str | None = Depends(bearer_token),
    db: Session = Depends(get_db),
) -> SessionModel | None:
    """Resolve the active session for the request, or ``None`` if unauthenticated."""

    if token is None:
        return None
    return auth_service.resolve_session(db, token)


def optional_current_user(
    session: SessionModel | None = Depends(optional_current_session),
) -> User | None:
    """Return the signed-in user, or ``None`` when there is no valid session."""

    return session.user if session is not None else None


def current_user(
    user: User | None = Depends(optional_current_user),
) -> User:
    """Return the signed-in user or raise ``401`` when unauthenticated."""

    if user is None:
        raise AuthenticationError("Authentication is required.")
    return user


def current_session(
    session: SessionModel | None = Depends(optional_current_session),
) -> SessionModel:
    """Return the request's active session or raise ``401``."""

    if session is None:
        raise AuthenticationError("Authentication is required.")
    return session


def page_params(
    page: int = Query(1, ge=1),
    size: int | None = Query(None, ge=1),
) -> PageParams:
    """Resolve validated, clamped pagination parameters from the query string."""

    return resolve_page_params(page=page, size=size)


def current_staff(user: User = Depends(current_user)) -> User:
    """Return the current user only if they hold moderation privileges."""

    from app.core.errors import PermissionError

    if not user.is_staff:
        raise PermissionError("Moderator access is required.")
    return user
