from datetime import timedelta

from app.core.security import generate_token, hash_token
from app.models import Session, User
from app.models.base import utcnow
from app.core.security import hash_password


def _user(db_session, username="cook"):
    user = User(
        email=f"{username}@example.com",
        username=username,
        password_hash=hash_password("secret-pass"),
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    return user


def test_active_session(db_session):
    user = _user(db_session)
    token = generate_token()
    session = Session(
        user_id=user.id,
        token_hash=hash_token(token),
        expires_at=utcnow() + timedelta(hours=1),
    )
    db_session.add(session)
    db_session.commit()
    assert session.is_active


def test_expired_session_is_inactive(db_session):
    user = _user(db_session)
    session = Session(
        user_id=user.id,
        token_hash=hash_token(generate_token()),
        expires_at=utcnow() - timedelta(seconds=1),
    )
    db_session.add(session)
    db_session.commit()
    assert not session.is_active


def test_revoked_session_is_inactive(db_session):
    user = _user(db_session)
    session = Session(
        user_id=user.id,
        token_hash=hash_token(generate_token()),
        expires_at=utcnow() + timedelta(hours=1),
        revoked_at=utcnow(),
    )
    db_session.add(session)
    db_session.commit()
    assert not session.is_active
