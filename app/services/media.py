"""Media business logic (upload/save to start)."""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.errors import NotFoundError, ValidationError
from app.core.images import detect_image_type
from app.core.pagination import Page, PageParams
from app.core.storage import get_storage
from app.models.media import MediaAsset
from app.models.user import User
from app.repositories.media import MediaRepository


def save_upload(
    db: Session,
    owner: User,
    data: bytes,
    original_filename: str | None = None,
) -> MediaAsset:
    """Validate an uploaded image, persist its bytes and record the asset."""

    if not data:
        raise ValidationError("The uploaded file is empty.")

    settings = get_settings()
    if len(data) > settings.max_upload_bytes:
        raise ValidationError("The uploaded file is too large.")

    detected = detect_image_type(data)
    if detected is None:
        raise ValidationError("Only JPEG, PNG, GIF or WebP images are accepted.")
    content_type, extension = detected

    stored_path = get_storage().save(data, subdir=str(owner.id), extension=extension)
    asset = MediaAsset(
        owner_id=owner.id,
        stored_path=stored_path,
        original_filename=original_filename,
        content_type=content_type,
        byte_size=len(data),
    )
    MediaRepository(db).add(asset)
    db.commit()
    db.refresh(asset)

    # Best-effort: generate a thumbnail and backfill dimensions. A decode
    # failure leaves the original usable without a thumbnail.
    from app.services.thumbnails import generate_thumbnail

    generate_thumbnail(db, asset)
    return asset


def list_own(db: Session, owner: User, params: PageParams) -> Page[MediaAsset]:
    return MediaRepository(db).list_for_owner(owner.id, params)


def get_own(db: Session, owner: User, asset_id: int) -> MediaAsset:
    asset = MediaRepository(db).get_for_owner(asset_id, owner.id)
    if asset is None:
        raise NotFoundError("No such media asset.")
    return asset


def delete_own(db: Session, owner: User, asset_id: int) -> None:
    asset = get_own(db, owner, asset_id)
    stored_path = asset.stored_path
    had_thumbnail = asset.has_thumbnail
    MediaRepository(db).delete(asset)
    db.commit()
    # Remove the bytes after the row is gone so a failure can't orphan the row.
    store = get_storage()
    store.delete(stored_path)
    if had_thumbnail:
        from app.services.thumbnails import thumbnail_path

        store.delete(thumbnail_path(stored_path))


def read_bytes(db: Session, asset_id: int) -> tuple[str, bytes]:
    """Return ``(content_type, data)`` for public serving of an image."""

    asset = MediaRepository(db).get(asset_id)
    if asset is None:
        raise NotFoundError("No such media asset.")
    store = get_storage()
    if not store.exists(asset.stored_path):
        raise NotFoundError("The image is no longer available.")
    return asset.content_type, store.read(asset.stored_path)


def read_thumbnail(db: Session, asset_id: int) -> tuple[str, bytes]:
    """Return the asset's thumbnail bytes, generating on demand.

    Falls back to the original image when a thumbnail cannot be produced.
    """

    from app.services.thumbnails import generate_thumbnail, thumbnail_path

    asset = MediaRepository(db).get(asset_id)
    if asset is None:
        raise NotFoundError("No such media asset.")

    store = get_storage()
    thumb_rel = thumbnail_path(asset.stored_path)
    if not asset.has_thumbnail or not store.exists(thumb_rel):
        generate_thumbnail(db, asset)

    if asset.has_thumbnail and store.exists(thumb_rel):
        return "image/jpeg", store.read(thumb_rel)
    return read_bytes(db, asset_id)
