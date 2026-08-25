"""Authentication endpoints (registration to start; login follows)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.deps import current_session, current_user
from app.core.database import get_db
from app.models.session import Session as SessionModel
from app.models.user import User
from app.schemas.auth import LoginRequest, TokenResponse
from app.schemas.session import RevokedCount, SessionRead
from app.schemas.user import UserCreate, UserRead
from app.services import auth as auth_service

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post(
    "/register",
    response_model=UserRead,
    status_code=status.HTTP_201_CREATED,
)
def register(data: UserCreate, db: Session = Depends(get_db)) -> UserRead:
    user = auth_service.register_user(db, data)
    return UserRead.model_validate(user)


@router.post("/login", response_model=TokenResponse)
def login(data: LoginRequest, db: Session = Depends(get_db)) -> TokenResponse:
    user = auth_service.authenticate(db, data.identifier, data.password)
    raw_token, session = auth_service.issue_session(db, user)
    return TokenResponse(access_token=raw_token, expires_at=session.expires_at)


@router.get("/me", response_model=UserRead)
def me(user: User = Depends(current_user)) -> UserRead:
    return UserRead.model_validate(user)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(
    session: SessionModel = Depends(current_session),
    db: Session = Depends(get_db),
) -> None:
    auth_service.revoke_session(db, session)


@router.get("/sessions", response_model=list[SessionRead])
def sessions(
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
) -> list[SessionRead]:
    return [SessionRead.model_validate(s) for s in auth_service.list_sessions(db, user)]


@router.post("/logout-others", response_model=RevokedCount)
def logout_others(
    user: User = Depends(current_user),
    session: SessionModel = Depends(current_session),
    db: Session = Depends(get_db),
) -> RevokedCount:
    revoked = auth_service.revoke_other_sessions(db, user, keep=session)
    return RevokedCount(revoked=revoked)
