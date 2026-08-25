"""Keyword search over recipes, people and tags."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import page_params
from app.core.database import get_db
from app.core.pagination import PageParams
from app.models.search import ENTITY_TYPES
from app.schemas.search import SearchHit, SearchPage
from app.services import search as search_service

router = APIRouter(tags=["search"])


@router.get("/search", response_model=SearchPage)
def search(
    q: str = Query("", max_length=200, description="Keywords to match."),
    type: list[str] | None = Query(None, description="Limit to these kinds."),
    tag: list[str] | None = Query(None, description="Require these tags."),
    params: PageParams = Depends(page_params),
    db: Session = Depends(get_db),
) -> SearchPage:
    # Unknown kinds are dropped rather than rejected, so a stale filter in a
    # bookmarked URL degrades to a broader search instead of an error page.
    kinds = [value for value in (type or []) if value in ENTITY_TYPES]
    results = search_service.search(db, q, params, entity_types=kinds, tags=tag)
    return SearchPage(
        items=[SearchHit.model_validate(row) for row in results.items],
        total=results.total,
        page=results.page,
        size=results.size,
    )
