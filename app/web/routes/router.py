"""Aggregate router mounting every server-rendered UI route at the root."""

from __future__ import annotations

from fastapi import APIRouter

from app.web.routes import accounts, home, profile

web_router = APIRouter()
web_router.include_router(home.router)
web_router.include_router(accounts.router)
web_router.include_router(profile.router)
