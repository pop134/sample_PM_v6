"""Small response schemas shared across endpoints."""

from __future__ import annotations

from pydantic import BaseModel


class HealthStatus(BaseModel):
    """Liveness/readiness payload."""

    status: str
    app: str
    environment: str


class Message(BaseModel):
    """Generic single-message response."""

    detail: str
