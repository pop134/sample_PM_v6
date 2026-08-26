"""Reusable pagination helpers shared by every listing endpoint."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Generic, TypeVar

from pydantic import BaseModel

from app.core.config import get_settings

T = TypeVar("T")


@dataclass(frozen=True)
class PageParams:
    """Normalised paging request: a 1-based page number and a page size."""

    page: int
    size: int

    @property
    def offset(self) -> int:
        return (self.page - 1) * self.size

    @property
    def limit(self) -> int:
        return self.size


def resolve_page_params(page: int = 1, size: int | None = None) -> PageParams:
    """Clamp caller-supplied paging values to safe bounds.

    ``page`` is forced to be at least 1; ``size`` defaults to the configured
    page size and is capped at the configured maximum.
    """

    settings = get_settings()
    resolved_size = size if size is not None else settings.default_page_size
    resolved_size = max(1, min(resolved_size, settings.max_page_size))
    resolved_page = max(1, page)
    return PageParams(page=resolved_page, size=resolved_size)


class Page(BaseModel, Generic[T]):
    """A single page of results plus the metadata needed to page further."""

    items: list[T]
    total: int
    page: int
    size: int

    @property
    def pages(self) -> int:
        if self.size == 0:
            return 0
        return (self.total + self.size - 1) // self.size

    @property
    def has_next(self) -> bool:
        return self.page < self.pages

    @property
    def has_prev(self) -> bool:
        return self.page > 1

    @classmethod
    def create(cls, items: list[T], total: int, params: PageParams) -> "Page[T]":
        return cls(items=items, total=total, page=params.page, size=params.size)


# --- Cursor paging -----------------------------------------------------------
#
# Offset paging has to count every row it skips, so page 500 costs five hundred
# pages of work, and an item inserted while someone reads shifts everything
# down a slot -- on a feed, that means seeing the same cook twice. Cursor
# paging carries the position of the last row instead: constant cost per page,
# and stable under inserts.


def encode_cursor(sort_value: str, entity_id: int) -> str:
    """Encode a keyset position. Opaque to callers, so it can change shape."""

    import base64

    raw = f"{sort_value}|{entity_id}".encode()
    return base64.urlsafe_b64encode(raw).decode().rstrip("=")


def decode_cursor(cursor: str | None) -> tuple[str, int] | None:
    """Decode a cursor, or return None if it is absent or unreadable.

    An unreadable cursor restarts from the beginning rather than erroring: a
    truncated or stale link should show the first page, not a failure.
    """

    if not cursor:
        return None
    import base64
    import binascii

    try:
        padding = "=" * (-len(cursor) % 4)
        raw = base64.urlsafe_b64decode(cursor + padding).decode()
        sort_value, _, entity_id = raw.rpartition("|")
        if not sort_value:
            return None
        return sort_value, int(entity_id)
    except (binascii.Error, UnicodeDecodeError, ValueError):
        return None


class CursorPage(BaseModel, Generic[T]):
    """A slice of a listing plus the cursor that continues it.

    There is deliberately no total: counting the whole feed on every page is
    the cost cursor paging exists to avoid, and a feed has no last page worth
    naming.
    """

    items: list[T]
    next_cursor: str | None = None

    @property
    def has_next(self) -> bool:
        return self.next_cursor is not None
