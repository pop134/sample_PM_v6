import pytest
from sqlalchemy.exc import IntegrityError

from app.core.security import hash_password, verify_password
from app.models import Profile, User


def _make_user(**overrides):
    data = dict(
        email="cook@example.com",
        username="cook",
        password_hash=hash_password("secret-pass"),
    )
    data.update(overrides)
    return User(**data)


def test_user_persists_with_timestamps(db_session):
    user = _make_user()
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    assert user.id is not None
    assert user.is_active is True
    assert user.created_at is not None
    assert user.updated_at is not None
    assert verify_password("secret-pass", user.password_hash)


def test_email_and_username_are_unique(db_session):
    db_session.add(_make_user())
    db_session.commit()

    db_session.add(_make_user(username="other"))
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()

    db_session.add(_make_user(email="other@example.com"))
    with pytest.raises(IntegrityError):
        db_session.commit()


def test_profile_one_to_one_relationship(db_session):
    user = _make_user()
    user.profile = Profile(display_name="Head Cook", bio="I love pasta.")
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    assert user.profile is not None
    assert user.profile.user_id == user.id
    assert user.profile.user is user


def test_deleting_user_cascades_to_profile(db_session):
    user = _make_user()
    user.profile = Profile(display_name="Head Cook")
    db_session.add(user)
    db_session.commit()

    db_session.delete(user)
    db_session.commit()

    assert db_session.query(Profile).count() == 0
