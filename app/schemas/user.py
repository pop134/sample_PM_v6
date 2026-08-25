"""Request/response schemas for accounts and profiles."""

from __future__ import annotations

import re
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

# Deliberately simple, dependency-free checks. A pragmatic email shape and a
# conservative username charset keep validation predictable without pulling in
# extra packages.
_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
_USERNAME_RE = re.compile(r"^[A-Za-z0-9_]+$")

MIN_PASSWORD_LENGTH = 8


class UserCreate(BaseModel):
    """Payload for registering a new account."""

    email: str
    username: str
    password: str

    @field_validator("email")
    @classmethod
    def _valid_email(cls, value: str) -> str:
        value = value.strip()
        if not _EMAIL_RE.match(value):
            raise ValueError("must be a valid email address")
        return value.lower()

    @field_validator("username")
    @classmethod
    def _valid_username(cls, value: str) -> str:
        value = value.strip()
        if not 3 <= len(value) <= 30:
            raise ValueError("must be between 3 and 30 characters")
        if not _USERNAME_RE.match(value):
            raise ValueError("may only contain letters, numbers and underscores")
        return value

    @field_validator("password")
    @classmethod
    def _valid_password(cls, value: str) -> str:
        if len(value) < MIN_PASSWORD_LENGTH:
            raise ValueError(
                f"must be at least {MIN_PASSWORD_LENGTH} characters long"
            )
        return value


class ProfileRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    display_name: str | None = None
    bio: str | None = None
    avatar_ref: str | None = None
    preferences: dict = {}


class ProfileUpdate(BaseModel):
    """Partial update for the current user's profile.

    Unknown fields are rejected. Only the fields provided are changed, so an
    absent field is left untouched while an explicit ``null`` clears it.
    """

    model_config = ConfigDict(extra="forbid")

    display_name: str | None = Field(default=None, max_length=100)
    bio: str | None = None
    avatar_ref: str | None = Field(default=None, max_length=255)
    preferences: dict | None = None


class UserRead(BaseModel):
    """Public representation of an account."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str
    username: str
    is_active: bool
    created_at: datetime
    profile: ProfileRead | None = None


class PublicProfile(BaseModel):
    """A user's profile as seen by others (no private account fields)."""

    model_config = ConfigDict(from_attributes=True)

    user_id: int
    username: str
    display_name: str | None = None
    bio: str | None = None
    avatar_ref: str | None = None
