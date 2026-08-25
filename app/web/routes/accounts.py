"""Server-rendered account screens (registration to start; login follows)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from pydantic import ValidationError
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.errors import AppError
from app.models.user import User
from app.schemas.user import UserCreate
from app.services import auth as auth_service
from app.web.auth import (
    SESSION_COOKIE,
    clear_session_cookie,
    optional_web_user,
    set_session_cookie,
)
from app.web.templating import render

router = APIRouter(tags=["web"])


def _first_validation_message(exc: ValidationError) -> str:
    error = exc.errors()[0]
    field = error.get("loc", ["field"])[-1]
    return f"{field}: {error.get('msg', 'is invalid')}"


@router.get("/register", response_class=HTMLResponse)
def register_form(
    request: Request,
    user: User | None = Depends(optional_web_user),
) -> HTMLResponse:
    if user is not None:
        return RedirectResponse("/", status_code=303)
    return render(request, "register.html", {"values": {}})


@router.post("/register")
def register_submit(
    request: Request,
    email: str = Form(...),
    username: str = Form(...),
    password: str = Form(...),
    db: Session = Depends(get_db),
):
    values = {"email": email, "username": username}
    try:
        data = UserCreate(email=email, username=username, password=password)
    except ValidationError as exc:
        return render(
            request,
            "register.html",
            {"error": _first_validation_message(exc), "values": values},
            status_code=400,
        )

    try:
        user = auth_service.register_user(db, data)
    except AppError as exc:
        return render(
            request,
            "register.html",
            {"error": exc.message, "values": values},
            status_code=exc.status_code,
        )

    raw_token, _ = auth_service.issue_session(db, user)
    response = RedirectResponse("/", status_code=303)
    set_session_cookie(response, raw_token)
    return response


@router.get("/login", response_class=HTMLResponse)
def login_form(
    request: Request,
    user: User | None = Depends(optional_web_user),
) -> HTMLResponse:
    if user is not None:
        return RedirectResponse("/", status_code=303)
    return render(request, "login.html", {"values": {}})


@router.post("/login")
def login_submit(
    request: Request,
    identifier: str = Form(...),
    password: str = Form(...),
    db: Session = Depends(get_db),
):
    try:
        user = auth_service.authenticate(db, identifier, password)
    except AppError as exc:
        return render(
            request,
            "login.html",
            {"error": exc.message, "values": {"identifier": identifier}},
            status_code=exc.status_code,
        )

    raw_token, _ = auth_service.issue_session(db, user)
    response = RedirectResponse("/", status_code=303)
    set_session_cookie(response, raw_token)
    return response


@router.post("/logout")
def logout(
    request: Request,
    db: Session = Depends(get_db),
):
    token = request.cookies.get(SESSION_COOKIE)
    if token:
        session = auth_service.resolve_session(db, token)
        if session is not None:
            auth_service.revoke_session(db, session)
    response = RedirectResponse("/", status_code=303)
    clear_session_cookie(response)
    return response
