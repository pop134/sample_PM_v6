"""Aggregate router that mounts every JSON API sub-router under ``/api``.

Feature routers are included here as they are built, keeping ``main`` free of
per-feature wiring.
"""

from __future__ import annotations

from fastapi import APIRouter

from app.api import health

api_router = APIRouter(prefix="/api")
api_router.include_router(health.router)
