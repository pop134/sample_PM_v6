"""Authentication business logic.

Services own the rules; routers stay thin. This module starts with account
registration and grows to cover login and session lifecycle in later work.
"""

from __future__ import annotations

from datetime import timedelta

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.errors import AuthenticationError, ConflictError
from app.core.security import (
    generate_token,
    hash_password,
    hash_token,
    verify_password,
)
from app.models.base import utcnow
from app.models.session import Session as SessionModel
from app.models.user import Profile, User
from app.repositories.session import SessionRepository
from app.repositories.user import UserRepository
from app.schemas.user import UserCreate


def register_user(db: Session, data: UserCreate) -> User:
    """Create a new account (with an empty profile) after uniqueness checks."""

    users = UserRepository(db)
    if users.email_exists(data.email):
        raise ConflictError("An account with this email already exists.")
    if users.username_exists(data.username):
        raise ConflictError("This username is already taken.")

    user = User(
        email=data.email,
        username=data.username,
        password_hash=hash_password(data.password),
        profile=Profile(),
    )
    users.add(user)
    db.commit()
    db.refresh(user)
    return user


def authenticate(db: Session, identifier: str, password: str) -> User:
    """Return the account matching ``identifier`` + ``password``.

    ``identifier`` may be an email or a username. A single, generic error is
    raised for every failure mode so callers cannot probe which accounts exist.
    """

    users = UserRepository(db)
    identifier = identifier.strip()
    user = users.get_by_email(identifier) or users.get_by_username(identifier)
    if user is None or not verify_password(password, user.password_hash):
        raise AuthenticationError("Incorrect credentials.")
    if not user.is_active:
        raise AuthenticationError("This account is inactive.")
    return user


def issue_session(db: Session, user: User) -> tuple[str, SessionModel]:
    """Create a persisted session for ``user`` and return its raw token.

    Only the token's fingerprint is stored; the raw token is returned once to
    the caller and never persisted.
    """

    settings = get_settings()
    raw_token = generate_token()
    session = SessionModel(
        user_id=user.id,
        token_hash=hash_token(raw_token),
        expires_at=utcnow() + timedelta(seconds=settings.session_max_age),
    )
    SessionRepository(db).add(session)
    db.commit()
    db.refresh(session)
    return raw_token, session
