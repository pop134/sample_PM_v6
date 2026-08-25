import io
import pytest
from PIL import Image

from app.core.errors import NotFoundError, PermissionError
from app.core.security import hash_password
from app.core.storage import get_storage
from app.models import MediaAsset, Recipe, User
from app.services import recipe_photos as svc


def _user(db_session, username="cook"):
    u = User(email=f"{username}@example.com", username=username, password_hash=hash_password("strong-pass-1"))
    db_session.add(u); db_session.commit(); db_session.refresh(u)
    return u


def _recipe(db_session, owner):
    r = Recipe(owner_id=owner.id, title="Dish")
    db_session.add(r); db_session.commit(); db_session.refresh(r)
    return r


def _media(db_session, owner, name):
    a = MediaAsset(owner_id=owner.id, stored_path=name, content_type="image/png", byte_size=10)
    db_session.add(a); db_session.commit(); db_session.refresh(a)
    return a


def test_attach_and_order(db_session):
    owner = _user(db_session)
    recipe = _recipe(db_session, owner)
    m1 = _media(db_session, owner, "a.png")
    m2 = _media(db_session, owner, "b.png")
    svc.attach_photo(db_session, owner, recipe.id, m1.id)
    svc.attach_photo(db_session, owner, recipe.id, m2.id)
    db_session.refresh(recipe)
    assert [p.media_id for p in recipe.photos] == [m1.id, m2.id]
    assert [p.position for p in recipe.photos] == [0, 1]


def test_attach_is_idempotent(db_session):
    owner = _user(db_session)
    recipe = _recipe(db_session, owner)
    m1 = _media(db_session, owner, "a.png")
    svc.attach_photo(db_session, owner, recipe.id, m1.id)
    svc.attach_photo(db_session, owner, recipe.id, m1.id)
    db_session.refresh(recipe)
    assert len(recipe.photos) == 1


def test_cannot_attach_others_recipe(db_session):
    owner = _user(db_session)
    other = _user(db_session, "other")
    recipe = _recipe(db_session, owner)
    m = _media(db_session, other, "a.png")
    with pytest.raises(PermissionError):
        svc.attach_photo(db_session, other, recipe.id, m.id)


def test_cannot_attach_others_photo(db_session):
    owner = _user(db_session)
    other = _user(db_session, "other")
    recipe = _recipe(db_session, owner)
    m = _media(db_session, other, "a.png")
    with pytest.raises(NotFoundError):
        svc.attach_photo(db_session, owner, recipe.id, m.id)


def test_detach_reindexes(db_session):
    owner = _user(db_session)
    recipe = _recipe(db_session, owner)
    ids = [_media(db_session, owner, f"{i}.png").id for i in range(3)]
    for mid in ids:
        svc.attach_photo(db_session, owner, recipe.id, mid)
    svc.detach_photo(db_session, owner, recipe.id, ids[0])
    db_session.refresh(recipe)
    assert [p.media_id for p in recipe.photos] == ids[1:]
    assert [p.position for p in recipe.photos] == [0, 1]
