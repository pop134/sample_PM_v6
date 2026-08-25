"""Schemas describing authentication sessions to clients."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict


class SessionRead(BaseModel):
    """A user's view of one of their active sessions."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: datetime
    expires_at: datetime


class RevokedCount(BaseModel):
    revoked: int
