"""The searchable-document index.

Recipes, people and tags are searched through one table rather than by
querying each entity's own columns. That keeps a keyword search a single
indexed lookup no matter how many kinds of thing become searchable, and keeps
the matching rules in one place instead of once per entity.
"""

from __future__ import annotations

from sqlalchemy import Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.base import IntPrimaryKey, TimestampMixin

ENTITY_RECIPE = "recipe"
ENTITY_USER = "user"
ENTITY_TAG = "tag"

ENTITY_TYPES = (ENTITY_RECIPE, ENTITY_USER, ENTITY_TAG)


class SearchDocument(IntPrimaryKey, TimestampMixin, Base):
    """One searchable thing, reduced to the text worth matching on."""

    __tablename__ = "search_documents"
    __table_args__ = (
        UniqueConstraint("entity_type", "entity_id", name="uq_search_entity"),
    )

    entity_type: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    entity_id: Mapped[int] = mapped_column(Integer, nullable=False, index=True)

    # Shown in results, so the search page needs no second query per hit.
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    subtitle: Mapped[str | None] = mapped_column(String(300), nullable=True)

    # Normalised, deduplicated tokens, space-padded at both ends so a match
    # can be anchored to whole words.
    keywords: Mapped[str] = mapped_column(Text, nullable=False, default=" ")

    # Tags kept separately from ``keywords`` so filtering by tag cannot be
    # satisfied by the word merely appearing in a title or description.
    tag_keywords: Mapped[str] = mapped_column(Text, nullable=False, default=" ")

    def __repr__(self) -> str:  # pragma: no cover - debug aid
        return f"<SearchDocument {self.entity_type}:{self.entity_id}>"
