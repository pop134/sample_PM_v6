from datetime import timedelta

from app.core.pagination import resolve_page_params
from app.core.security import generate_token, hash_password, hash_token
from app.models import Session, User
from app.models.base import utcnow
from app.repositories import SessionRepository, UserRepository


def _add_user(db_session, username="cook", email=None):
    user = User(
        email=email or f"{username}@example.com",
        username=username,
        password_hash=hash_password("secret-pass"),
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    return user


def test_user_lookup_is_case_insensitive(db_session):
    _add_user(db_session, username="Cook", email="Cook@Example.com")
    repo = UserRepository(db_session)
    assert repo.get_by_email("cook@example.com") is not None
    assert repo.get_by_username("COOK") is not None
    assert repo.email_exists("cook@example.com")
    assert not repo.username_exists("nobody")


def test_repository_pagination(db_session):
    for i in range(5):
        _add_user(db_session, username=f"user{i}")
    repo = UserRepository(db_session)
    page = repo.list(resolve_page_params(page=1, size=2))
    assert page.total == 5
    assert len(page.items) == 2
    assert page.pages == 3
    assert page.has_next


def test_session_lookup_by_raw_token(db_session):
    user = _add_user(db_session)
    repo = SessionRepository(db_session)
    token = generate_token()
    repo.add(
        Session(
            user_id=user.id,
            token_hash=hash_token(token),
            expires_at=utcnow() + timedelta(hours=1),
        )
    )
    db_session.commit()
    found = repo.get_by_token(token)
    assert found is not None
    assert found.user_id == user.id
    assert repo.get_by_token("wrong-token") is None


def test_list_active_sessions_excludes_expired(db_session):
    user = _add_user(db_session)
    repo = SessionRepository(db_session)
    repo.add(
        Session(
            user_id=user.id,
            token_hash=hash_token(generate_token()),
            expires_at=utcnow() + timedelta(hours=1),
        )
    )
    repo.add(
        Session(
            user_id=user.id,
            token_hash=hash_token(generate_token()),
            expires_at=utcnow() - timedelta(hours=1),
        )
    )
    db_session.commit()
    active = repo.list_active_for_user(user.id)
    assert len(active) == 1
