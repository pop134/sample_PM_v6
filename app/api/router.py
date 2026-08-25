"""Aggregate router that mounts every JSON API sub-router under ``/api``.

Feature routers are included here as they are built, keeping ``main`` free of
per-feature wiring.
"""

from __future__ import annotations

from fastapi import APIRouter

from app.api import (
    auth,
    cookmode,
    cooks,
    health,
    media,
    moderation,
    profiles,
    recipes,
    reviews,
    search,
    social,
)

api_router = APIRouter(prefix="/api")
api_router.include_router(health.router)
api_router.include_router(auth.router)
api_router.include_router(profiles.router)
api_router.include_router(recipes.router)
api_router.include_router(cookmode.router)
api_router.include_router(media.router)
api_router.include_router(cooks.router)
api_router.include_router(reviews.router)
api_router.include_router(moderation.router)
api_router.include_router(search.router)
api_router.include_router(social.router)
