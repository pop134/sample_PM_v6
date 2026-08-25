import pytest
from sqlalchemy.exc import IntegrityError

from app.core.security import hash_password
from app.models import CookLog, CookLogPhoto, MediaAsset, User


def _user(db_session):
    u = User(email="c@e.com", username="cook", password_hash=hash_password("strong-pass-1"))
    db_session.add(u); db_session.commit(); db_session.refresh(u)
    return u


def _media(db_session, owner, path):
    a = MediaAsset(owner_id=owner.id, stored_path=path, content_type="image/png", byte_size=1)
    db_session.add(a); db_session.commit(); db_session.refresh(a)
    return a


def test_attach_photos_ordered(db_session):
    user = _user(db_session)
    m1 = _media(db_session, user, "a.png"); m2 = _media(db_session, user, "b.png")
    log = CookLog(user_id=user.id, title="Cook")
    log.photos = [CookLogPhoto(media_id=m2.id, position=1), CookLogPhoto(media_id=m1.id, position=0)]
    db_session.add(log); db_session.commit(); db_session.refresh(log)
    assert [p.media_id for p in log.photos] == [m1.id, m2.id]


def test_unique_photo_per_log(db_session):
    user = _user(db_session)
    m = _media(db_session, user, "a.png")
    log = CookLog(user_id=user.id)
    log.photos = [CookLogPhoto(media_id=m.id, position=0), CookLogPhoto(media_id=m.id, position=1)]
    db_session.add(log)
    with pytest.raises(IntegrityError):
        db_session.commit()


def test_delete_log_cascades_photos(db_session):
    user = _user(db_session)
    m = _media(db_session, user, "a.png")
    log = CookLog(user_id=user.id)
    log.photos = [CookLogPhoto(media_id=m.id, position=0)]
    db_session.add(log); db_session.commit()
    db_session.delete(log); db_session.commit()
    assert db_session.query(CookLogPhoto).count() == 0
