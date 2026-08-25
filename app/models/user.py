"""Account and profile ORM models.

A ``User`` holds the credentials and identity needed to sign in; the optional
one-to-one ``Profile`` holds the public, editable presentation of that user
(display name, bio, avatar reference and free-form preferences).
"""

from __future__ import annotations

from typing import Optional

from sqlalchemy import Boolean, ForeignKey, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import IntPrimaryKey, TimestampMixin


class User(IntPrimaryKey, TimestampMixin, Base):
    """A registered account."""

    __tablename__ = "users"

    email: Mapped[str] = mapped_column(
        String(320), nullable=False, unique=True, index=True
    )
    username: Mapped[str] = mapped_column(
        String(50), nullable=False, unique=True, index=True
    )
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    # Grants access to moderation tools.
    is_staff: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    profile: Mapped[Optional["Profile"]] = relationship(
        back_populates="user",
        uselist=False,
        cascade="all, delete-orphan",
        passive_deletes=True,
    )

    def __repr__(self) -> str:  # pragma: no cover - debug aid
        return f"<User id={self.id} username={self.username!r}>"


class Profile(IntPrimaryKey, TimestampMixin, Base):
    """Public, editable presentation details for a user."""

    __tablename__ = "profiles"

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
        index=True,
    )
    display_name: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    bio: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    avatar_ref: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    # Free-form key/value settings (e.g. preferred units, dietary tags).
    preferences: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)

    user: Mapped["User"] = relationship(back_populates="profile")

    def __repr__(self) -> str:  # pragma: no cover - debug aid
        return f"<Profile id={self.id} user_id={self.user_id}>"
