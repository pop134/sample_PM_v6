"""Server-rendered photo screens (upload to start; gallery follows)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, File, Request, UploadFile
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.errors import AppError
from app.models.user import User
from app.services import media as media_service
from app.web.auth import optional_web_user
from app.web.templating import render

router = APIRouter(tags=["web"])


@router.get("/photos/upload", response_class=HTMLResponse)
def upload_form(
    request: Request,
    user: User | None = Depends(optional_web_user),
) -> HTMLResponse:
    if user is None:
        return RedirectResponse("/login", status_code=303)
    return render(request, "photo_upload.html", {"current_user": user})


@router.get("/photos/capture", response_class=HTMLResponse)
def capture_page(
    request: Request,
    user: User | None = Depends(optional_web_user),
) -> HTMLResponse:
    if user is None:
        return RedirectResponse("/login", status_code=303)
    return render(request, "photo_capture.html", {"current_user": user})


@router.post("/photos/upload")
async def upload_submit(
    request: Request,
    file: UploadFile = File(...),
    user: User | None = Depends(optional_web_user),
    db: Session = Depends(get_db),
):
    if user is None:
        return RedirectResponse("/login", status_code=303)
    data = await file.read()
    try:
        asset = media_service.save_upload(db, user, data, original_filename=file.filename)
    except AppError as exc:
        return render(
            request,
            "photo_upload.html",
            {"current_user": user, "error": exc.message},
            status_code=exc.status_code,
        )
    return render(
        request,
        "photo_upload.html",
        {"current_user": user, "uploaded": asset},
    )
