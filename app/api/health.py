"""Liveness and readiness endpoints.

``/health`` answers "is the process up?"; ``/ready`` additionally confirms the
database can be reached, which is what a load balancer should gate traffic on.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.database import get_db
from app.core.errors import AppError
from app.schemas.common import HealthStatus

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthStatus)
def health(settings: Settings = Depends(get_settings)) -> HealthStatus:
    return HealthStatus(
        status="ok", app=settings.app_name, environment=settings.environment
    )


@router.get("/ready", response_model=HealthStatus)
def ready(
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> HealthStatus:
    try:
        db.execute(text("SELECT 1"))
    except Exception as exc:  # pragma: no cover - defensive
        raise AppError("The database is not reachable.", code="not_ready") from exc
    return HealthStatus(
        status="ready", app=settings.app_name, environment=settings.environment
    )
