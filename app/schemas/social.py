"""Schemas for follows and the activity feed."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict


class PersonRead(BaseModel):
    """A person as they appear in a follower list or a suggestion."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str


class PersonPage(BaseModel):
    items: list[PersonRead]
    total: int
    page: int
    size: int


class FollowState(BaseModel):
    """Whether the viewer follows this person, and how many follow them."""

    user_id: int
    following: bool
    followers: int
    following_count: int


class FeedItem(BaseModel):
    """One cook in the feed, with enough context to render a card."""

    id: int
    title: str
    cook_username: str
    cook_user_id: int
    recipe_id: int | None = None
    started_at: datetime
    photo_count: int

    @classmethod
    def from_model(cls, log) -> "FeedItem":
        return cls(
            id=log.id,
            title=log.display_title,
            cook_username=log.user.username,
            cook_user_id=log.user_id,
            recipe_id=log.recipe_id,
            started_at=log.started_at,
            photo_count=len(log.photos),
        )


class FeedPage(BaseModel):
    """A feed slice.

    There is no ``total``: counting the whole feed on every request is the
    cost cursor paging exists to avoid, and a feed has no meaningful last
    page. ``next_cursor`` being null is how a client knows it has reached the
    end.
    """

    items: list[FeedItem]
    sort: str
    next_cursor: str | None = None
