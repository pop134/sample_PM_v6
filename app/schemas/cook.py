"""Request/response schemas for the cooking journal."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class CookStart(BaseModel):
    """Payload for starting a cook."""

    recipe_id: int | None = None
    title: str | None = Field(default=None, max_length=200)
    notes: str | None = None


class CookUpdate(BaseModel):
    """Partial update for an in-progress or finished cook."""

    model_config = ConfigDict(extra="forbid")

    title: str | None = Field(default=None, max_length=200)
    notes: str | None = None
    outcome: str | None = Field(default=None, max_length=50)
    self_rating: int | None = Field(default=None, ge=1, le=5)
    is_public: bool | None = None


class CookPhotoRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    media_id: int
    position: int


class CookRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    recipe_id: int | None = None
    title: str | None = None
    display_title: str
    notes: str | None = None
    outcome: str | None = None
    self_rating: int | None = None
    is_finished: bool
    is_public: bool
    started_at: datetime
    finished_at: datetime | None = None
    photos: list[CookPhotoRead] = []

    @classmethod
    def from_model(cls, log) -> "CookRead":
        return cls(
            id=log.id,
            user_id=log.user_id,
            recipe_id=log.recipe_id,
            title=log.title,
            display_title=log.display_title,
            notes=log.notes,
            outcome=log.outcome,
            self_rating=log.self_rating,
            is_finished=log.is_finished,
            is_public=log.is_public,
            started_at=log.started_at,
            finished_at=log.finished_at,
            photos=[CookPhotoRead.model_validate(p) for p in log.photos],
        )


class CookSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    display_title: str
    is_finished: bool
    self_rating: int | None = None
    started_at: datetime

    @classmethod
    def from_model(cls, log) -> "CookSummary":
        return cls(
            id=log.id,
            display_title=log.display_title,
            is_finished=log.is_finished,
            self_rating=log.self_rating,
            started_at=log.started_at,
        )


class CookPage(BaseModel):
    items: list[CookSummary]
    total: int
    page: int
    size: int
