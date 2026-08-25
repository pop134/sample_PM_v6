"""Media endpoints (upload to start; fetch/list/delete follow)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, File, Response, UploadFile, status
from sqlalchemy.orm import Session

from app.api.deps import current_user, page_params
from app.core.database import get_db
from app.core.pagination import PageParams
from app.models.user import User
from app.schemas.media import MediaPage, MediaRead
from app.services import media as media_service

router = APIRouter(prefix="/media", tags=["media"])


@router.post("", response_model=MediaRead, status_code=status.HTTP_201_CREATED)
async def upload_media(
    file: UploadFile = File(...),
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
) -> MediaRead:
    data = await file.read()
    asset = media_service.save_upload(db, user, data, original_filename=file.filename)
    return MediaRead.model_validate(asset)


@router.get("", response_model=MediaPage)
def list_media(
    params: PageParams = Depends(page_params),
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
) -> MediaPage:
    page = media_service.list_own(db, user, params)
    return MediaPage(
        items=[MediaRead.model_validate(a) for a in page.items],
        total=page.total,
        page=page.page,
        size=page.size,
    )


@router.get("/{asset_id}", response_model=MediaRead)
def get_media(
    asset_id: int,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
) -> MediaRead:
    return MediaRead.model_validate(media_service.get_own(db, user, asset_id))


@router.get("/{asset_id}/raw")
def get_media_raw(asset_id: int, db: Session = Depends(get_db)) -> Response:
    content_type, data = media_service.read_bytes(db, asset_id)
    return Response(
        content=data,
        media_type=content_type,
        headers={"Cache-Control": "public, max-age=3600"},
    )


@router.get("/{asset_id}/thumb")
def get_media_thumbnail(asset_id: int, db: Session = Depends(get_db)) -> Response:
    content_type, data = media_service.read_thumbnail(db, asset_id)
    return Response(
        content=data,
        media_type=content_type,
        headers={"Cache-Control": "public, max-age=3600"},
    )


@router.delete("/{asset_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_media(
    asset_id: int,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
) -> None:
    media_service.delete_own(db, user, asset_id)
