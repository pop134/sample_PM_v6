"""Data-access helpers for media assets."""

from __future__ import annotations

from sqlalchemy import func, select

from app.core.pagination import Page, PageParams
from app.models.media import MediaAsset
from app.repositories.base import Repository


class MediaRepository(Repository[MediaAsset]):
    model = MediaAsset

    def list_for_owner(self, owner_id: int, params: PageParams) -> Page[MediaAsset]:
        """Return an owner's media assets, newest first."""

        total = self.session.scalar(
            select(func.count())
            .select_from(MediaAsset)
            .where(MediaAsset.owner_id == owner_id)
        )
        rows = self.session.scalars(
            select(MediaAsset)
            .where(MediaAsset.owner_id == owner_id)
            .order_by(MediaAsset.created_at.desc(), MediaAsset.id.desc())
            .offset(params.offset)
            .limit(params.limit)
        ).all()
        return Page.create(items=list(rows), total=total or 0, params=params)

    def get_for_owner(self, asset_id: int, owner_id: int) -> MediaAsset | None:
        return self.session.scalar(
            select(MediaAsset).where(
                MediaAsset.id == asset_id, MediaAsset.owner_id == owner_id
            )
        )
