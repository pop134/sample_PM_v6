"""Schemas for the login exchange."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel


class LoginRequest(BaseModel):
    """Credentials for signing in.

    ``identifier`` accepts either the account's email or its username so the
    sign-in form can offer a single field.
    """

    identifier: str
    password: str


class TokenResponse(BaseModel):
    """An issued session token and its expiry."""

    access_token: str
    token_type: str = "bearer"
    expires_at: datetime
