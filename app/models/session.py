"""Authenticated session ORM model.

A session represents one issued login token. The raw token is never stored;
only its fingerprint (see :func:`app.core.security.hash_token`) is persisted, so
a database leak cannot be replayed as a credential. Sessions carry an
expiry and can be revoked.
"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import IntPrimaryKey, TimestampMixin, utcnow


class Session(IntPrimaryKey, TimestampMixin, Base):
    """A persisted, revocable authentication session for a user."""

    __tablename__ = "sessions"

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    # SHA-256 fingerprint of the raw token, never the token itself.
    token_hash: Mapped[str] = mapped_column(
        String(64), nullable=False, unique=True, index=True
    )
    expires_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    revoked_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    user: Mapped["User"] = relationship()  # noqa: F821

    @property
    def is_active(self) -> bool:
        """True while the session is neither revoked nor past its expiry."""

        if self.revoked_at is not None:
            return False
        expires = self.expires_at
        # Compare in a tz-aware way; SQLite may hand back naive datetimes.
        if expires.tzinfo is None:
            return expires > utcnow().replace(tzinfo=None)
        return expires > utcnow()

    def __repr__(self) -> str:  # pragma: no cover - debug aid
        return f"<Session id={self.id} user_id={self.user_id} active={self.is_active}>"
