"""Schemas for keyword search results."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict


class SearchHit(BaseModel):
    """One result, carrying enough to render it without a follow-up query."""

    model_config = ConfigDict(from_attributes=True)

    entity_type: str
    entity_id: int
    title: str
    subtitle: str | None = None


class SearchPage(BaseModel):
    items: list[SearchHit]
    total: int
    page: int
    size: int
