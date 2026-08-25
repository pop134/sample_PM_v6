"""Media asset ORM model.

A media asset records the metadata for one stored image: who owns it, where the
bytes live in the file store, its type and size, optional pixel dimensions and
whether a thumbnail has been generated. The bytes themselves are kept in the
file store, not the database.
"""

from __future__ import annotations

from typing import Optional

from sqlalchemy import Boolean, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import IntPrimaryKey, TimestampMixin


class MediaAsset(IntPrimaryKey, TimestampMixin, Base):
    """Metadata for a stored image belonging to a user."""

    __tablename__ = "media_assets"

    owner_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    # Path within the file store (never an absolute path); unique per asset.
    stored_path: Mapped[str] = mapped_column(
        String(255), nullable=False, unique=True, index=True
    )
    original_filename: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    content_type: Mapped[str] = mapped_column(String(100), nullable=False)
    byte_size: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    width: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    height: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    has_thumbnail: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False
    )

    owner: Mapped["User"] = relationship()  # noqa: F821

    def __repr__(self) -> str:  # pragma: no cover - debug aid
        return f"<MediaAsset id={self.id} owner={self.owner_id} path={self.stored_path!r}>"
