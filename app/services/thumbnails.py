"""Thumbnail generation for media assets.

Uses Pillow to read an image's true dimensions and produce a bounded JPEG
thumbnail stored alongside the original. Generation is defensive: an
unreadable image simply yields no thumbnail rather than raising.
"""

from __future__ import annotations

import io

from PIL import Image, UnidentifiedImageError
from sqlalchemy.orm import Session

from app.core.storage import get_storage
from app.models.media import MediaAsset

# Longest edge of a generated thumbnail, in pixels.
THUMBNAIL_MAX_EDGE = 320


def thumbnail_path(stored_path: str) -> str:
    """Return the derived thumbnail path for an original's stored path."""

    base = stored_path.rsplit(".", 1)[0]
    return f"{base}.thumb.jpg"


def generate_thumbnail(db: Session, asset: MediaAsset) -> bool:
    """Create (or refresh) the thumbnail for ``asset``; return success.

    Also backfills the asset's pixel dimensions. Returns ``False`` when the
    original is missing or not a decodable image.
    """

    store = get_storage()
    if not store.exists(asset.stored_path):
        return False
    try:
        image = Image.open(io.BytesIO(store.read(asset.stored_path)))
        image.load()
    except (UnidentifiedImageError, OSError, ValueError):
        return False

    asset.width, asset.height = image.width, image.height

    thumb = image.convert("RGB")
    thumb.thumbnail((THUMBNAIL_MAX_EDGE, THUMBNAIL_MAX_EDGE))
    buffer = io.BytesIO()
    thumb.save(buffer, format="JPEG", quality=85)
    store.write(thumbnail_path(asset.stored_path), buffer.getvalue())

    asset.has_thumbnail = True
    db.commit()
    db.refresh(asset)
    return True
