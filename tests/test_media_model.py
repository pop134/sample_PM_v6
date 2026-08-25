from app.core.pagination import resolve_page_params
from app.core.security import hash_password
from app.models import MediaAsset, User
from app.repositories.media import MediaRepository


def _owner(db_session, username="cook"):
    u = User(email=f"{username}@example.com", username=username, password_hash=hash_password("strong-pass-1"))
    db_session.add(u); db_session.commit(); db_session.refresh(u)
    return u


def _asset(owner_id, path):
    return MediaAsset(owner_id=owner_id, stored_path=path, original_filename="pic.jpg",
                      content_type="image/jpeg", byte_size=1234)


def test_media_persist(db_session):
    owner = _owner(db_session)
    a = _asset(owner.id, "u1/a.jpg")
    db_session.add(a); db_session.commit(); db_session.refresh(a)
    assert a.id is not None
    assert a.has_thumbnail is False
    assert a.created_at is not None


def test_stored_path_unique(db_session):
    import pytest
    from sqlalchemy.exc import IntegrityError
    owner = _owner(db_session)
    db_session.add(_asset(owner.id, "dup.jpg")); db_session.commit()
    db_session.add(_asset(owner.id, "dup.jpg"))
    with pytest.raises(IntegrityError):
        db_session.commit()


def test_list_and_get_for_owner(db_session):
    owner = _owner(db_session)
    other = _owner(db_session, "other")
    db_session.add(_asset(owner.id, "a1.jpg")); db_session.add(_asset(owner.id, "a2.jpg"))
    db_session.add(_asset(other.id, "b1.jpg")); db_session.commit()
    repo = MediaRepository(db_session)
    page = repo.list_for_owner(owner.id, resolve_page_params())
    assert page.total == 2
    first_id = page.items[0].id
    assert repo.get_for_owner(first_id, owner.id) is not None
    assert repo.get_for_owner(first_id, other.id) is None
