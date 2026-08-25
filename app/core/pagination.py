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
