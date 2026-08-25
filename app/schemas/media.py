"""Schemas for media assets."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, computed_field


class MediaRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    content_type: str
    byte_size: int
    width: int | None = None
    height: int | None = None
    has_thumbnail: bool = False
    created_at: datetime

    @computed_field  # type: ignore[misc]
    @property
    def url(self) -> str:
        return f"/api/media/{self.id}/raw"

    @computed_field  # type: ignore[misc]
    @property
    def thumbnail_url(self) -> str:
        return f"/api/media/{self.id}/thumb"


class MediaPage(BaseModel):
    items: list[MediaRead]
    total: int
    page: int
    size: int
