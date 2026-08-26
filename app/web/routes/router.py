"""Aggregate router mounting every server-rendered UI route at the root."""

from __future__ import annotations

from fastapi import APIRouter

from app.web.routes import (
    accounts,
    cook,
    cooks,
    feed,
    home,
    photos,
    profile,
    recipes,
    reviews,
    search,
)

web_router = APIRouter()
web_router.include_router(home.router)
web_router.include_router(accounts.router)
web_router.include_router(profile.router)
web_router.include_router(recipes.router)
web_router.include_router(cook.router)
web_router.include_router(photos.router)
web_router.include_router(cooks.router)
web_router.include_router(reviews.router)
web_router.include_router(search.router)
web_router.include_router(feed.router)
